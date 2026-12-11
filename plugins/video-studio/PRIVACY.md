# Privacy

Video Studio runs on your own computer, or in a cloud container you control. Your footage, edits, transcripts,
brand files and finished videos stay there unless you choose to send them somewhere.

## What Video Studio sends, and when

| When | Sent to | What is sent |
|---|---|---|
| Activating or re-checking your licence (about every 14 days) | The store you bought from (Lemon Squeezy or Gumroad) | Your licence key, the plugin version and an anonymous machine label (a hash, never your computer's name) |
| Installing the toolchain (`vs setup`) | Package registries (Python, Node, Homebrew/apt/winget) | Ordinary package downloads |
| When you ask for free stock footage, images, music or sound effects | Public libraries (Internet Archive, NASA, Openverse, Wikimedia Commons and others) | Your search words |
| Only if you connect them: add-ons such as Higgsfield, ElevenLabs, stock libraries, Google Drive, Frame.io, Composio for social posting | That service | What you ask for: prompts, files you upload or deliver, posts you approve |

Nexa does not run servers that receive your footage or usage, and Video Studio has no analytics or telemetry.

Keys and sign-ins you add stay on your machine in `~/.config/video-studio/`, readable only by your user. They are
sent only to the service they belong to. The AI agent you use (Claude Code, Codex or Antigravity) follows its own
provider's privacy terms.

## Contact

Questions or requests: see `SUPPORT.md`.
