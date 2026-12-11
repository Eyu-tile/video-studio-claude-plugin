"""Every `vs ...` command the skills, agents, commands and docs tell an agent to run must exist.

The skills are what a buyer's agent reads. If one names a subcommand, flag or option the CLI does not
have, the agent fails in front of the user. This test pulls every `vs` invocation out of the Markdown
(fenced code blocks and inline `code`), checks the command is one `cli/vs` dispatches, and parses its
arguments with the tool's own argparse parser (patched to stop right after parsing, so nothing runs).

Placeholders such as <edl>, N or CODE are accepted where a number or a fixed choice is expected; in
inline prose a command may leave out required arguments (`vs render` names the command), but a command
in a code block must parse as written.

Run: python3 -m unittest tests.test_skill_commands -v
"""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "video-studio"
VS = PLUGIN / "cli" / "vs"
TOOLS = PLUGIN / "tools"

DOCS = sorted({*PLUGIN.glob("skills/**/*.md"), *PLUGIN.glob("agents/*.md"), *PLUGIN.glob("commands/*.md"),
               *(ROOT / "docs").glob("*.md"), PLUGIN / "README.md", PLUGIN / "SKILLS_GALLERY.md",
               ROOT / "README.md", ROOT / "START HERE.md"})
# Commands vs hands to another program (its own flags) or that take no argparse arguments.
EXTERNAL = {"earshot", "rea", "yt-dlp", "probe", "setup", "doctor", "init", "new", "where", "version", "help",
            "hf"}
HF_SUBS = {"render", "workers"}

# Runs inside a fresh python for one tool: parse each argv with the tool's own parser, then stop.
HARNESS = r'''
import argparse, contextlib, io, json, runpy, sys
tool, argvs = sys.argv[1], json.load(sys.stdin)
class Parsed(Exception):
    pass
orig = argparse.ArgumentParser.parse_args
STRICT = [True]
def optional(parser):  # prose may name a command without its required arguments
    for act in parser._actions:
        act.required = False
        for sub in (act.choices or {}).values() if isinstance(act, argparse._SubParsersAction) else ():
            optional(sub)
    for g in parser._mutually_exclusive_groups:
        g.required = False
def parse_args(self, args=None, namespace=None):
    if not STRICT[0]:
        optional(self)
    orig(self, args, namespace)
    raise Parsed()
argparse.ArgumentParser.parse_args = parse_args
out = []
for argv, STRICT[0] in argvs:
    sys.argv = [tool] + argv
    err, std = io.StringIO(), io.StringIO()
    res = {"argv": argv, "ok": False}
    try:
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(std):
            runpy.run_path(tool, run_name="__main__")
        res["error"] = "did not reach argument parsing"
    except Parsed:
        res["ok"] = True
    except SystemExit as e:
        res["ok"] = e.code in (0, None)
        res["error"] = err.getvalue().strip().splitlines()[-1:] or [str(e.code)]
        res["error"] = res["error"][0]
    except Exception as e:  # noqa: BLE001
        res["error"] = f"{type(e).__name__}: {e}"
    out.append(res)
print(json.dumps(out))
'''


def dispatch():
    """{command: (tool file, fixed leading args)} from the case statement in cli/vs."""
    text = VS.read_text()
    table = {}
    m = re.search(r"^\s*(transcribe\|[a-z_|-]+)\)\s*\n\s*exec \"\$py\" \"\$tools/\$cmd.py\"", text, re.M)
    for c in m.group(1).split("|"):
        table[c] = (TOOLS / f"{c}.py", [])
    for c, f, fixed in re.findall(r"^\s*([a-z_-]+)\) exec \"\$py\" \"\$tools/([a-z_]+)\.py\" ([a-z ]*)\"\$@\"",
                                  text, re.M):
        table[c] = (TOOLS / f"{f}.py", fixed.split())
    for c in re.findall(r"^\s*([A-Za-z|_-]+)\)", text, re.M):
        for w in c.split("|"):
            if w in EXTERNAL and w not in table:
                table[w] = (None, [])
    return table


