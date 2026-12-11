# Install

Video Studio is a plugin for **Claude Code**, **OpenAI Codex** and **Google Antigravity**. One installer adds it to
every agent on your computer and sets up the editing tools.

## Requirements

| | Minimum | Notes |
|---|---|---|
| Claude Code, Codex or Antigravity | current release | Claude Code: CLI, desktop app or IDE extension. Codex: CLI 0.170+ or app |
| OS | macOS, Linux (Ubuntu 22.04+, Debian 12+) or Windows 10/11 | On Windows the tools run in Git Bash (WSL2 works too) |
| FFmpeg | a recent build (6.x recommended) with **libass** | Homebrew and apt builds include it. `vs doctor` checks |
| Python | 3.10+ | `vs setup` makes its own virtual environment |
| Node.js | 22+ | for motion graphics (HyperFrames) |
| Disk | about 3 GB free | a Whisper model plus caches; add-ons such as stem separation need more |

## 1. Install (one double-click)

Unzip the download you received after purchase and double-click:

| | |
|---|---|
| macOS | **Install Video Studio.command** (first time: right-click → Open → Open, because the file came from the internet; on macOS 15 or later: System Settings → Privacy & Security → Open Anyway. Or in Terminal: `bash ` and drag the file in) |
| Windows | **Install Video Studio.bat** (installs Git for Windows with winget if it is missing; the tools run in Git Bash, like Claude Code on Windows) |
| Linux | **Install Video Studio (Linux).sh** |

The installer:
1. copies Video Studio to `~/.video-studio/<version>` (the agents read it from there, so you can delete the download);
2. adds it to every agent it finds: **Claude Code** and **Codex** as a plugin, **Antigravity** as global skills in
   `~/.gemini/config/skills`;
3. puts `vs` on your PATH (`~/.local/bin/vs`);
4. asks for your **licence key** (on your purchase receipt) and activates this computer;
5. installs the editing tools (`vs setup`: ffmpeg, Whisper captions, Python and Node pieces).

Restart your agent afterwards. Codex asks once whether to trust Video Studio's start-up hook: trust it (it puts
`vs` on the PATH and finishes the tool setup). Skip the toolchain step with `--no-setup` and the first agent session installs it
in the background instead. Choose agents with `--agents claude,codex`. Run it again any time to repair or update.
Check the download first if you like: `sha256sum -c SHA256SUMS`.

### By hand

```bash
claude plugin marketplace add ~/.video-studio/<version>         # Claude Code (or /plugin marketplace add ...)
claude plugin install video-studio@video-studio-marketplace
codex plugin marketplace add ~/.video-studio/<version>          # Codex (or /plugins inside Codex)
codex plugin add video-studio@video-studio-marketplace
vs license activate <KEY>
```

Add the plugin from a folder that will stay put: the agents read a local marketplace in place, they don't copy it.

### Cloud agents (Claude Code on the web, Codex cloud)

Cloud sessions don't install plugins from a repository's settings, so put Video Studio into the repository instead:

```bash
cd your-project && vs cloud init      # copies the tools and skills, adds a note to CLAUDE.md / AGENTS.md
git add .video-studio .claude .agents CLAUDE.md AGENTS.md && git commit -m "Add Video Studio"
```

It prints a setup script (also saved as `.video-studio/cloud-setup.sh`). Paste it into your cloud environment's setup
script, add your licence key there as the secret `VS_LICENSE_KEY` (cloud containers check the key without taking a
seat), and start a new session. If the environment limits network access, also allow the licence server
(`api.lemonsqueezy.com`, or `api.gumroad.com` for Gumroad keys): without it every `vs` command stops with "could not
reach the store".

### Licence

`vs license status` shows what is active. To move to a new computer run `vs license deactivate` on the old one
first. The key is checked online every 14 days; without internet it keeps working for 30 days after the last check.

## 2. Set up the toolchain

The installer and the first agent session do this for you. To redo or check it, say **"set up video editing"**,
or run it yourself:

```bash
vs setup      # installs what is missing: Whisper venv, numpy, yt-dlp, gdown; checks ffmpeg and Node
vs doctor     # reports only, changes nothing
vs version    # video-studio 3.3.0
```

The installer puts `vs` in `~/.local/bin` and adds that folder to your shell's PATH (open a new terminal window after
installing). Inside Claude Code sessions the plugin also puts it on the PATH. `vs where` prints the plugin's folder.

## 3. Optional add-ons

Nothing else is required. To connect your own AI, voice, stock, Drive or social accounts, see
[ADDONS.md](ADDONS.md), or run `vs addons`.

## Team installs

Commit this to a project's `.claude/settings.json` so everyone who opens the project is offered the plugin
(each user still needs a licensed seat):

```json
{
  "extraKnownMarketplaces": {
    "video-studio-marketplace": { "source": { "source": "github", "repo": "<your-org>/<your-private-repo>" } }
  },
  "enabledPlugins": { "video-studio@video-studio-marketplace": true }
}
```

## Update and uninstall

To update, unzip the new version and double-click its installer: it replaces Video Studio in every agent, points
`vs` at the new version and keeps your licence, workspace and tools. Then restart your agents.

To uninstall:

```bash
vs license deactivate                                        # frees this computer's seat
claude plugin uninstall video-studio@video-studio-marketplace
codex plugin remove video-studio@video-studio-marketplace
rm -rf ~/.video-studio ~/.local/bin/vs
```

Uninstalling leaves your workspace (`video-studio/` in your projects), your keys
(`~/.config/video-studio/`) and the toolchain cache (`~/.cache/video-studio/`) in place. Delete those
folders to remove everything. Antigravity skills are in `~/.gemini/config/skills`.

## Brands and a session per ad

```bash
vs brand new "Acme Shoes" --prefix AC        # ~/VideoStudio/Acme Shoes/ (set VS_BRANDS to put brands elsewhere)
vs brand job "Acme Shoes" "UGC ad for the spring sale, 30 s, 3 hooks"
```

The second command creates task AC0001 with its project and brief and opens a new Claude Code or Codex session on
it in a new terminal window (macOS Terminal, Windows Terminal, a Linux terminal, or tmux; `--open print` just prints
the command). Or simply ask in any session: "new ad for Acme: ...". `vs brand jobs` lists every ad;
`vs brand open AC0001` reopens that ad's session. To use another terminal app: `VS_TERMINAL_CMD="<app> -e"`.
