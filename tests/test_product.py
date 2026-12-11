"""Product checks: add-on manifest, `vs version`, `vs addons`, and the release gate (scripts/check_release.py).

These guard the packaged product: every add-on points at real skills and commands, versions agree
everywhere, and the release check passes on the repository as committed.

Run: python3 -m unittest tests.test_product -v
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "video-studio"
VS = PLUGIN / "cli" / "vs"


def run(*args, env=None, ok=True):
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    if ok and p.returncode != 0:
        raise AssertionError(f"{' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-2000:]}")
    return p


class AddonManifestTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((PLUGIN / "addons.json").read_text())
        self.vs_text = VS.read_text()

    def test_schema_and_unique_ids(self):
        self.assertEqual(self.data["schema"], 1)
        ids = [a["id"] for a in self.data["addons"]]
        self.assertEqual(len(ids), len(set(ids)))
        for a in self.data["addons"]:
            for field in ("id", "name", "summary", "needs", "setup", "check"):
                self.assertIn(field, a, f"{a.get('id')}: {field}")
            self.assertRegex(a["id"], r"^[a-z][a-z0-9-]+$")

    def test_skills_and_commands_exist(self):
        for a in self.data["addons"]:
            for s in a.get("skills", []):
                self.assertTrue((PLUGIN / "skills" / s / "SKILL.md").exists(), f"{a['id']}: skill {s}")
            for c in a.get("commands", []):
                word = c.split()[1]
                self.assertRegex(self.vs_text, rf"[|( ]{re.escape(word)}[|)]", f"{a['id']}: command {c}")

    def test_key_check_names_are_known_providers(self):
        sys.path.insert(0, str(PLUGIN / "tools"))
        import keys
        for a in self.data["addons"]:
            for p in a["check"].get("keys_any", []):
                self.assertIn(p, keys.PROVIDERS, f"{a['id']}: {p}")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.env = {"HOME": self.home, "VS_KEYS_DIR": str(Path(self.home) / "keys"),
                    "VS_WORKSPACE": str(Path(self.home) / "ws"), "PEXELS_API_KEY": ""}

    def test_version_matches_manifests(self):
        v = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
        m = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual([p["version"] for p in m["plugins"] if p["name"] == "video-studio"], [v])
        self.assertEqual(run(VS, "version").stdout.strip(), f"video-studio {v}")
        self.assertEqual(run(VS, "--version").stdout.strip(), f"video-studio {v}")

    def test_addons_status_follows_keys(self):
        off = run(VS, "addons", "check", "stock-media", env=self.env, ok=False)
        self.assertEqual(off.returncode, 1)
        on = run(VS, "addons", "check", "stock-media", env={**self.env, "PEXELS_API_KEY": "test-key-1234"})
        self.assertIn("ready", on.stdout)
        self.assertNotIn("test-key-1234", on.stdout)                       # keys are never printed
        rows = json.loads(run(VS, "addons", "--json", env=self.env).stdout)["addons"]
        self.assertEqual({r["id"]: r["status"] for r in rows}["stock-media"], "not set up")
        self.assertNotEqual(run(VS, "addons", "show", "nope", env=self.env, ok=False).returncode, 0)

    def test_drive_delivery_ready_once_configured(self):
        style = Path(self.env["VS_WORKSPACE"]) / "style"
        style.mkdir(parents=True)
        (style / "delivery.json").write_text("{}")
        self.assertIn("ready", run(VS, "addons", "check", "drive-delivery", env=self.env).stdout)


class ReleaseGateTest(unittest.TestCase):
    def test_check_release_passes(self):
        p = run(sys.executable, ROOT / "scripts" / "check_release.py", ok=False)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_check_release_catches_denylisted_words(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("# terms that must never ship\nadd-on manifest\n")   # a phrase that does occur
        p = run(sys.executable, ROOT / "scripts" / "check_release.py", "--denylist", f.name, ok=False)
        os.unlink(f.name)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("denylisted", p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
