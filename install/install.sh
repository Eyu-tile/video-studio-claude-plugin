#!/usr/bin/env bash
# Video Studio installer (macOS, Linux, Windows Git Bash). Double-click "Install Video Studio" instead of
# running this by hand; it does the same.
#
#   install/install.sh                      install for every agent found (Claude Code, Codex, Antigravity)
#   install/install.sh --agents claude      only some: claude,codex,antigravity
#   install/install.sh --key KEY            licence key (otherwise asked for)
#   install/install.sh --no-setup           skip the toolchain setup (the first agent session runs it)
#   install/install.sh --yes                no questions (needs --key when the build is licensed)
#
# What it does:
#   1. copies the plugin to ~/.video-studio/<version> (agents read it from there, so the download can go)
#   2. registers it with each agent: Claude Code and Codex as a plugin, Antigravity as global skills
#   3. puts `vs` on your PATH (~/.local/bin/vs)
#   4. activates your licence on this machine
#   5. installs the editing tools (ffmpeg, Whisper captions, Python and Node pieces) with `vs setup`
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
agents="" key="${VS_LICENSE_KEY:-}" setup=1 yes=0
while [ $# -gt 0 ]; do
  case "$1" in
    --agents) agents="$2"; shift 2 ;;
    --key) key="$2"; shift 2 ;;
    --no-setup) setup=0; shift ;;
    --yes|-y) yes=1; shift ;;
    -h|--help) sed -n 2,16p "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

b() { printf '\033[1m%s\033[0m\n' "$*"; }
ok() { printf '  \033[32m✓\033[0m %s\n' "$*"; }
no() { printf '  \033[31m✗\033[0m %s\n' "$*"; fail=1; }
nb() { printf '  · %s\n' "$*"; }
fail=0
mp="video-studio-marketplace"
plug="video-studio@$mp"

[ -f "$here/.claude-plugin/marketplace.json" ] && [ -f "$here/plugins/video-studio/cli/vs" ] \
  || { echo "This doesn't look like the Video Studio folder (run the installer from the unzipped download)." >&2; exit 1; }
ver="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$here/plugins/video-studio/.claude-plugin/plugin.json" | head -1)"
home="${VS_HOME:-$HOME/.video-studio}"
dest="$home/$ver"

b "Video Studio $ver"
echo

# ---- 1. a permanent copy -------------------------------------------------------------------------------------
b "1/5  Copying to $dest"
if [ "$here" != "$dest" ]; then
  mkdir -p "$home"
  rm -rf "$dest.tmp" && mkdir -p "$dest.tmp"
  ( cd "$here" && tar cf - --exclude='./dist' --exclude='*/target' --exclude='__pycache__' . ) | ( cd "$dest.tmp" && tar xf - ) \
    || { echo "copy failed" >&2; exit 1; }
  rm -rf "$dest" && mv "$dest.tmp" "$dest"
fi
# unzip tools that drop file modes (Windows Explorer, some web downloads) leave the scripts not executable
chmod +x "$dest/plugins/video-studio/cli/vs" "$dest"/plugins/video-studio/hooks/*.sh "$dest"/plugins/video-studio/tools/*.sh \
  "$dest/install/install.sh" 2>/dev/null
printf '%s\n' "$dest" > "$home/current"
ok "plugin files in place"

# ---- 2. agents -----------------------------------------------------------------------------------------------
has() { command -v "$1" >/dev/null 2>&1; }
want() { [ -z "$agents" ] || [[ ",$agents," == *",$1,"* ]]; }
ag_home="${GEMINI_HOME:-$HOME/.gemini}"
found=""
echo
b "2/5  Adding it to your agents"
if want claude; then
  if has claude; then
    claude plugin marketplace remove "$mp" >/dev/null 2>&1
    if claude plugin marketplace add "$dest" >/dev/null 2>&1 && claude plugin install "$plug" --scope user >/dev/null 2>&1; then
      ok "Claude Code: plugin installed (restart Claude Code, or run /reload-plugins in an open session)"; found="$found claude"
    else no "Claude Code: could not add the plugin. Try in a terminal: claude plugin marketplace add \"$dest\" && claude plugin install $plug"; fi
  else nb "Claude Code not found (skipped)"; fi
fi
if want codex; then
  if has codex; then
    codex plugin marketplace remove "$mp" >/dev/null 2>&1
    if codex plugin marketplace add "$dest" >/dev/null 2>&1 && codex plugin add "$plug" >/dev/null 2>&1; then
      ok "Codex: plugin installed (start a new Codex session)"; found="$found codex"
    else no "Codex: could not add the plugin. Try: codex plugin marketplace add \"$dest\" && codex plugin add $plug"; fi
  else nb "Codex not found (skipped)"; fi
fi
if want antigravity; then
  if [ -d "$ag_home" ] || has agy || has antigravity; then
    sk="$ag_home/config/skills"
    [ -d "$ag_home/config/skills" ] || { [ -d "$ag_home/antigravity/skills" ] && sk="$ag_home/antigravity/skills"; }
    mkdir -p "$sk"
    n=0
    for s in "$dest"/plugins/video-studio/skills/*/; do
      [ -f "$s/SKILL.md" ] || continue
      d="$sk/$(basename "$s")"
      rm -rf "$d" && cp -R "$s" "$d" && n=$((n + 1))
    done
    printf '%s\n' "$dest" > "$sk/.video-studio-source"
    ok "Antigravity: $n skills added to $sk (restart Antigravity)"; found="$found antigravity"
  else nb "Antigravity not found (skipped)"; fi
