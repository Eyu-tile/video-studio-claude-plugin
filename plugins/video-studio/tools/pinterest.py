#!/usr/bin/env python3
"""Pinterest references: real photos to study or to steer a generation (light, pose, framing, setting, mood).

Two ways in, both Pinterest's own (no scraping of search pages, which its terms forbid):
  vs pin add <pin url>... --project P         pins you picked: the image through Pinterest's public oEmbed
                                              (pin.it short links work), largest size, saved to refs/pinterest/
  vs pin boards                               your boards (official API v5; needs a Pinterest token)
  vs pin board <board url|id|name> --project P [--limit 50]   every pin on one of your boards
  vs pin list --project P                     what's saved, with creators and links
  vs pin sheet --project P -o refs.png        contact sheet of the saved refs

Every image is logged in <project>/assets/credits.json as "reference only": the rights stay with whoever made it.
Use refs for what a shot should feel like, never as footage, and never to copy a real person's face or a
photographer's picture into an ad (see skills/pinterest-refs/SKILL.md).

Token: the Pinterest API reads `Authorization: Bearer <token>`. In a cloud session the network proxy adds it
(ask for it with request_credential for api.pinterest.com); elsewhere set PINTEREST_TOKEN.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json  # noqa: E402

OEMBED = os.environ.get("VS_PIN_OEMBED", "https://www.pinterest.com/oembed.json")
API = os.environ.get("VS_PIN_API", "https://api.pinterest.com/v5")
SIZES = ("originals", "1200x", "736x", "564x", "474x", "236x")
LICENSE = "Pinterest pin: reference only, rights stay with the original creator; not for publishing"


def get_json(url, token=False):
    hdr = []
    if token:
        hdr = [f"Authorization: Bearer {os.environ.get('PINTEREST_TOKEN', 'proxy-injected')}"]
    p = subprocess.run(["curl", "-sS", "-L", "--max-time", "60", "-w", "\n%{http_code}", *sum((["-H", h] for h in hdr), []),
                        url], capture_output=True, text=True)
    body, _, code = p.stdout.rpartition("\n")
    if code != "200":
        if token and code in ("401", "403"):
            die(f"Pinterest API {code}: no valid token. In a cloud session ask for a credential for api.pinterest.com "
                f"(request_credential); elsewhere export PINTEREST_TOKEN. {body[:200]}")
        die(f"{url}: HTTP {code} {body[:200]}")
    return json.loads(body)


def resolve_pin_url(url):
    """pin.it short links -> the pinterest.com/pin/<id>/ page."""
    if re.search(r"/pin/\d+", url):
        return url
    p = subprocess.run(["curl", "-sS", "-L", "--max-time", "30", "-o", "/dev/null", "-w", "%{url_effective}", url],
                       capture_output=True, text=True)
    eff = p.stdout.strip()
    if not re.search(r"/pin/\d+", eff):
        die(f"{url}: not a pin link (resolved to {eff or 'nothing'})")
    return eff


def pin_id(url):
    m = re.search(r"/pin/(?:[^/]*--)?(\d+)", url)
    return m.group(1) if m else None


def best_image(url):
    """Largest i.pinimg.com size that exists for this image."""
    m = re.match(r"(https?://[^/]+/(?:[^/]+/)*?)(originals|\d+x\d*)(/.+)$", url or "")
    if not m:
        return url
    for s in SIZES:
        cand = f"{m.group(1)}{s}{m.group(3)}"
        p = subprocess.run(["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "20", "-r", "0-0",
                            cand], capture_output=True, text=True)
        if p.stdout.strip() in ("200", "206"):
            return cand
    return url


def refs_dir(a):
    if a.to:
        return Path(a.to)
    if not a.project:
        die("say where they go: --project <dir> or --to <dir>")
    return Path(a.project) / "refs" / "pinterest"


def ledger(project_or_dir, entry):
    from assets import ledger_add
    ledger_add(project_or_dir, entry)


def save_pin(a, pid, img_url, meta):
    d = refs_dir(a)
    d.mkdir(parents=True, exist_ok=True)
    ext = Path(urllib.parse.urlparse(img_url).path).suffix or ".jpg"
    out = d / f"pin_{pid}{ext}"
    if not out.exists() or a.force:
        p = subprocess.run(["curl", "-sS", "-L", "--fail", "--max-time", "120", "-o", str(out), img_url],
                           capture_output=True, text=True)
        if p.returncode:
            print(f"  {pid}: download failed ({p.stderr.strip()[-120:]})")
            return None
    idx_f = d / "index.json"
    idx = load_json(idx_f) if idx_f.exists() else {"pins": {}}
    rec = {"pin": pid, "file": out.name, "image": img_url, "page": f"https://www.pinterest.com/pin/{pid}/",
           "title": meta.get("title"), "creator": meta.get("author"), "creator_url": meta.get("author_url"),
           "board": meta.get("board"), "link": meta.get("link"), "saved": time.strftime("%Y-%m-%d %H:%M"),
           "use": "reference only"}
    idx["pins"][pid] = {**idx["pins"].get(pid, {}), **{k: v for k, v in rec.items() if v}}
    save_json(idx_f, idx)
    ledger(d, {"file": str(out.resolve()), "kind": "reference", "source": "pinterest", "page_url": rec["page"],
               "title": rec["title"], "author": rec["creator"], "license": LICENSE, "attribution_required": False,
               "publishable": False, "downloaded": rec["saved"]})
    return out


def cmd_add(a):
    n = 0
    for url in a.urls:
        page = resolve_pin_url(url.strip())
        pid = pin_id(page)
        if not pid:
            print(f"  {url}: no pin id")
            continue
        q = urllib.parse.urlencode({"url": f"https://www.pinterest.com/pin/{pid}/"})
        meta = get_json(f"{OEMBED}?{q}")
        img = best_image(meta.get("thumbnail_url"))
        if not img:
            print(f"  {pid}: no image in the embed (video pin or private)")
            continue
        out = save_pin(a, pid, img, {"title": meta.get("title"), "author": meta.get("author_name"),
                                     "author_url": meta.get("author_url")})
        if out:
            n += 1
            print(f"  {pid}: {out}  ({meta.get('author_name') or 'unknown creator'})")
    print(f"{n} pin(s) saved as references -> {refs_dir(a)}")


def api_pages(path, limit):
    items, bookmark = [], None
    while True:
        sep = "&" if "?" in path else "?"
        url = f"{API}{path}{sep}page_size=100" + (f"&bookmark={urllib.parse.quote(bookmark)}" if bookmark else "")
        j = get_json(url, token=True)
        items += j.get("items", [])
        bookmark = j.get("bookmark")
        if not bookmark or len(items) >= limit:
            return items[:limit]


def cmd_boards(a):
    for b in api_pages("/boards", 500):
        print(f"{b['id']}  {b.get('pin_count', '?'):>4} pins  {b.get('name')}  ({b.get('privacy', '').lower()})")


def find_board(ref):
    if re.fullmatch(r"\d+", ref):
        return ref
    m = re.search(r"pinterest\.[^/]+/([^/]+)/([^/?#]+)", ref)
    want = urllib.parse.unquote(m.group(2) if m else ref).replace("-", " ").strip().lower()
    for b in api_pages("/boards", 500):
        if (b.get("name") or "").strip().lower() == want or re.sub(r"[^a-z0-9]+", " ", (b.get("name") or "").lower()
                                                                     ).strip() == want:
            return b["id"]
    die(f"no board '{ref}' on this account (vs pin boards)")


def pin_image(p):
    imgs = ((p.get("media") or {}).get("images") or {})
    for k in ("originals", "1200x", "600x", "400x300", "150x150"):
        if imgs.get(k, {}).get("url"):
            return best_image(imgs[k]["url"])
    return None


def cmd_board(a):
    bid = find_board(a.board)
    pins = api_pages(f"/boards/{bid}/pins", a.limit)
    n = 0
    for p in pins:
        img = pin_image(p)
        if not img:
            continue
        if save_pin(a, p["id"], img, {"title": p.get("title") or p.get("description"), "board": bid,
                                      "link": p.get("link"), "author": (p.get("pin_metrics") or {}).get("creator")}):
            n += 1
    print(f"{n} of {len(pins)} pins saved as references -> {refs_dir(a)}")


def cmd_list(a):
    f = refs_dir(a) / "index.json"
    if not f.exists():
        die("no Pinterest refs here yet (vs pin add / vs pin board)")
    for p in load_json(f)["pins"].values():
        print(f"{p['file']:<28} {(p.get('creator') or '?')[:24]:<24} {(p.get('title') or '')[:50]:<50} {p['page']}")


def cmd_sheet(a):
    from PIL import Image, ImageDraw
    d = refs_dir(a)
    files = sorted(x for x in d.glob("pin_*") if x.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    if not files:
        die("no refs to show")
    W, H, C = 240, 320, a.cols
    rows = (len(files) + C - 1) // C
    s = Image.new("RGB", (C * (W + 4), rows * (H + 4)), "white")
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        im.thumbnail((W, H))
        c = Image.new("RGB", (W, H), "black")
        c.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
        dr = ImageDraw.Draw(c)
        dr.rectangle((0, 0, W, 14), fill="black")
        dr.text((3, 1), f.stem.replace("pin_", ""), fill="yellow")
        s.paste(c, ((i % C) * (W + 4), (i // C) * (H + 4)))
    s.save(a.out)
    print(f"{a.out}: {len(files)} refs")


def main():
    ap = argparse.ArgumentParser(prog="vs pin", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add")
    s.add_argument("urls", nargs="+")
    s = sub.add_parser("board")
    s.add_argument("board", help="board url, id or name (one of yours)")
    s.add_argument("--limit", type=int, default=50)
    sub.add_parser("boards")
    sub.add_parser("list")
    s = sub.add_parser("sheet")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--cols", type=int, default=6)
    for p in sub.choices.values():
        p.add_argument("--project")
        p.add_argument("--to", help="folder instead of <project>/refs/pinterest")
        p.add_argument("--force", action="store_true")
    a = ap.parse_args()
    {"add": cmd_add, "board": cmd_board, "boards": cmd_boards, "list": cmd_list, "sheet": cmd_sheet}[a.cmd](a)


if __name__ == "__main__":
    main()
