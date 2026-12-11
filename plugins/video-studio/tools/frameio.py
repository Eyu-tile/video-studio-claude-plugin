#!/usr/bin/env python3
"""Push finished ads to Frame.io (API V4) and get a review link.

  vs frameio login --client-id ID          sign in with Adobe once (opens the browser; the token renews itself)
  vs frameio whoami                        which account / workspaces this machine reaches
  vs frameio projects                      list projects (name and id)
  vs frameio upload out/*.mp4 --project "Acme Shoes" [--folder-name AC0001] [--share] [--json]
  vs frameio upload f.mp4 --folder <folder id>

Sign-in, two ways:
  1. Adobe account (Frame.io V4): create an "OAuth Single Page App" credential with the Frame.io API in the Adobe
     Developer Console, redirect URI http://localhost:8765/callback, then `vs frameio login --client-id <id>`.
     Scopes: openid email profile offline_access additional_info.roles. Kept in ~/.config/video-studio/frameio.json.
  2. Legacy Frame.io accounts (not yet on Adobe): a developer token from developer.frame.io →
     `vs keys set frameio` (sent with x-frameio-legacy-token-auth).

Upload: create the file (local_upload), PUT each chunk to the URLs Frame.io returns, then wait until Frame.io says
the upload is complete. --share makes a share link (public, comments on, downloads off) and prints it.
Uploading counts against the Frame.io account's storage. --project matches a project name in any workspace.
"""
import argparse
import base64
import hashlib
import http.server
import json
import mimetypes
import os
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

API = os.environ.get("VS_FRAMEIO_API", "https://api.frame.io").rstrip("/")
IMS = os.environ.get("VS_FRAMEIO_IMS", "https://ims-na1.adobelogin.com").rstrip("/")
SCOPES = "openid email profile offline_access additional_info.roles"
REDIRECT_PORT = int(os.environ.get("VS_FRAMEIO_PORT", "8765"))


def die(msg, code=1):
    print(f"frameio: {msg}", file=sys.stderr)
    sys.exit(code)


def state_path():
    d = Path(os.environ.get("VS_KEYS_DIR") or Path.home() / ".config" / "video-studio")
    return d / "frameio.json"


def save_state(s):
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2))
    os.chmod(tmp, 0o600)
    tmp.replace(p)


def load_state():
    try:
        return json.loads(state_path().read_text())
    except (OSError, ValueError):
        return {}


def legacy_token():
    tok = os.environ.get("FRAMEIO_TOKEN", "")
    if tok:
        return tok
    try:
        import keys   # the same lookup as `vs keys` (project key, env, machine key)
        return keys.resolve("frameio", keys.detect_project(None))[0] or ""
    except Exception:
        return ""


def form_post(url, fields):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        die(f"Adobe sign-in failed (HTTP {e.code}): {e.read()[:300].decode(errors='replace')}")


def auth_headers():
    """Bearer header for the API; renews the Adobe token when it is about to expire."""
    st = load_state()
    if st.get("refresh_token") or st.get("access_token"):
        if st.get("expires_at", 0) - time.time() < 120:
            if not st.get("refresh_token"):
                die("the Adobe sign-in expired; run: vs frameio login --client-id <id>")
            r = form_post(IMS + "/ims/token/v3", {"grant_type": "refresh_token", "client_id": st["client_id"],
                                                  "refresh_token": st["refresh_token"]})
            st["access_token"] = r["access_token"]
            st["refresh_token"] = r.get("refresh_token", st["refresh_token"])
            st["expires_at"] = time.time() + int(r.get("expires_in", 3600))
            save_state(st)
        return {"Authorization": f"Bearer {st['access_token']}"}
    tok = legacy_token()
    if tok:
        return {"Authorization": f"Bearer {tok}", "x-frameio-legacy-token-auth": "true"}
    die("not signed in. Adobe account: vs frameio login --client-id <id>; legacy Frame.io account: vs keys set frameio", 2)


