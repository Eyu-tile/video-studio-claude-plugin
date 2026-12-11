# Troubleshooting

Start with `vs doctor`: it checks every tool and says what is missing. `vs where` shows which plugin,
workspace and Python environment are in use. `vs addons` shows which add-ons are set up.

| Symptom | Cause | Fix |
|---|---|---|
| `vs: command not found` in a terminal | the terminal was open before the install, or your shell does not read `~/.bashrc` / `~/.zshrc` | open a new terminal, or run `~/.local/bin/vs`; running the installer again re-adds it |
| Every command says "not activated" or "could not reach the store" | no licence key on this machine, or the licence server is blocked | `vs license activate <KEY>`; in a cloud environment allow `api.lemonsqueezy.com` |
| `vs: command not found` inside Claude Code | plugin disabled, or the session started before install | `claude plugin list`, enable it, start a new session |
| Captions do not render / `No such filter: 'subtitles'` | FFmpeg built without libass | install FFmpeg from Homebrew or apt (both include libass), then `vs doctor` |
| Transcription is slow | CPU Whisper, or a large model passed with `--model` | keep the default (`small`) or use `--model base`; Apple Silicon uses the faster mlx-whisper |
| `vs setup` fails installing Python packages | no venv module or no network to PyPI | install `python3-venv`, check your proxy, run `vs setup` again |
| Motion graphics fail with `npx not found` | Node is missing or older than 22 | install Node 22+, then `vs doctor` |
| A review or timeline page will not publish | a file is over the 15 MB per-file limit | rebuild with `--max-mb 12` (timeline) or present a section (`vs present --section 0-300`) |
| Changes on a timeline page show "NOT sent" | the viewer opened it without edit access | share the page with them as **Editor**, or send the changes with **Export JSON** |
| An add-on says "not set up" | its key, file or account is missing | `vs addons show <id>` prints exactly what to add |
| AI generations bill the wrong account | several Higgsfield accounts connected | `vs higgsfield current` before generating; `vs higgsfield use <account> --project P` |
| A render looks unchanged after a fix | render reuse kept an old segment | `vs render ... --since none` forces a full render |
| QA fails on a lesson | a client rule (`vs lessons`) is broken in this edit | read the QA line; it names the lesson and the moment |

## Reporting a problem

Send the output of `vs version`, `vs doctor` and the failing command (with `--help` if it is a usage
problem) to the support address in [SUPPORT.md](../SUPPORT.md). Remove anything confidential first. `vs`
never prints API keys, so its output is safe to share.
