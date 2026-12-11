#!/usr/bin/env python3
"""Licence key for Video Studio: activate once per machine, checked quietly before each `vs` command.

  vs license activate <KEY>     activate this machine (the key is on your purchase receipt)
  vs license activate           same, asks for the key (hidden prompt)
  vs license status             what is active, when it was last checked
  vs license deactivate         free this machine's seat (to move to a new computer)

The store and product come from the plugin's defaults/license.json (set by the seller before release):
  {"provider": "lemonsqueezy" | "gumroad" | "", "product_id": "...", "store_url": "...",
   "check_days": 14, "grace_days": 30}
provider "" switches licensing off (development builds).

Lemon Squeezy: each machine is one activation (instance) of the key, so the store's activation limit is the
seat count. Gumroad: each activation adds one use; "max_uses" in license.json caps it.
The key is re-checked online every check_days; offline, it keeps working for grace_days after the last good
check. A refunded, disabled or expired key stops working at the next check.

Cloud and CI: set VS_LICENSE_KEY (as a secret) in the environment. It is checked without taking a seat,
because cloud containers come and go.

State: ~/.config/video-studio/license.json (0600). $VS_LICENSE_FILE moves it.
Nothing about you or your machine is sent except the key, an anonymous machine label and the plugin version.
"""
import argparse
import getpass
import hashlib
import json
import os
import platform
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAY = 86400
EXIT_NEEDS_KEY = 3
EXIT_INVALID = 4


def config():
    p = Path(os.environ.get("VS_LICENSE_CONFIG") or ROOT / "defaults" / "license.json")
    try:
        c = json.loads(p.read_text())
    except (OSError, ValueError):
        c = {}
    c.setdefault("provider", "")
    c.setdefault("product_id", "")
    c.setdefault("store_url", "")
    c.setdefault("check_days", 14)
    c.setdefault("grace_days", 30)
    return c


def state_path():
    return Path(os.environ.get("VS_LICENSE_FILE") or Path.home() / ".config" / "video-studio" / "license.json")


def load_state():
    try:
        return json.loads(state_path().read_text())
    except (OSError, ValueError):
        return None


def save_state(s):
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2))
    os.chmod(tmp, 0o600)
    tmp.replace(p)


def machine_label():
    # anonymous but stable: the store sees "video-studio macOS 3f2a9c1b", never the computer's name
    h = hashlib.sha256(f"{platform.node()}|{Path.home()}".encode()).hexdigest()[:8]
    return f"video-studio {platform.system() or 'machine'} {h}"


def version():
    try:
        return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    except (OSError, ValueError, KeyError):
        return "?"


def mask(k):
    return "…" + k[-4:] if k else "-"