def setup_flags():
    return set(re.findall(r"^\s*(--[a-z-]+)\) \w+=1 ;;", (TOOLS / "setup.sh").read_text(), re.M))


def key_providers():
    text = (TOOLS / "keys.py").read_text()
    block = text[text.index("PROVIDERS = {"):]
    block = block[:block.index("\n}")]
    return set(re.findall(r'^\s*"([a-z0-9_]+)": \(', block, re.M))


FENCE = re.compile(r"^(\s*)(```|~~~)")
INLINE = re.compile(r"`([^`]+)`")


def _segments(line):
    """Shell command segments in one line: split on ; && || and pipes (not inside quotes), and pull out
    $( ... )."""
    line = re.sub(r"""("[^"]*"|'[^']*')""", lambda m: m.group(0).replace(";", "\0").replace("|", "\1")
                  .replace("&", "\2").replace("#", "\3"), line)
    line = re.sub(r"(^|\s)#.*$", "", line)
    parts = re.findall(r"\$\(([^()]*)\)", line)
    line = re.sub(r"\$\([^()]*\)", "X", line)
    parts += re.split(r"\s*(?:&&|\|\||;|\s\|\s)\s*", line)
    return [p.replace("\0", ";").replace("\1", "|").replace("\2", "&").replace("\3", "#") for p in parts]


def _vs(seg):
    seg = re.sub(r"^\s*(?:[A-Z_][A-Z0-9_]*=\S+\s+)*", "", seg)  # FOO=bar vs ...
    seg = re.sub(r"^(?:time|exec|sudo)\s+", "", seg.strip())
    return re.sub(r"^\S*/cli/vs\b", "vs", seg)


def invocations(path):
    """Yield (line number, text, in_code_block) for every `vs <command> ...` in a Markdown file: fenced and
    indented code blocks are commands to run; inline `code` (which may wrap lines) is prose."""
    lines = path.read_text(errors="replace").splitlines()
    prose = []
    in_code, buf, start = False, "", 0
    for n, line in enumerate(lines, 1):
        if FENCE.match(line):
            in_code = not in_code
            prose.append("")
            continue
        indented = not in_code and re.match(r"    (?:\$ )?vs [a-z]", line)
        if not (in_code or indented):
            prose.append(line)
            continue
        prose.append("")
        if buf:
            line = buf + " " + line.strip()
        else:
            start = n
        if line.rstrip().endswith("\\"):
            buf = line.rstrip()[:-1]
            continue
        buf = ""
        body = re.sub(r"^\s*(\$|>|PS>|!)\s+", "", line)
        for part in body.split(" · "):
            for seg in _segments(part):
                seg = _vs(seg)
                if re.match(r"vs\s+[a-z]", seg):
                    yield start, seg.strip(), True
    text = "\n".join(prose).replace("\\|", "|")
    for m in INLINE.finditer(text):
        n = text.count("\n", 0, m.start()) + 1
        cmd = None
        span = re.sub(r"^!\s*", "", " ".join(m.group(1).split()))
        for seg in re.split(r"\s+(?:&&|;|\||·)\s+", span):
            seg = _vs(seg)
            if re.match(r"vs\s+[a-z]", seg):
                cmd = seg.split()[1]
                yield n, seg, False
            elif cmd and re.match(r"[a-z]", seg):  # `vs a x | b y`: the alternatives of one command
                yield n, ("vs " + seg) if seg.split()[0] == cmd else f"vs {cmd} {seg}", False


PLACEHOLDER = re.compile(r"[<>{}]|^\.\.\.|^[A-Z][A-Z0-9_]*$|^[A-Z]{1,3}\d*$|^X$")


def _join_angles(seg):
    """`<draft edl>` -> `<draft_edl>` so a placeholder stays one argument."""
    out, depth = [], 0
    for ch in seg:
        depth += ch == "<"
        out.append("_" if ch == " " and depth > 0 else ch)
        depth -= ch == ">" and depth > 0
    return "".join(out)