def api(method, path, body=None, retries=3):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={**auth_headers(), "Accept": "application/json",
                                              **({"Content-Type": "application/json"} if data else {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:       # rate limited: create-upload is 5 calls/second
                time.sleep(float(e.headers.get("Retry-After") or 2))
                continue
            msg = e.read()[:400].decode(errors="replace")
            if e.code == 401:
                die(f"Frame.io refused the sign-in (401). Sign in again. {msg}", 2)
            die(f"{method} {path}: HTTP {e.code} {msg}")
        except urllib.error.URLError as e:
            if attempt < retries - 1:
                time.sleep(2)
                continue
            die(f"could not reach Frame.io: {e.reason}")


def items(resp):
    d = resp.get("data", resp)
    return d if isinstance(d, list) else [d]


# ---------- login (OAuth 2.0 + PKCE, local callback) ----------

def login(client_id):
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    redirect = f"http://localhost:{REDIRECT_PORT}/callback"
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h2>Signed in. You can close this tab and go back to your agent.</h2>")

    srv = http.server.HTTPServer(("127.0.0.1", REDIRECT_PORT), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    url = IMS + "/ims/authorize/v2?" + urllib.parse.urlencode({
        "client_id": client_id, "response_type": "code", "redirect_uri": redirect, "scope": SCOPES,
        "code_challenge": challenge, "code_challenge_method": "S256", "state": state})
    print(f"Opening Adobe sign-in. If no browser opens, visit:\n{url}")
    webbrowser.open(url)
    deadline = time.time() + 300
    while not got and time.time() < deadline:
        time.sleep(0.3)
    srv.server_close()
    if not got:
        die("no answer from the browser within 5 minutes")
    if got.get("state") != state or "code" not in got:
        die(f"sign-in was not completed: {got.get('error_description') or got.get('error') or 'state mismatch'}")
    r = form_post(IMS + "/ims/token/v3", {"grant_type": "authorization_code", "client_id": client_id, "code": got["code"],
                                          "code_verifier": verifier, "redirect_uri": redirect})
    save_state({"client_id": client_id, "access_token": r["access_token"], "refresh_token": r.get("refresh_token"),
                "expires_at": time.time() + int(r.get("expires_in", 3600))})
    print("frameio: signed in (token saved to " + str(state_path()) + ")")


# ---------- accounts, projects, folders ----------

def account_id(args):
    if getattr(args, "account", None):
        return args.account
    accs = items(api("GET", "/v4/accounts"))
    if not accs:
        die("this sign-in has no Frame.io account")
    return accs[0]["id"]


def all_projects(acc):
    out = []
    for ws in items(api("GET", f"/v4/accounts/{acc}/workspaces")):
        for p in items(api("GET", f"/v4/accounts/{acc}/workspaces/{ws['id']}/projects")):
            p["_workspace"] = ws.get("name", "")
            out.append(p)
    return out


def find_project(acc, name):
    ps = all_projects(acc)
    exact = [p for p in ps if p.get("name", "").lower() == name.lower()]
    if len(exact) == 1:
        return exact[0]
    if not exact:
        names = ", ".join(sorted(p.get("name", "?") for p in ps)) or "none"
        die(f"no project named {name!r}. Projects: {names}")
    die(f"{len(exact)} projects are named {name!r} (in {', '.join(p['_workspace'] for p in exact)}); use --folder <id>")


def child_folder(acc, parent, name):
    for f in items(api("GET", f"/v4/accounts/{acc}/folders/{parent}/children")):
        if f.get("type") == "folder" and f.get("name") == name:
            return f["id"]
    return items(api("POST", f"/v4/accounts/{acc}/folders/{parent}/folders", {"data": {"name": name}}))[0]["id"]


# ---------- upload ----------

def put_chunk(url, data, ctype, retries=4):
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, method="PUT", headers={"Content-Type": ctype, "x-amz-acl": "private"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                if r.status in (200, 201, 204):
                    return
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt == retries - 1:
                die(f"a chunk upload kept failing: {e}")
        time.sleep(2 ** attempt)


def upload(acc, folder, path, wait=True):
    size = path.stat().st_size
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    f = items(api("POST", f"/v4/accounts/{acc}/folders/{folder}/files/local_upload",
                  {"data": {"name": path.name, "file_size": size}}))[0]
    urls = f.get("upload_urls") or []
    if not urls:
        die(f"Frame.io returned no upload URLs for {path.name}")
    sent = 0
    with path.open("rb") as fh:
        for i, u in enumerate(urls):
            n = int(u.get("size") or -(-size // len(urls)))
            chunk = fh.read(n)
            put_chunk(u["url"], chunk, ctype)
            sent += len(chunk)
            print(f"\r  {path.name}: {100 * sent // max(size, 1)}%", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    if sent != size:
        die(f"{path.name}: sent {sent} of {size} bytes")
    if wait:
        for _ in range(120):
            st = items(api("GET", f"/v4/accounts/{acc}/files/{f['id']}/status"))[0]
            if st.get("upload_failed"):
                die(f"Frame.io marked the upload of {path.name} as failed")
            if st.get("upload_complete"):
                break
            time.sleep(2)
        else:
            print(f"frameio: {path.name} uploaded; Frame.io is still processing it", file=sys.stderr)
    return f["id"]


def share(acc, project_id, file_ids, name):
    s = items(api("POST", f"/v4/accounts/{acc}/projects/{project_id}/shares",
                  {"data": {"type": "asset", "access": "public", "name": name, "asset_ids": file_ids,
                            "commenting_enabled": True, "downloading_enabled": False}}))[0]
    return s.get("short_url") or s.get("url") or ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    lg = sub.add_parser("login")
    lg.add_argument("--client-id", required=True)
    sub.add_parser("logout")
    for n in ("whoami", "projects"):
        sub.add_parser(n).add_argument("--account")
    up = sub.add_parser("upload")
    up.add_argument("files", nargs="+")
    up.add_argument("--project")
    up.add_argument("--folder", help="folder id (instead of --project)")
    up.add_argument("--folder-name", help="subfolder in the project, created if missing (e.g. the task code)")
    up.add_argument("--share", action="store_true", help="make a review link for the uploaded files")
    up.add_argument("--account")
    up.add_argument("--no-wait", action="store_true")
    up.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.cmd == "login":
        return login(a.client_id)
    if a.cmd == "logout":
        state_path().unlink(missing_ok=True)
        return print("frameio: signed out on this machine")
    acc = account_id(a)
    if a.cmd == "whoami":
        print(f"account {acc}")
        for ws in items(api("GET", f"/v4/accounts/{acc}/workspaces")):
            print(f"  workspace {ws.get('name')} ({ws['id']})")
        return
    if a.cmd == "projects":
        for p in all_projects(acc):
            print(f"{p.get('name')}\t{p['id']}\tworkspace {p['_workspace']}")
        return

    files = [Path(f) for f in a.files]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        die("not found: " + ", ".join(missing))
    if not a.project and not a.folder:
        die("say where: --project <name> or --folder <id>")
    if a.share and not a.project:   # checked before anything is uploaded
        die("--share needs --project (shares belong to a project)")
    from deliver import latest      # out/*.mp4 holds every cut: send only the latest _vN of each file
    keep = latest(files)
    old = [f.name for f in files if f not in keep]
    if old:
        print(f"frameio: left out {len(old)} older version(s): {', '.join(old)}", file=sys.stderr)
    files = [f for f in files if f in keep]
    project = find_project(acc, a.project) if a.project else None
    folder = a.folder or project.get("root_folder_id") or die("the project has no root folder id; use --folder <id>")
    if a.folder_name:
        folder = child_folder(acc, folder, a.folder_name)
    ids = [upload(acc, folder, f, wait=not a.no_wait) for f in files]
    link = ""
    if a.share:
        link = share(acc, project["id"], ids, a.folder_name or files[0].stem)
    result = {"account": acc, "folder": folder, "files": dict(zip([f.name for f in files], ids)), "share_url": link}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"frameio: uploaded {len(ids)} file(s) to folder {folder}")
        if link:
            print(f"review link: {link}")


if __name__ == "__main__":
    main()