def post(url, fields, timeout=15):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, headers={"Accept": "application/json",
                                                         "User-Agent": f"video-studio/{version()}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        # the stores answer a bad key with 4xx and a JSON body that says why; anything else (5xx, an empty or
        # non-JSON body) is the store being unreachable, which must never lock out a paying user
        try:
            body = json.loads(e.read() or b"null") if 400 <= e.code < 500 else None
        except ValueError:
            body = None
        if not isinstance(body, dict) or not body:
            raise ConnectionError(f"HTTP {e.code}") from None
        return body
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise ConnectionError(str(e)) from None


# ---------- providers: each returns (ok, message, extra state) or raises ConnectionError ----------

def ls_base():
    return os.environ.get("VS_LICENSE_API", "https://api.lemonsqueezy.com").rstrip("/")


def gr_base():
    return os.environ.get("VS_LICENSE_API", "https://api.gumroad.com").rstrip("/")


def _ls_product_ok(cfg, r):
    want = str(cfg.get("product_id") or "")
    got = str((r.get("meta") or {}).get("product_id") or "")
    return not want or want == got


def ls_activate(cfg, key):
    r = post(ls_base() + "/v1/licenses/activate", {"license_key": key, "instance_name": machine_label()})
    if not r.get("activated"):
        return False, r.get("error") or "the store did not accept this key", {}
    if not _ls_product_ok(cfg, r):
        return False, "this key is for a different product", {}
    lk = r.get("license_key") or {}
    return True, f"activated ({lk.get('activation_usage', '?')} of {lk.get('activation_limit') or 'unlimited'} machines)", \
        {"instance_id": (r.get("instance") or {}).get("id", "")}


def ls_validate(cfg, key, st):
    f = {"license_key": key}
    if st.get("instance_id"):
        f["instance_id"] = st["instance_id"]
    r = post(ls_base() + "/v1/licenses/validate", f)
    if not r.get("valid"):
        return False, r.get("error") or f"licence is {(r.get('license_key') or {}).get('status', 'not valid')}", {}
    if not _ls_product_ok(cfg, r):
        return False, "this key is for a different product", {}
    return True, "valid", {}


def ls_deactivate(cfg, key, st):
    if not st.get("instance_id"):
        return True, "nothing to release on the store", {}
    r = post(ls_base() + "/v1/licenses/deactivate", {"license_key": key, "instance_id": st["instance_id"]})
    return bool(r.get("deactivated")), r.get("error") or "seat released", {}


def _gr_check(cfg, r):
    if not r.get("success"):
        return False, r.get("message") or "the store did not accept this key"
    p = r.get("purchase") or {}
    if p.get("refunded") or p.get("chargebacked") or p.get("disputed"):
        return False, "this purchase was refunded or disputed"
    if p.get("subscription_ended_at") or p.get("subscription_cancelled_at") and p.get("subscription_failed_at"):
        return False, "the subscription for this key has ended"
    return True, ""


def gr_activate(cfg, key):
    if not cfg.get("product_id"):
        return False, "licence config has no product_id (seller: set it in defaults/license.json)", {}
    r = post(gr_base() + "/v2/licenses/verify", {"product_id": cfg["product_id"], "license_key": key,
                                                 "increment_uses_count": "true"})
    ok, why = _gr_check(cfg, r)
    if not ok:
        return False, why, {}
    uses, cap = r.get("uses", 0), cfg.get("max_uses")
    if cap and uses > int(cap):
        return False, f"this key is already active on {uses - 1} machines (limit {cap}); deactivate one first", {}
    return True, f"activated (use {uses}{f' of {cap}' if cap else ''})", {}


def gr_validate(cfg, key, st):
    r = post(gr_base() + "/v2/licenses/verify", {"product_id": cfg["product_id"], "license_key": key,
                                                 "increment_uses_count": "false"})
    ok, why = _gr_check(cfg, r)
    return ok, why or "valid", {}


def gr_deactivate(cfg, key, st):
    # Gumroad needs the seller's token to lower the use count; the seller resets it from the dashboard
    return True, "removed from this machine (ask support to reset the use count if you hit the limit)", {}


PROVIDERS = {"lemonsqueezy": (ls_activate, ls_validate, ls_deactivate),
             "gumroad": (gr_activate, gr_validate, gr_deactivate)}


def provider(cfg):
    p = cfg["provider"]
    if p not in PROVIDERS:
        sys.exit(f"license: unknown provider {p!r} in defaults/license.json (lemonsqueezy | gumroad | \"\")")
    return PROVIDERS[p]


def buy_hint(cfg):
    return f" Buy or find your key: {cfg['store_url']}" if cfg.get("store_url") else ""


# ---------- commands ----------

def activate(cfg, key, quiet=False, seat=True):
    key = key.strip()
    if not key:
        sys.exit("license: empty key")
    act, val, _ = provider(cfg)
    try:
        ok, msg, extra = act(cfg, key) if seat else val(cfg, key, {})
    except ConnectionError as e:
        sys.exit(f"license: could not reach the store to activate ({e}). Check your internet connection and retry.")
    if not ok:
        print(f"license: {msg.rstrip('.')}.{buy_hint(cfg)}", file=sys.stderr)
        sys.exit(EXIT_INVALID)
    now = int(time.time())
    save_state({"provider": cfg["provider"], "key": key, "activated": now, "last_ok": now, "machine": machine_label(),
                "seat": seat, **extra})
    if not quiet:
        print(f"license: {msg}. Video Studio is unlocked on this machine (key {mask(key)}).")
    return True


def gate(cfg):
    """Fast path before each vs command: no network unless a re-check is due."""
    if not cfg["provider"]:
        return 0
    st = load_state()
    env_key = os.environ.get("VS_LICENSE_KEY", "").strip()
    if (not st or st.get("key") != env_key) and env_key:
        activate(cfg, env_key, quiet=True, seat=False)   # cloud: check, take no seat
        return 0
    if not st or not st.get("key"):
        print("video-studio is not activated on this machine. Run: vs license activate <KEY> "
              "(the key is on your purchase receipt)." + buy_hint(cfg), file=sys.stderr)
        return EXIT_NEEDS_KEY
    now = time.time()
    if now - st.get("last_ok", 0) < cfg["check_days"] * DAY:
        return 0
    _, val, _ = provider(cfg)
    try:
        ok, msg, _ = val(cfg, st["key"], st)
    except ConnectionError:
        left = cfg["grace_days"] - (now - st.get("last_ok", 0)) / DAY
        if left > 0:
            return 0
        print(f"video-studio: the licence could not be checked for {cfg['grace_days']} days. Connect to the internet "
              "and run any vs command again.", file=sys.stderr)
        return EXIT_INVALID
    if not ok:
        st["invalid"] = msg
        save_state(st)
        print(f"video-studio: licence {mask(st['key'])} is no longer valid: {msg.rstrip('.')}.{buy_hint(cfg)}", file=sys.stderr)
        return EXIT_INVALID
    st["last_ok"] = int(now)
    st.pop("invalid", None)
    save_state(st)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("activate")
    a.add_argument("key", nargs="?")
    sub.add_parser("status").add_argument("--json", action="store_true")
    sub.add_parser("deactivate")
    sub.add_parser("gate")
    args = ap.parse_args()
    cfg = config()

    if args.cmd == "gate":
        sys.exit(gate(cfg))
    if args.cmd == "activate":
        if not cfg["provider"]:
            print("license: this build has no licence check; nothing to activate.")
            return
        key = args.key or os.environ.get("VS_LICENSE_KEY") or ""
        if not key:
            if not sys.stdin.isatty():
                sys.exit("license: pass the key: vs license activate <KEY>")
            key = getpass.getpass("Licence key (from your receipt): ")
        activate(cfg, key)
        return
    if args.cmd == "deactivate":
        st = load_state()
        if not st:
            print("license: not active on this machine")
            return
        if cfg["provider"] and st.get("seat"):
            try:
                ok, msg, _ = provider(cfg)[2](cfg, st["key"], st)
            except ConnectionError as e:
                sys.exit(f"license: could not reach the store ({e}); nothing changed")
            if not ok:
                sys.exit(f"license: {msg}")
            print(f"license: {msg}")
        state_path().unlink(missing_ok=True)
        print("license: removed from this machine")
        return
    # status (default)
    st = load_state() or {}
    info = {"required": bool(cfg["provider"]), "provider": cfg["provider"] or None, "active": bool(st.get("key")),
            "key": mask(st.get("key", "")), "machine": st.get("machine"), "invalid": st.get("invalid"),
            "last_check": time.strftime("%Y-%m-%d", time.localtime(st["last_ok"])) if st.get("last_ok") else None}
    if getattr(args, "json", False):
        print(json.dumps(info))
        return
    if not cfg["provider"]:
        print("license: not required for this build")
    elif not st.get("key"):
        print("license: not activated. Run: vs license activate <KEY>." + buy_hint(cfg))
    elif st.get("invalid"):
        print(f"license: INVALID, key {info['key']} ({st['invalid'].rstrip('.')}), last checked {info['last_check']}. "
              "Activate a valid key: vs license activate <KEY>." + buy_hint(cfg))
    else:
        print(f"license: active, key {info['key']}, {info['machine']}, last checked {info['last_check']}")


if __name__ == "__main__":
    main()
