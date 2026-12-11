"""vs frameio: chunked upload to Frame.io V4, project/folder lookup, share link, token renewal, legacy token.

Frame.io, its S3 upload URLs and Adobe's token endpoint are one local fake server. Nothing real is contacted.

Run: python3 -m unittest tests.test_frameio -v
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"


class Fake(BaseHTTPRequestHandler):
    log = []
    chunks = {}
    folders = {"root-1": []}
    port = 0

    def log_message(self, *a):
        pass

    def send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n)

    def do_GET(self):
        Fake.log.append(("GET", self.path, {k.lower(): v for k, v in self.headers.items()}))
        p = self.path
        if p == "/v4/accounts":
            return self.send(200, {"data": [{"id": "acc-1"}]})
        if p == "/v4/accounts/acc-1/workspaces":
            return self.send(200, {"data": [{"id": "ws-1", "name": "Studio"}]})
        if p == "/v4/accounts/acc-1/workspaces/ws-1/projects":
            return self.send(200, {"data": [{"id": "proj-1", "name": "Acme Shoes", "root_folder_id": "root-1"},
                                            {"id": "proj-2", "name": "Other", "root_folder_id": "root-2"}]})
        if p.startswith("/v4/accounts/acc-1/folders/") and p.endswith("/children"):
            fid = p.split("/")[5]
            return self.send(200, {"data": Fake.folders.get(fid, [])})
        if p.startswith("/v4/accounts/acc-1/files/") and p.endswith("/status"):
            return self.send(200, {"data": {"id": p.split("/")[5], "upload_complete": True, "upload_failed": False}})
        self.send(404, {"errors": [p]})

    def do_POST(self):
        raw = self.body()
        Fake.log.append(("POST", self.path, {k.lower(): v for k, v in self.headers.items()}, raw))
        p = self.path
        if p == "/ims/token/v3":
            f = dict(urllib.parse.parse_qsl(raw.decode()))
            if f.get("grant_type") == "refresh_token" and f.get("refresh_token") == "R1":
                return self.send(200, {"access_token": "A2", "refresh_token": "R2", "expires_in": 3600})
            return self.send(400, {"error": "invalid_grant"})
        b = json.loads(raw or b"{}")
        if p.endswith("/folders") and "/folders/" in p:
            fid = "sub-1"
            Fake.folders.setdefault(p.split("/")[5], []).append({"id": fid, "type": "folder", "name": b["data"]["name"]})
            return self.send(201, {"data": {"id": fid, "name": b["data"]["name"]}})
        if p.endswith("/files/local_upload"):
            size = b["data"]["file_size"]
            fid = f"file-{len(Fake.chunks) + 1}"
            Fake.chunks[fid] = []
            first = size // 2
            base = f"http://127.0.0.1:{Fake.port}/s3/{fid}"
            return self.send(201, {"data": {"id": fid, "name": b["data"]["name"], "file_size": size,
                                            "upload_urls": [{"size": first, "url": base + "/0"},
                                                            {"size": size - first, "url": base + "/1"}]}})
        if p.endswith("/shares"):
            return self.send(201, {"data": {"id": "share-1", "short_url": "https://f.io/abc123", "access": b["data"]["access"]}})
        self.send(404, {"errors": [p]})

    def do_PUT(self):
        raw = self.body()
        Fake.log.append(("PUT", self.path, {k.lower(): v for k, v in self.headers.items()}))
        _, _, fid, idx = self.path.split("/")
        Fake.chunks[fid].append((int(idx), raw))
        self.send_response(200)
        self.end_headers()


class FrameioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-frameio-"))
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake)
        Fake.port = cls.srv.server_port
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"
        cls.video = cls.tmp / "AC0001_H1_9x16_v3.mp4"
        cls.video.write_bytes(os.urandom(300_001))

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        Fake.log.clear()
        self.keys = Path(tempfile.mkdtemp(dir=self.tmp))

    def run_vs(self, *args, env=None, ok=True):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("VS_", "FRAMEIO"))}
        e.update({"VS_FRAMEIO_API": self.base, "VS_FRAMEIO_IMS": self.base, "VS_KEYS_DIR": str(self.keys),
                  "HOME": str(self.keys), **(env or {})})
        p = subprocess.run([str(VS), "frameio", *map(str, args)], capture_output=True, text=True, env=e)
        if ok and p.returncode:
            self.fail(f"{args}: {p.returncode}\n{p.stdout}\n{p.stderr}")
        return p

    def test_upload_to_project_subfolder_and_share_with_renewed_token(self):
        (self.keys / "frameio.json").write_text(json.dumps({"client_id": "cid", "access_token": "A1",
                                                           "refresh_token": "R1", "expires_at": time.time() - 10}))
        p = self.run_vs("upload", self.video, "--project", "acme shoes", "--folder-name", "AC0001", "--share", "--json")
        r = json.loads(p.stdout)
        self.assertEqual(r["share_url"], "https://f.io/abc123")
        self.assertEqual(r["folder"], "sub-1")
        # the expired token was renewed first, and the new one was used and saved
        self.assertEqual(Fake.log[0][1], "/ims/token/v3")
        api_calls = [c for c in Fake.log if c[1].startswith("/v4/")]
        self.assertTrue(all(c[2].get("authorization") == "Bearer A2" for c in api_calls))
        self.assertEqual(json.loads((self.keys / "frameio.json").read_text())["refresh_token"], "R2")
        # chunks went to the presigned URLs with the S3 headers, in order, and add up to the file
        puts = [c for c in Fake.log if c[0] == "PUT"]
        self.assertEqual(len(puts), 2)
        self.assertTrue(all(c[2].get("x-amz-acl") == "private" and c[2].get("content-type") == "video/mp4" for c in puts))
        fid = r["files"][self.video.name]
        got = b"".join(d for _, d in sorted(Fake.chunks[fid]))
        self.assertEqual(got, self.video.read_bytes())
        create = next(c for c in Fake.log if c[1].endswith("/local_upload"))
        self.assertEqual(json.loads(create[3]), {"data": {"name": self.video.name, "file_size": 300_001}})
        share = json.loads(next(c for c in Fake.log if c[1].endswith("/shares"))[3])["data"]
        self.assertEqual(share["asset_ids"], [fid])
        self.assertFalse(share["downloading_enabled"])
        # a second upload reuses the AC0001 folder instead of creating another
        Fake.log.clear()
        self.run_vs("upload", self.video, "--project", "Acme Shoes", "--folder-name", "AC0001")
        self.assertFalse(any(c[1].endswith("/folders") and c[0] == "POST" for c in Fake.log))

    def test_legacy_token_from_vs_keys(self):
        (self.keys / "keys.env").write_text("FRAMEIO_TOKEN=fio-legacy-123\n")
        self.run_vs("upload", self.video, "--folder", "root-1")
        api_calls = [c for c in Fake.log if c[1].startswith("/v4/")]
        self.assertTrue(api_calls)
        self.assertTrue(all(c[2].get("authorization") == "Bearer fio-legacy-123"
                            and c[2].get("x-frameio-legacy-token-auth") == "true" for c in api_calls))

    def test_only_the_latest_cut_goes_up(self):
        # the documented call is `vs frameio upload out/*.mp4`: out/ holds every version of the ad
        (self.keys / "keys.env").write_text("FRAMEIO_TOKEN=t\n")
        d = Path(tempfile.mkdtemp(dir=self.tmp))
        for n in ("ad_H1.mp4", "ad_H1_v2.mp4", "ad_H2_v2.mp4"):
            (d / n).write_bytes(os.urandom(1000))
        p = self.run_vs("upload", *sorted(d.iterdir()), "--project", "Acme Shoes", "--json")
        self.assertEqual(sorted(json.loads(p.stdout)["files"]), ["ad_H1_v2.mp4", "ad_H2_v2.mp4"])
        self.assertIn("ad_H1.mp4", p.stderr)                                   # said what was left out
        Fake.log.clear()
        p = self.run_vs("upload", d / "ad_H2_v2.mp4", "--folder", "root-1", "--share", ok=False)
        self.assertIn("--share needs --project", p.stderr)
        self.assertFalse([c for c in Fake.log if c[1].endswith("/local_upload")])   # nothing was uploaded first

    def test_errors_are_plain(self):
        p = self.run_vs("upload", self.video, "--project", "Acme Shoes", ok=False)
        self.assertEqual(p.returncode, 2)
        self.assertIn("vs frameio login", p.stderr)
        (self.keys / "keys.env").write_text("FRAMEIO_TOKEN=t\n")
        p = self.run_vs("upload", self.video, "--project", "Nope", ok=False)
        self.assertIn("no project named 'Nope'", p.stderr)
        self.assertIn("Acme Shoes", p.stderr)
        p = self.run_vs("upload", self.tmp / "missing.mp4", "--folder", "x", ok=False)
        self.assertIn("not found", p.stderr)


if __name__ == "__main__":
    unittest.main()
