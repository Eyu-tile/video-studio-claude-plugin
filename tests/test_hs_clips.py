"""`vs hyperscale clips`: import generations + Library items, keep the account email out, thumbs, notes, find, sheet, md."""
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "plugins" / "video-studio" / "tools"


def sh(*cmd, ok=True, env=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env)
    if ok and p.returncode:
        raise AssertionError(f"{cmd}\n{p.stdout}\n{p.stderr[-3000:]}")
    return p


class ClipsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-clips-"))
        srv = cls.tmp / "srv" / "generations" / "someone@example.com"
        srv.mkdir(parents=True)
        (cls.tmp / "srv" / "library").mkdir()
        sh("ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=25:d=3", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", srv / "aaaa1111-0000-0000-0000-000000000001.mp4")
        sh("ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=pink:s=180x320", "-frames:v", "1",
           srv / "bbbb2222-0000-0000-0000-000000000002.png")
        shutil.copy(srv / "aaaa1111-0000-0000-0000-000000000001.mp4", cls.tmp / "srv" / "library" / "lib1.mp4")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(cls.tmp / "srv"))
        handler.log_message = lambda *a: None
        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        gen = {"items": [
            {"id": "aaaa1111-0000-0000-0000-000000000001", "status": "done", "model": "Seedance 2.5", "output": "video",
             "prompt": "Vertical 9:16 real UGC phone video at night. A 64-year-old woman with silver hair rolls the "
                       "rose quartz roller down her neck in her bathroom, propped phone.",
             "url": f"{base}/generations/someone@example.com/aaaa1111-0000-0000-0000-000000000001.mp4",
             "usd": "$1.58", "made_by": "someone@example.com", "created_at": "2026-11-29T10:00:00+00:00"},
            {"id": "bbbb2222-0000-0000-0000-000000000002", "status": "done", "model": "GPT Image 2.5", "output": "image",
             "prompt": "Photorealistic three-panel character reference sheet of one real woman, blonde.",
             "url": f"{base}/generations/someone@example.com/bbbb2222-0000-0000-0000-000000000002.png",
             "usd": "$0.05", "made_by": "someone@example.com", "created_at": "2026-11-28T10:00:00+00:00"},
            {"id": "cccc3333-0000-0000-0000-000000000003", "status": "failed", "model": "Flux 2 Pro", "output": "image",
             "prompt": "x", "url": None, "made_by": "someone@example.com", "created_at": "2026-11-28T09:00:00+00:00"}]}
        lib = {"items": [{"id": "lib00001", "kind": "video", "title": "Woman rolling oil on neck",
                          "url": f"{base}/library/lib1.mp4", "product": "50ml Castor Oil Roll On", "angle": "Smooth neck",
                          "tags": {"action": "Rolling on", "age": "55+"}, "made_by": "Max",
                          "generation_id": "aaaa1111-0000-0000-0000-000000000001", "saved_at": "2026-11-29T11:00:00"}]}
        (cls.tmp / "gen.json").write_text(json.dumps(gen))
        (cls.tmp / "lib.json").write_text(json.dumps(lib))
        cls.env = {**os.environ, "VS_WORKSPACE": str(cls.tmp / "ws")}

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def clips(self, *args, ok=True):
        return sh(sys.executable, TOOLS / "hs_clips.py", *args, "--brand", "Demo", ok=ok, env=self.env)

    def test_cycle(self):
        out = self.clips("import", self.tmp / "gen.json", self.tmp / "lib.json").stdout
        self.assertIn("3 new", out)                                   # the failed one is skipped
        d = self.tmp / "ws" / "library" / "Demo" / "clips"
        raw = (d / "index.json").read_text()
        self.assertNotIn("someone@example.com", raw)                  # email never in the committed index
        self.assertEqual((d / ".owner").read_text(), "someone@example.com")
        self.assertIn(".owner", (d / ".gitignore").read_text())
        idx = json.loads(raw)["clips"]
        v = idx["aaaa1111-0000-0000-0000-000000000001"]
        self.assertIn("{owner}", v["url"])
        self.assertEqual(v["made_by"], "me")
        self.assertIn("bathroom", v["tags"]["place"])
        self.assertIn("night", v["tags"]["light"])
        self.assertIn("roll-on", v["tags"]["product"])
        self.assertEqual(v["tags"]["age"], ["55+"])
        self.assertEqual(v["in_library"], "lib00001")
        self.assertIn("character sheet", idx["bbbb2222-0000-0000-0000-000000000002"]["tags"]["topic"])
        self.clips("thumbs")
        idx = json.loads((d / "index.json").read_text())["clips"]
        self.assertTrue((d / idx["aaaa1111-0000-0000-0000-000000000001"]["thumb"]).exists())
        self.assertAlmostEqual(idx["aaaa1111-0000-0000-0000-000000000001"]["duration"], 3, delta=0.2)
        self.clips("note", "aaaa1111", "--char", "Silver night woman", "--rate", "4", "--use", "broll,neck",
                   "--text", "best neck roll", "--brief", "474")
        self.clips("note", "bbbb2222", "--bad")
        f = self.clips("find", "neck", "--tag", "place=bathroom", "--kind", "video").stdout
        self.assertIn("aaaa1111", f)
        self.assertIn("best neck roll", f)
        self.assertNotIn("bbbb2222", self.clips("find").stdout)        # --bad hides it
        self.assertIn("bbbb2222", self.clips("find", "--all").stdout)
        self.assertIn("someone@example.com/aaaa1111", self.clips("url", "aaaa1111").stdout)
        self.clips("sheet", "--char", "Silver night woman", "-o", self.tmp / "s.jpg")
        self.assertTrue((self.tmp / "s.jpg").exists())
        self.clips("md")
        md = (d / "CLIPS.md").read_text()
        self.assertIn("Silver night woman", md)
        self.assertIn("best neck roll", md)


if __name__ == "__main__":
    unittest.main()
