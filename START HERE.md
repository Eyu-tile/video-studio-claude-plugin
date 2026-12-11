# Video Studio: start here

Thanks for buying Video Studio. Installing takes one double-click and a few minutes.

## 1. Install

| Your computer | Double-click |
|---|---|
| Mac | **Install Video Studio.command** (if macOS says it can't check the developer: right-click it → Open → Open; on macOS 15 or later: System Settings → Privacy & Security → Open Anyway) |
| Windows | **Install Video Studio.bat** |
| Linux | **Install Video Studio (Linux).sh** (or run `bash "Install Video Studio (Linux).sh"`) |

The installer:
- finds the agents on your computer and adds Video Studio to each one:
  - Claude Code (CLI, desktop app, IDE extensions)
  - OpenAI Codex
  - Google Antigravity
- asks for your **licence key** (it's on your purchase receipt);
- installs the editing tools (ffmpeg, Whisper captions and the Python and Node pieces).

You can delete the download afterwards. Video Studio keeps its copy in `~/.video-studio`.

## 2. Use it

Open your agent (restart it if it was already open) and say:

> set up a brand called Acme Shoes

then

> new ad for Acme: spring sale UGC, 30 seconds, three hooks

Each new ad gets its own session, so you can work on several at once. "Show me the board" lists every ad.

## Using a cloud agent?

For Claude Code on the web or Codex cloud:
1. Install on any computer first.
2. In your project's repository, run `vs cloud init`.
3. Commit the files it adds.
4. Paste the setup script it prints into your cloud environment's settings.
5. Add your licence key there as the secret `VS_LICENSE_KEY` (and allow `api.lemonsqueezy.com` if the environment limits network access).

## Help

- Something didn't install? Open your agent and say "finish setting up Video Studio". It runs `vs doctor` and fixes what it can.
- Moving to a new computer? Run `vs license deactivate` on the old one first.
- More detail: `docs/INSTALL.md`, `docs/QUICKSTART.md`, `docs/TROUBLESHOOTING.md`. Support: see `SUPPORT.md`.