def expand(seg, inline):
    """Turn a documented command into argv lists: drop [ ] around optional parts and a repeat `...`, read a
    `...` value after a flag as a placeholder, and try each alternative of an `a|b|c` token."""
    seg = _join_angles(seg)
    seg = re.sub(r"\s{2,}\((?:or|e\.g\.)[^)]*\)\s*$", "", seg)  # `vs keys ask x   (or y, z)`
    seg = re.sub(r"\s\((?:new|no|or|e\.g\.)\b[^)]*\)", "", seg)  # `(new EDL per hook)`
    try:
        toks = shlex.split(seg, comments=False)
    except ValueError:
        toks = seg.split()
    clean = []
    for t in toks:
        t = t.strip("[]")
        t = re.sub(r"(?<=\S)(\.\.\.|…)$", "", t)
        if t in ("", "...", "…") or t.startswith(("...", "…")):
            if clean and clean[-1].startswith("-"):
                clean.append("X")
            continue
        clean.append(t)
    if inline and len(clean) > 2 and re.fullmatch(r"[a-z]+(/[a-z]+)+", clean[2]):  # `vs sfx plan/apply`
        clean[2] = clean[2].replace("/", "|")
    argvs = [clean]
    for i, t in enumerate(clean):
        if "|" in t and not t.startswith(("http", "'", '"')):
            alts = [a for a in t.split("|") if a]
            if alts:
                argvs = [[*v[:i], a, *v[i + 1:]] for v in argvs for a in alts][:64]
    return argvs


def placeholder_error(err):
    """True when argparse only rejected a placeholder (N, <edl>, CODE) where it wanted a number or choice."""
    m = re.search(r"invalid (?:\w+ )?(?:value|choice): '([^']*)'", err or "")
    return bool(m and PLACEHOLDER.search(m.group(1)))


def check_all(docs=DOCS):
    table, flags, providers = dispatch(), setup_flags(), key_providers()
    found = {}
    for path in docs:
        if not path.exists():
            continue
        for n, seg, code in invocations(path):
            rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name
            found.setdefault(seg, []).append((rel, n, code))
    problems, jobs = [], {}
    for seg, where in found.items():
        inline = not any(c for _, _, c in where)
        argvs = expand(seg, inline)
        cmd = argvs[0][1].rstrip(",.:;)") if len(argvs[0]) > 1 else ""
        if cmd not in table:
            problems.append((where, seg, f"unknown command `vs {cmd}`"))
            continue
        tool, fixed = table[cmd]
        for argv in argvs:
            rest = argv[2:]
            if cmd == "hf" and rest and rest[0] not in HF_SUBS and not rest[0].startswith("-"):
                problems.append((where, seg, f"`vs hf` has no subcommand {rest[0]} (render, workers)"))
                break
            if cmd == "setup" and [f for f in rest if f.startswith("-") and f not in flags]:
                problems.append((where, seg, f"vs setup has no flag {[f for f in rest if f not in flags]}"))
                break
            if cmd == "keys" and len(rest) > 1 and rest[0] in ("ask", "set", "unset", "check") \
                    and not PLACEHOLDER.search(rest[1]) and not rest[1].startswith("-") and rest[1] not in providers:
                problems.append((where, seg, f"vs keys knows no provider {rest[1]!r}"))
                break
            if tool is not None and cmd != "hf":  # hf.py has no parser: running it would render
                jobs.setdefault(tool, []).append((seg, where, fixed + rest))
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "VS_WORKSPACE": f"{tmp}/ws", "VS_BRANDS": f"{tmp}/brands", "VS_KEYS_DIR": f"{tmp}/keys",
               "PYTHONDONTWRITEBYTECODE": "1"}
        for tool, items in jobs.items():
            p = subprocess.run([sys.executable, "-c", HARNESS, str(tool)], input=json.dumps([[a, any(c for _, _, c in w)] for _, w, a in items]),
                               capture_output=True, text=True, cwd=tmp, env=env, timeout=300)
            try:
                results = json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                problems.append(([], tool.name, f"harness failed: {p.stderr[-500:]}"))
                continue
            seen = set()
            for (seg, where, argv), r in zip(items, results):
                err = r.get("error", "")
                if r["ok"] or placeholder_error(err) or seg in seen:
                    continue
                if not any(c for _, _, c in where) and re.search(r"expected one argument", err):
                    continue  # prose naming a flag (`--brand`), not a command to run as written
                seen.add(seg)
                problems.append((where, seg, f"{err}  [argv: {' '.join(argv)}]"))
    return found, problems


