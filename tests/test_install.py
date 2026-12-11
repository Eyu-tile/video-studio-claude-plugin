"""Selling and installing: licence keys (vs license + the gate before each command), the one-click installer,
vs cloud init, and first-run setup in the session hook.

The stores (Lemon Squeezy, Gumroad) are a local fake server; the agents (claude, codex) are fake commands that
record what they were asked to do; HOME is a temporary folder. Nothing real is installed or contacted.

Run: python3 -m unittest tests.test_install -v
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
PLUGIN = ROOT / "plugins" / "video-studio"
VS = PLUGIN / "cli" / "vs"


class FakeStore(BaseHTTPRequestHandler):
    calls = []
    down = False

    def log_message(self, *a):
        pass

    def do_POST(self):
        if FakeStore.down:
            self.send_response(503)
            self.end_headers()
            return
        n = int(self.headers.get("Content-Length") or 0)
        f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}
        FakeStore.calls.append((self.path, f))
        key = f.get("license_key")
        code, body = 200, {}
        if self.path == "/v1/licenses/activate":
            if key in ("GOOD", "OTHER"):
                body = {"activated": True, "license_key": {"status": "active", "activation_limit": 2, "activation_usage": 1},
                        "instance": {"id": "inst-1"}, "meta": {"product_id": 111 if key == "GOOD" else 999}}
            else:
                code, body = 400, {"activated": False, "error": "license_key not found."}
        elif self.path == "/v1/licenses/validate":
            if key == "GOOD":
                body = {"valid": True, "license_key": {"status": "active"}, "meta": {"product_id": 111}}
            else:
                code, body = 404, {"valid": False, "error": "license_key not found.", "license_key": {"status": "disabled"}}
        elif self.path == "/v1/licenses/deactivate":
            body = {"deactivated": True}
        elif self.path == "/v2/licenses/verify":
            if key == "GOOD":
                body = {"success": True, "uses": 1, "purchase": {"refunded": False}}
            elif key == "REFUND":
                body = {"success": True, "uses": 1, "purchase": {"refunded": True}}
            else:
                code, body = 404, {"success": False, "message": "That license does not exist for the provided product."}
        else:
            code = 404
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-install-"))
        cls.srv = HTTPServer(("127.0.0.1", 0), FakeStore)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.api = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        FakeStore.calls.clear()
        FakeStore.down = False
        self.home = Path(tempfile.mkdtemp(dir=self.tmp))
        self.cfg = self.home / "license-config.json"

    def env(self, provider="lemonsqueezy", product="111", **extra):
        self.cfg.write_text(json.dumps({"provider": provider, "product_id": product, "store_url": "https://store.example/vs",
                                        "check_days": 14, "grace_days": 30}))
        base = {k: v for k, v in os.environ.items() if not k.startswith(("VS_", "CLAUDE"))}
        return {**base, "HOME": str(self.home), "VS_LICENSE_CONFIG": str(self.cfg), "VS_LICENSE_API": self.api,
                "VS_LICENSE_FILE": str(self.home / "lic.json"), **extra}

    def lic(self, *args, env, ok=True):
        p = subprocess.run(["python3", str(PLUGIN / "tools" / "license.py"), *args], capture_output=True, text=True, env=env)
        if ok and p.returncode:
            self.fail(f"license {args}: {p.returncode}\n{p.stdout}\n{p.stderr}")
        return p


class LicenseTest(Base):
    def test_lemonsqueezy_activate_validate_deactivate(self):
        env = self.env()
        p = self.lic("activate", "GOOD", env=env)
        self.assertIn("1 of 2 machines", p.stdout)
        st = json.loads((self.home / "lic.json").read_text())
        self.assertEqual(st["instance_id"], "inst-1")
        self.assertEqual(oct((self.home / "lic.json").stat().st_mode & 0o777), "0o600")
        self.assertNotIn(os.uname().nodename, FakeStore.calls[0][1]["instance_name"])   # anonymous machine label
        self.assertEqual(self.lic("gate", env=env).returncode, 0)
        self.assertEqual(len(FakeStore.calls), 1)                                        # no re-check while fresh
        st["last_ok"] -= 15 * 86400
        (self.home / "lic.json").write_text(json.dumps(st))
        self.assertEqual(self.lic("gate", env=env).returncode, 0)
        self.assertEqual(FakeStore.calls[-1][0], "/v1/licenses/validate")
        self.assertEqual(FakeStore.calls[-1][1]["instance_id"], "inst-1")
        self.assertIn("license: active", self.lic("status", env=env).stdout)
        self.lic("deactivate", env=env)
        self.assertEqual(FakeStore.calls[-1][0], "/v1/licenses/deactivate")
        self.assertFalse((self.home / "lic.json").exists())

    def test_bad_key_and_wrong_product(self):
        env = self.env()
        p = self.lic("activate", "NOPE", env=env, ok=False)
        self.assertEqual(p.returncode, 4)
        self.assertIn("not found", p.stderr)
        self.assertNotIn("..", p.stderr)                        # the store's message already ends with a full stop
        self.assertIn("store.example", p.stderr)
        p = self.lic("activate", "OTHER", env=env, ok=False)
        self.assertIn("different product", p.stderr)
        self.assertFalse((self.home / "lic.json").exists())

    def test_gate_needs_key_and_blocks_vs_commands(self):
        env = self.env()
        self.assertEqual(self.lic("gate", env=env, ok=False).returncode, 3)
        # vs reads the plugin's own defaults/license.json to decide whether to gate; use a copy of the plugin
        plug = self.home / "plug"
        shutil.copytree(PLUGIN, plug, ignore=shutil.ignore_patterns("target", "__pycache__"))
        (plug / "defaults" / "license.json").write_text(self.cfg.read_text())
        env.pop("VS_LICENSE_CONFIG")
        vs = [str(plug / "cli" / "vs")]
        p = subprocess.run(vs + ["probe", "x"], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 3)
        self.assertIn("vs license activate", p.stderr)
        for free in (["version"], ["license", "status"], ["where"]):
            self.assertEqual(subprocess.run(vs + free, capture_output=True, text=True, env=env).returncode, 0, free)
        subprocess.run(vs + ["license", "activate", "GOOD"], check=True, capture_output=True, env=env)
        p = subprocess.run(vs + ["edl", "--help"], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_revoked_key_stops_at_next_check_and_offline_grace(self):
        env = self.env()
        self.lic("activate", "GOOD", env=env)
        st = json.loads((self.home / "lic.json").read_text())
        st["last_ok"] -= 20 * 86400
        (self.home / "lic.json").write_text(json.dumps(st))
        FakeStore.down = True                                   # offline: within the 30-day grace
        self.assertEqual(self.lic("gate", env=env).returncode, 0)
        st["last_ok"] -= 15 * 86400                             # 35 days without a check
        (self.home / "lic.json").write_text(json.dumps(st))
        self.assertEqual(self.lic("gate", env=env, ok=False).returncode, 4)
        FakeStore.down = False
        st["key"] = "REVOKED"
        (self.home / "lic.json").write_text(json.dumps(st))
        p = self.lic("gate", env=env, ok=False)
        self.assertEqual(p.returncode, 4)
        self.assertIn("no longer valid", p.stderr)
        self.assertNotIn("..", p.stderr)
        st = self.lic("status", env=env).stdout
        self.assertTrue(st.startswith("license: INVALID"), st)  # never "active" for a revoked key
        self.assertIn("vs license activate", st)

    def test_gumroad(self):
        env = self.env(provider="gumroad", product="prod-abc")
        self.lic("activate", "GOOD", env=env)
        self.assertEqual(FakeStore.calls[0][1], {"product_id": "prod-abc", "license_key": "GOOD", "increment_uses_count": "true"})
        p = self.lic("activate", "REFUND", env=env, ok=False)
        self.assertIn("refunded", p.stderr)

    def test_cloud_env_key_takes_no_seat(self):
        env = self.env(VS_LICENSE_KEY="GOOD")
        self.assertEqual(self.lic("gate", env=env).returncode, 0)
        self.assertEqual(FakeStore.calls[0][0], "/v1/licenses/validate")
        self.assertFalse(json.loads((self.home / "lic.json").read_text())["seat"])

    def test_unlicensed_build_needs_nothing(self):
        env = self.env(provider="")
        self.assertEqual(self.lic("gate", env=env).returncode, 0)
        self.assertIn("not required", self.lic("status", env=env).stdout)


class InstallerTest(Base):
    def fake_agents(self):
        bindir = self.home / "fakebin"
        bindir.mkdir()
        log = self.home / "agents.log"
        for name in ("claude", "codex"):
            f = bindir / name
            f.write_text(f'#!/bin/bash\necho "{name} $*" >> "{log}"\n')
            f.chmod(0o755)
        (self.home / ".gemini" / "config" / "skills").mkdir(parents=True)
        return bindir, log

    def unpacked(self, licensed):
        rel = self.home / "download" / "video-studio-x"
        rel.mkdir(parents=True)
        for p in (".claude-plugin", "install", "docs"):
            shutil.copytree(ROOT / p, rel / p)
        for f in ("Install Video Studio (Linux).sh", "Install Video Studio.command"):
            shutil.copy2(ROOT / f, rel / f)
        shutil.copytree(PLUGIN, rel / "plugins" / "video-studio", ignore=shutil.ignore_patterns("target", "__pycache__"))
        if licensed:
            (rel / "plugins" / "video-studio" / "defaults" / "license.json").write_text(self.cfg.read_text())
        return rel

    def test_installs_for_every_agent_and_activates(self):
        env = self.env()
        bindir, log = self.fake_agents()
        rel = self.unpacked(licensed=True)
        env.pop("VS_LICENSE_CONFIG")
        env.update({"PATH": f"{bindir}:{env['PATH']}", "SHELL": "/bin/bash"})
        p = subprocess.run(["bash", str(rel / "install" / "install.sh"), "--key", "GOOD", "--no-setup", "--yes"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        ver = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
        dest = self.home / ".video-studio" / ver
        self.assertTrue((dest / "plugins" / "video-studio" / "cli" / "vs").exists())
        calls = log.read_text()
        self.assertIn(f"claude plugin marketplace add {dest}", calls)
        self.assertIn("claude plugin install video-studio@video-studio-marketplace --scope user", calls)
        self.assertIn(f"codex plugin marketplace add {dest}", calls)
        self.assertIn("codex plugin add video-studio@video-studio-marketplace", calls)
        sk = self.home / ".gemini" / "config" / "skills"
        self.assertTrue((sk / "brand-studio" / "SKILL.md").exists())
        self.assertGreater(len([d for d in sk.iterdir() if (d / "SKILL.md").exists()]), 20)
        self.assertIn("activated", p.stdout)
        self.assertTrue((self.home / "lic.json").exists())
        # vs on PATH works after the download is gone
        shutil.rmtree(self.home / "download")
        w = subprocess.run([str(self.home / ".local" / "bin" / "vs"), "version"], capture_output=True, text=True, env=env)
        self.assertEqual(w.stdout.strip(), f"video-studio {ver}")
        self.assertIn("video-studio: PATH", (self.home / ".bashrc").read_text())

    def test_only_some_agents_and_missing_agents(self):
        env = self.env(provider="")
        bindir, log = self.fake_agents()
        rel = self.unpacked(licensed=False)
        env.update({"PATH": f"{bindir}:{env['PATH']}"})
        p = subprocess.run(["bash", str(rel / "install" / "install.sh"), "--agents", "codex", "--no-setup", "--yes"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("claude ", log.read_text())
        self.assertIn("no licence needed", p.stdout)
        self.assertFalse(any((self.home / ".gemini" / "config" / "skills").iterdir()))


    def test_launcher_and_files_without_exec_bits(self):
        # a zip unpacked by a tool that drops file modes (Windows Explorer, some downloads), run without a terminal
        env = self.env(provider="")
        bindir, _ = self.fake_agents()
        rel = self.unpacked(licensed=False)
        for f in rel.rglob("*"):
            if f.is_file():
                f.chmod(0o644)
        env.update({"PATH": f"{bindir}:{env['PATH']}"})
        for launcher in ("Install Video Studio (Linux).sh", "Install Video Studio.command"):
            p = subprocess.run(["bash", str(rel / launcher), "--no-setup", "--yes"], capture_output=True, text=True,
                               env=env, stdin=subprocess.DEVNULL)
            self.assertEqual(p.returncode, 0, launcher + p.stdout + p.stderr)
        ver = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
        plug = self.home / ".video-studio" / ver / "plugins" / "video-studio"
        for f in ("cli/vs", "hooks/session-start.sh", "tools/setup.sh"):
            self.assertTrue(os.access(plug / f, os.X_OK), f)
        # the session hook still runs for a plugin folder whose vs lost its executable bit
        (plug / "cli" / "vs").chmod(0o644)
        envf = self.home / "claude.env"
        envf.write_text("")
        subprocess.run(["bash", str(plug / "hooks" / "session-start.sh")], capture_output=True, text=True,
                       env={**env, "CLAUDE_PLUGIN_ROOT": str(plug), "CLAUDE_ENV_FILE": str(envf), "VS_AUTO_SETUP": "0"})
        self.assertIn(f"{plug}/cli", envf.read_text())


class CloudAndHookTest(Base):
    def test_cloud_init(self):
        repo = self.home / "shop-ads"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / "CLAUDE.md").write_text("# Team notes\n")
        env = self.env(provider="")
        p = subprocess.run([str(VS), "cloud", "init", "--dir", str(repo)], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue((repo / ".video-studio" / "plugin" / "cli" / "vs").exists())
        self.assertTrue((repo / ".claude" / "skills" / "video-edit" / "SKILL.md").exists())
        self.assertTrue((repo / ".agents" / "skills" / "video-edit" / "SKILL.md").exists())
        self.assertIn("# Team notes", (repo / "CLAUDE.md").read_text())
        self.assertIn("video-studio:start", (repo / "AGENTS.md").read_text())
        self.assertIn('for d in "shop-ads" .; do', p.stdout)
        self.assertIn("VS_LICENSE_KEY", p.stdout)
        p2 = subprocess.run([str(VS), "cloud", "init", "--dir", str(repo)], capture_output=True, text=True, env=env)
        self.assertNotEqual(p2.returncode, 0)
        subprocess.run([str(VS), "cloud", "init", "--dir", str(repo), "--update"], check=True, capture_output=True, env=env)
        self.assertEqual((repo / "CLAUDE.md").read_text().count("video-studio:start"), 1)

    def test_cloud_setup_script_runs(self):
        # the printed script, run in a fresh shell where the cloud would: above the checkout (Claude Code) or inside
        # it (Codex cloud); the checkout is named after the remote and was committed from Windows (no exec bits)
        repo = self.home / "local-name"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", "git@github.com:acme/shop-ads.git"], check=True)
        env = self.env(provider="")
        subprocess.run([str(VS), "cloud", "init", "--dir", str(repo)], check=True, capture_output=True, env=env)
        script = (repo / ".video-studio" / "cloud-setup.sh").read_text()
        self.assertIn('"shop-ads"', script)
        for where in ("parent", "inside"):
            box = self.home / where
            co = box / "work" / "shop-ads"
            shutil.copytree(repo, co)
            for f in co.rglob("*"):
                if f.is_file():
                    f.chmod(0o644)
            (box / "bin").mkdir()
            run = script.replace("/usr/local/bin/vs", str(box / "bin" / "vs")).replace("vs setup", "vs version")
            p = subprocess.run(["bash", "-c", run], cwd=co.parent if where == "parent" else co, capture_output=True,
                               text=True, env={"HOME": str(self.home), "PATH": f"{box / 'bin'}:/usr/bin:/bin"})
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("video-studio ", p.stdout, where + p.stderr)
            self.assertTrue(os.access(co / ".video-studio" / "plugin" / "cli" / "vs", os.X_OK))

    def test_new_project_names(self):
        env = self.env(provider="", VS_WORKSPACE=str(self.home / "ws"))
        p = subprocess.run([str(VS), "new", "--help"], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 2)
        self.assertFalse((self.home / "ws" / "projects" / "--help").exists())
        subprocess.run([str(VS), "new", "R&D cut"], check=True, capture_output=True, env=env)
        self.assertIn("R&D cut", (self.home / "ws" / "projects" / "R&D cut" / "project.md").read_text())

    def test_setup_marker_ignores_missing_licence(self):
        # a licensed build set up before the key is entered: the tools are ready, so first-run setup must not be
        # marked failed (the session hook would keep saying "needs a hand" after activation)
        venv = self.home / "venv"
        (venv / "bin").mkdir(parents=True)
        py = venv / "bin" / "python"
        py.write_text('#!/bin/sh\n[ "$1" = -c ] && exit 0\nexec python3 "$@"\n')   # every module "installed"
        py.chmod(0o755)
        state = self.home / "state"
        env = self.env(VS_VENV=str(venv), VS_STATE_DIR=str(state), VS_ROOT=str(PLUGIN))
        p = subprocess.run(["bash", str(PLUGIN / "tools" / "setup.sh")], capture_output=True, text=True, env=env)
        ver = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("not activated", p.stdout)
        self.assertTrue((state / f"setup-{ver}.ok").exists())
        self.assertFalse((state / f"setup-{ver}.failed").exists())
        p = subprocess.run(["bash", str(PLUGIN / "tools" / "setup.sh"), "--check"], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 1)                       # vs doctor still flags the missing licence

    def hook(self, env):
        return subprocess.run(["bash", str(PLUGIN / "hooks" / "session-start.sh")], capture_output=True, text=True,
                              env={**env, "CLAUDE_PLUGIN_ROOT": str(PLUGIN), "CLAUDE_PROJECT_DIR": str(self.home)})

    def test_hook_first_run_states_and_licence_prompt(self):
        ver = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
        state = self.home / "state"
        state.mkdir()
        env = self.env(provider="", VS_STATE_DIR=str(state))
        (state / f"setup-{ver}.lock").mkdir()                    # a setup is running
        self.assertIn("still installing", self.hook(env).stdout)
        (state / f"setup-{ver}.lock").rmdir()
        (state / f"setup-{ver}.failed").write_text("1")
        self.assertIn("needs a hand", self.hook(env).stdout)
        (state / f"setup-{ver}.ok").write_text("1")
        out = self.hook(env).stdout
        self.assertNotIn("installing", out)
        self.assertNotIn("needs a hand", out)
        self.assertNotIn("not activated", out)
        self.assertIn("installing the editing tools", self.hook({**env, "VS_STATE_DIR": str(self.home / "fresh"),
                                                                  "VS_SETUP_CMD": f"touch {self.home}/ran"}).stdout)
        for _ in range(50):
            if (self.home / "ran").exists():
                break
            time.sleep(0.1)
        self.assertTrue((self.home / "ran").exists())


if __name__ == "__main__":
    unittest.main()
