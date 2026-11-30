"""`vs pin`: pin links via oEmbed, the largest image size, boards via the API (token header), credits as reference only."""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "plugins" / "video-studio" / "tools"
JPG = None


class Fake(http.server.BaseHTTPRequestHandler):
    seen_auth = []

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        if u.path == "/oembed.json":
            pid = q["url"][0].rstrip("/").rsplit("/", 1)[-1]
            return self.send(200, json.dumps({"title": f"pin {pid}", "author_name": "A Creator",
                                              "author_url": "https://www.pinterest.com/acreator/",
                                              "thumbnail_url": f"{base}/img/236x/aa/{pid}.jpg"}).encode())
        if u.path.startswith("/img/"):
            size = u.path.split("/")[2]
            if size == "originals":        # pretend originals don't exist, 1200x does
                return self.send(404, b"no", "text/plain")
            return self.send(200, JPG, "image/jpeg")
        if u.path.startswith("/v5/"):
            Fake.seen_auth.append(self.headers.get("Authorization"))
            if not (self.headers.get("Authorization") or "").startswith("Bearer test-token"):
                return self.send(401, b'{"message":"Authentication failed."}')
            if u.path == "/v5/boards":
                return self.send(200, json.dumps({"items": [{"id": "777", "name": "Night routine refs",
                                                             "pin_count": 3}], "bookmark": None}).encode())
            if u.path == "/v5/boards/777/pins":
                if not q.get("bookmark"):
                    items = [{"id": "1001", "title": "lamp", "media": {"images": {
                        "600x": {"url": f"{base}/img/600x/bb/1001.jpg"}}}},
                        {"id": "1002", "title": "video pin", "media": {"media_type": "video"}}]
                    return self.send(200, json.dumps({"items": items, "bookmark": "p2"}).encode())
                return self.send(200, json.dumps({"items": [{"id": "1003", "title": "mirror", "media": {"images": {
                    "1200x": {"url": f"{base}/img/1200x/cc/1003.jpg"}}}}], "bookmark": None}).encode())
        self.send(404, b"?", "text/plain")


class PinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global JPG
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-pin-"))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=teal:s=120x160", "-frames:v",
                        "1", str(cls.tmp / "x.jpg")], check=True)
        JPG = (cls.tmp / "x.jpg").read_bytes()
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        cls.env = {**os.environ, "VS_PIN_OEMBED": f"{base}/oembed.json", "VS_PIN_API": f"{base}/v5"}
        cls.proj = cls.tmp / "proj"
        (cls.proj / "assets").mkdir(parents=True)

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def pin(self, *args, ok=True, env=None):
        p = subprocess.run([sys.executable, str(TOOLS / "pinterest.py"), *map(str, args)], capture_output=True,
                           text=True, env=env or self.env)
        if ok and p.returncode:
            raise AssertionError(p.stdout + p.stderr)
        return p

    def test_add_board_and_credits(self):
        # a pin link -> oEmbed -> the largest size that exists (originals 404 -> 1200x)
        self.pin("add", "https://www.pinterest.com/pin/555/", "--project", self.proj)
        ref = self.proj / "refs" / "pinterest"
        self.assertTrue((ref / "pin_555.jpg").exists())
        idx = json.loads((ref / "index.json").read_text())["pins"]["555"]
        self.assertIn("/1200x/", idx["image"])
        self.assertEqual(idx["creator"], "A Creator")
        cred = json.loads((self.proj / "assets" / "credits.json").read_text())["assets"]
        c = next(x for x in cred if x["source"] == "pinterest")
        self.assertFalse(c["publishable"])
        self.assertIn("reference only", c["license"])
        # boards need a token: a clear message without one
        r = self.pin("boards", ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("api.pinterest.com", r.stderr)
        env = {**self.env, "PINTEREST_TOKEN": "test-token"}
        self.assertIn("Night routine refs", self.pin("boards", env=env).stdout)
        out = self.pin("board", "https://www.pinterest.com/me/night-routine-refs/", "--project", self.proj,
                       env=env).stdout
        self.assertIn("2 of 3 pins saved", out)            # the video pin has no image; pages followed
        self.assertTrue((ref / "pin_1001.jpg").exists() and (ref / "pin_1003.jpg").exists())
        self.assertIn("pin_1003.jpg", self.pin("list", "--project", self.proj).stdout)
        self.pin("sheet", "--project", self.proj, "-o", self.tmp / "s.png")
        self.assertTrue((self.tmp / "s.png").exists())

    def test_not_a_pin(self):
        r = self.pin("add", "https://www.pinterest.com/search/pins/?q=skincare", "--project", self.proj, ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a pin", r.stderr)


if __name__ == "__main__":
    unittest.main()