fi
[ -n "$found" ] || nb "no agent found yet. Install Claude Code, Codex or Antigravity, then run this installer again."

# ---- 3. vs on PATH ---------------------------------------------------------------------------------------------
echo
b "3/5  Putting the vs command on your PATH"
bin="$HOME/.local/bin"
mkdir -p "$bin"
# a small wrapper rather than a symlink (works on Windows Git Bash too); it always points at this version
rm -f "$bin/vs"
printf '#!/usr/bin/env bash\nexec bash "%s/plugins/video-studio/cli/vs" "$@"\n' "$dest" > "$bin/vs"
chmod +x "$bin/vs"
export PATH="$bin:$PATH"
prof=""
case "${SHELL:-}" in */zsh) prof="$HOME/.zshrc" ;; */bash) prof="$HOME/.bashrc"; [ "$(uname -s)" = Darwin ] && prof="$HOME/.bash_profile" ;; esac
if [ -n "$prof" ] && ! grep -qs 'video-studio: PATH' "$prof"; then
  printf '\nexport PATH="$HOME/.local/bin:$PATH"  # video-studio: PATH\n' >> "$prof"
  ok "vs linked in $bin (added to $prof)"
else ok "vs linked in $bin"; fi

# ---- 4. licence ------------------------------------------------------------------------------------------------
echo
b "4/5  Licence"
vs() { bash "$dest/plugins/video-studio/cli/vs" "$@"; }
if grep -qE '"provider": *"[a-z]' "$dest/plugins/video-studio/defaults/license.json" 2>/dev/null; then
  if vs license status 2>/dev/null | grep -q 'license: active'; then ok "already active on this machine"
  else
    if [ -z "$key" ] && [ $yes = 0 ] && [ -t 0 ]; then
      printf '  Paste your licence key (from your purchase receipt): '
      read -r key
    fi
    if [ -n "$key" ]; then
      if vs license activate "$key"; then ok "activated"; else no "licence not activated (check the key; you can retry later with: vs license activate <KEY>)"; fi
    else nb "no key given. Activate later with: vs license activate <KEY> (or just give the key to your agent)"; fi
  fi
else ok "no licence needed for this build"; fi

# ---- 5. tools --------------------------------------------------------------------------------------------------
echo
b "5/5  Editing tools"
if [ $setup = 1 ]; then
  nb "installing ffmpeg, captions (Whisper) and helpers; this takes a few minutes the first time"
  if vs setup; then ok "tools ready"; else no "some tools need attention (see the ✗ lines above). Your agent can finish this: ask it to \"set up video editing\"."; fi
else nb "skipped; the first agent session installs them in the background"; fi

echo
if [ $fail = 0 ]; then b "Done. Open your agent and say: \"set up a brand called <your brand>\"."
else b "Installed with warnings (see ✗ above). Your agent can help: open it and say \"finish setting up Video Studio\"."; fi
exit 0