class SkillCommandsTest(unittest.TestCase):
    def test_every_documented_vs_command_parses(self):
        found, problems = check_all()
        self.assertGreater(len(found), 200, "expected to find the documented vs commands")
        msg = "\n".join(f"{w[0][0]}:{w[0][1]}  {seg}\n    -> {err}" if w else f"{seg}: {err}"
                        for w, seg, err in problems)
        self.assertEqual(problems, [], "documented commands the CLI does not accept:\n" + msg)

    def test_skill_front_matter_within_platform_limits(self):
        # name: the folder name, lowercase and hyphens, at most 64; description: what and when, at most 1024
        for f in sorted(PLUGIN.glob("skills/*/SKILL.md")) + sorted(PLUGIN.glob("agents/*.md")):
            m = re.match(r"---\n(.*?)\n---", f.read_text(), re.S)
            self.assertTrue(m, f"{f}: no front matter")
            fm = dict(re.findall(r"^(name|description):[ \t]*(.*)$", m.group(1), re.M))
            name, desc = fm.get("name", "").strip(), fm.get("description", "").strip().strip("\"'")
            self.assertRegex(name, r"^[a-z0-9-]{1,64}$", f)
            if f.name == "SKILL.md":
                self.assertEqual(name, f.parent.name, f)
            self.assertTrue(20 <= len(desc) <= 1024, f"{f}: description is {len(desc)} characters")

    def test_addons_doc_table_is_well_formed(self):
        # every add-on row has its 4 cells (a bare | inside `code` splits a cell) and balanced code spans
        rows = [ln for ln in (ROOT / "docs" / "ADDONS.md").read_text().splitlines() if ln.startswith("| **")]
        self.assertTrue(rows)
        for ln in rows:
            cells = re.split(r"(?<!\\)\|", ln.strip())[1:-1]
            self.assertEqual(len(cells), 4, ln)
            for c in cells:
                self.assertEqual(c.count("`") % 2, 0, c)

    def test_checker_catches_bad_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "bad.md"
            md.write_text("Run `vs nosuch thing` or `vs render <edl> --no-such-flag`.\n\n```bash\n"
                          "vs ad render ad.json\nvs keys ask nosuchprovider\nvs setup --bogus\n"
                          "vs edl frobnicate work/edl.json\nvs captions tx.json edl.json -o c --style nosuch\n"
                          "vs render work/edl.json -o out/draft.mp4 --preset reels\n```\n")
            found, problems = check_all([md])
        bad = sorted(seg for _, seg, _ in problems)
        self.assertEqual(bad, sorted(["vs nosuch thing", "vs render <edl> --no-such-flag", "vs ad render ad.json",
                                      "vs keys ask nosuchprovider", "vs setup --bogus",
                                      "vs edl frobnicate work/edl.json",
                                      "vs captions tx.json edl.json -o c --style nosuch"]))


if __name__ == "__main__":
    if "--list" in sys.argv:
        found, problems = check_all()
        for w, seg, err in problems:
            print(f"{w[0][0]}:{w[0][1]}  {seg}\n    -> {err}" if w else f"{seg}: {err}")
        print(f"{len(found)} distinct commands, {len(problems)} problems")
    else:
        unittest.main()
