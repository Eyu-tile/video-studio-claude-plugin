# Install

Video Studio is a Claude Code plugin. You install it once per machine (or once per team), then run
the one-time toolchain setup.

## Requirements

| | Minimum | Notes |
|---|---|---|
| Claude Code | current release | CLI, desktop app or IDE extension |
| OS | macOS or Linux (Ubuntu 22.04+, Debian 12+) | On Windows, run Claude Code inside WSL2 |
| FFmpeg | a recent build (6.x recommended) with **libass** | Homebrew and apt builds include it. `vs doctor` checks |
| Python | 3.10+ | `vs setup` makes its own virtual environment |
| Node.js | 22+ | for motion graphics (HyperFrames) |
| Disk | about 3 GB free | a Whisper model plus caches; add-ons such as stem separation need more |

## 1. Add the plugin

**From the release zip** (what you received after purchase):

```bash
unzip video-studio-3.0.0.zip
claude plugin marketplace add ./video-studio-3.0.0
claude plugin install video-studio@video-studio-marketplace
```

**From your private repository** (if your licence includes repository access):

```bash
claude plugin marketplace add <your-org>/<your-private-repo>
claude plugin install video-studio@video-studio-marketplace
```

Inside Claude Code the same commands work as `/plugin marketplace add ...` and `/plugin install ...`.
Check the download first if you like: `sha256sum -c SHA256SUMS`.

## 2. Set up the toolchain

Start Claude Code in any folder and say **"set up video editing"**, or run it yourself:

```bash
vs setup      # installs what is missing: Whisper venv, numpy, yt-dlp, gdown; checks ffmpeg and Node
vs doctor     # reports only, changes nothing
vs version    # video-studio 3.0.0
```

The `vs` command is on the PATH in every Claude Code session once the plugin is enabled.
Outside Claude Code, call it by its full path: `vs where` prints it.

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

```bash
claude plugin marketplace update video-studio-marketplace
claude plugin update video-studio          # or: /plugin update video-studio
claude plugin uninstall video-studio
```

Uninstalling leaves your workspace (`video-studio/` in your projects), your keys
(`~/.config/video-studio/`) and the toolchain cache (`~/.cache/video-studio/`) in place. Delete those
folders to remove everything.
