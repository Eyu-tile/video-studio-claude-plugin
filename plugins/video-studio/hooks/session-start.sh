#!/usr/bin/env bash
# Session start (Claude Code and Codex): make the plugin's `vs` CLI reachable, say which brand this folder is,
# and list open client tasks (vs task) so a returning session can pick up where it left off.
root="${CLAUDE_PLUGIN_ROOT:-${PLUGIN_ROOT:-}}"
[ -n "$root" ] && [ -f "$root/cli/vs" ] || exit 0

if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  # Claude Code: put vs on PATH for every Bash command of this session
  printf 'export PATH="%s/cli:$PATH"\nexport VS_ROOT="%s"\n' "$root" "$root" >> "$CLAUDE_ENV_FILE"
else
  # Codex (no session environment file): link vs into ~/.local/bin, replacing only a link we made before
  bin="$HOME/.local/bin"
  mkdir -p "$bin" 2>/dev/null
  cur="$(readlink "$bin/vs" 2>/dev/null || true)"
  if [ ! -e "$bin/vs" ] || { [ -L "$bin/vs" ] && [ "$cur" != "$root/cli/vs" ] && [[ "$cur" == *video-studio* ]]; }; then
    ln -sfn "$root/cli/vs" "$bin/vs" 2>/dev/null || true
  fi
  case ":$PATH:" in *":$bin:"*) ;; *) echo "video-studio: run tools as \"$root/cli/vs\" (or add ~/.local/bin to PATH)";; esac
fi

# First run after install or update: set up the toolchain in the background (once per version), say how it went.
# VS_AUTO_SETUP=0 turns this off (VS_SETUP_CMD replaces the command, for tests).
ver="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$root/.claude-plugin/plugin.json" | head -1)"
state="${VS_STATE_DIR:-$HOME/.cache/video-studio}"
log="$state/setup-$ver.log"
if [ "${VS_AUTO_SETUP:-1}" != 0 ] && [ ! -f "$state/setup-$ver.ok" ]; then
  mkdir -p "$state" 2>/dev/null
  if [ -f "$state/setup-$ver.failed" ]; then
    echo "video-studio: the automatic tool setup needs a hand. Show the person the ✗ lines of $log, fix what you can, then run \`vs setup\`."
  elif mkdir "$state/setup-$ver.lock" 2>/dev/null; then
    ( if [ -n "${VS_SETUP_CMD:-}" ]; then $VS_SETUP_CMD; else VS_ROOT="$root" bash "$root/cli/vs" setup; fi > "$log" 2>&1; rmdir "$state/setup-$ver.lock" 2>/dev/null ) </dev/null >/dev/null 2>&1 &
    disown 2>/dev/null || true
    echo "video-studio: first run, installing the editing tools in the background (ffmpeg, captions, about 3-5 minutes). Tell the person. Before the first edit, check with \`vs doctor\`; progress is in $log."
  else
    # a lock older than 30 minutes is from a setup that died
    if [ -n "$(find "$state/setup-$ver.lock" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then rmdir "$state/setup-$ver.lock" 2>/dev/null; fi
    echo "video-studio: the editing tools are still installing (progress: $log)."
  fi
fi

# Licence: if this build needs one and the machine is not activated, the agent asks for the key
if grep -qE '"provider": *"[a-z]' "$root/defaults/license.json" 2>/dev/null && [ -z "${VS_LICENSE_KEY:-}" ] \
   && ! grep -q '"key"' "${VS_LICENSE_FILE:-$HOME/.config/video-studio/license.json}" 2>/dev/null; then
  echo "video-studio: not activated on this machine yet. Ask the person for the licence key from their purchase receipt, then run \`vs license activate <KEY>\`. Editing commands won't run until then."
fi

# A brand folder (vs brand): say which brand this session works for
d="${CLAUDE_PROJECT_DIR:-$PWD}"
while [ "$d" != "/" ] && [ -n "$d" ]; do
  if [ -f "$d/brand.json" ]; then
    name="$(sed -n 's/.*"name": *"\([^"]*\)".*/\1/p' "$d/brand.json" | head -1)"
    echo "video-studio: this is the ${name} brand folder. New ad: \`vs brand job . \"<brief>\"\` (opens its own session); board: \`vs brand jobs .\`"
    break
  fi
  d="$(dirname "$d")"
done

hist="${VS_WORKSPACE:-${CLAUDE_PROJECT_DIR:-$PWD}/video-studio}/history"
if [ -d "$hist" ] && command -v python3 >/dev/null 2>&1; then
  python3 - "$hist" <<'PY' 2>/dev/null || true
import json, sys
from pathlib import Path
rows = []
for p in sorted(Path(sys.argv[1]).glob("*.json")):
    try:
        t = json.loads(p.read_text())
    except Exception:
        continue
    if t.get("status") == "closed":
        continue
    fb = sum(f.get("status") == "open" for f in t.get("feedback", []))
    last = t["versions"][-1]["version"] if t.get("versions") else "no delivery"
    rows.append((t.get("updated", ""), f"{t['code']} ({t.get('client') or '-'}: {t.get('title') or ''}) "
                 f"{t.get('status')}, last {last}, {fb} open feedback"))
if rows:
    rows.sort(reverse=True)
    print("video-studio open client tasks (newest first). When the person names a code or says continue, run "
          "`vs task resume <CODE>` before anything else:")
    for _, r in rows[:8]:
        print(" -", r)
PY
fi
exit 0
