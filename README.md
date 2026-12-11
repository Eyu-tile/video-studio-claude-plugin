# Video Studio by Nexa

**Agentic video editing for Claude Code, Codex and Antigravity.** Your agent becomes your editor: it understands your footage
from transcripts, shots and beats, plans the edit and waits for your approval, renders it
deterministically with FFmpeg, checks its own work, and turns client feedback into the next version.

| You bring | You get |
|---|---|
| a talking-head recording | a tight Reel, Short or YouTube cut: pauses and retakes gone, captions, punch-ins, music |
| a podcast or webinar | 5 to 10 vertical clips with hooks, captions and covers |
| 2 to 4 cameras and a mixer recording | a multicam edit that follows whoever is talking |
| b-roll, photos and a song | a beat-synced montage, highlight reel or slideshow |
| a screen recording | a tutorial with dead time cut, zooms on the action and step titles |
| an ad brief | UGC and VSL ad variants with hooks, compliance checks and an ad QA sheet |
| a reference video | its pacing, captions, moves, look and sound as rules applied to your footage |
| a finished cut | every platform version, thumbnails, subtitles, chapters, or a timeline for Premiere, Resolve or Final Cut |

## Built for fast, reliable revisions

- **Two approval gates.** Claude shows the cut list before rendering and the draft before finishing.
- **B-roll that shows what is said.** Every clip is indexed by what is on screen; each b-roll shot is checked
  against the words spoken over it.
- **Self-checking.** `vs qa` catches cuts inside words, sync drift, loudness, safe-zone and caption problems,
  and `vs qa visual` checks the picture shot by shot, before anyone sees the video. `vs match` measures the draft
  against a reference.
- **Review page.** A frame-accurate player where clients pin comments to a frame or a range.
- **Timeline page.** The finished edit laid out like an editing suite: every shot on its track, the whole
  project bin, and drag-and-drop to swap a weak shot. One page per ad, with a tab per hook.
- **Revisions that only redo what changed.** Notes map to the exact shots and words; re-renders reuse
  everything else.
- **Fast where it counts.** Drafts use your GPU's hardware encoder when it works; motion graphics render with as
  many browser workers as the machine can hold; revisions re-encode only what changed.
- **Cleaner talking heads and vertical podcasts.** Retakes and false starts found and cut (never when the takes say
  different numbers or names); wide interviews reframed to whoever is speaking, split-screen when two talk.
- **Hand off anywhere.** Premiere, Resolve and Final Cut timelines, OpenTimelineIO, and CapCut drafts.
- **A folder per brand, a session per ad.** Ask for a new ad and it gets its own task code, project and session
  (Claude Code or Codex) that starts on the brief; one board shows every ad.
- **Memory per client.** Feedback becomes lessons checked on every future edit; each job keeps its full
  history so any session can resume it.

## What's in the box

| | |
|---|---|
| **34 skills** | editing, captions, audio, colour, music, sound design, multicam, montage, screencast, repurposing, ads, translation, review, delivery and more |
| **5 agents** | edit planner, footage logger, b-roll researcher, motion designer, QA reviewer |
| **`vs` toolkit** | 70+ commands for transcription, planning, b-roll matching, rendering, visual QA, reference matching and export (see [docs/COMMANDS.md](docs/COMMANDS.md)) |
| **Production at scale** | one ad file for all hooks, batch runs from one brief document, generation budgets and memory |
| **Evaluation suite** | `vs eval`: score every release on the same cases and catch regressions (see [docs/EVALUATION.md](docs/EVALUATION.md)) |
| **Add-ons** | optional connections to your own AI generation, voice, stock, Drive and social accounts (see [docs/ADDONS.md](docs/ADDONS.md)) |

The core toolkit runs on your machine and needs **no outside account**.

## Get started

Unzip the release and double-click **Install Video Studio** (`.command` on macOS, `.bat` on Windows,
`(Linux).sh` on Linux). It adds Video Studio to Claude Code, Codex and Antigravity, asks for your licence key and
installs the editing tools. Then open your agent and say **"set up a brand called Acme"**.

Details, manual install and cloud agents (`vs cloud init`): [docs/INSTALL.md](docs/INSTALL.md).
Your first edit: [docs/QUICKSTART.md](docs/QUICKSTART.md).

## Privacy

Your footage stays on your machine. What is sent where, and when: [Privacy](PRIVACY.md).

## Documentation

| | |
|---|---|
| [Install](docs/INSTALL.md) | requirements, install, team setup, updates |
| [Quickstart](docs/QUICKSTART.md) | from raw footage to a reviewed video |
| [Commands](docs/COMMANDS.md) | every `vs` command |
| [Add-ons](docs/ADDONS.md) | what each add-on needs and how to connect it |
| [Configuration](docs/CONFIGURATION.md) | folders, keys, environment variables, privacy |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | common problems and fixes |
| [Evaluation](docs/EVALUATION.md) | score the agent's edits on a fixed suite, release to release |
| [Changelog](CHANGELOG.md) | what changed in each version |

## Licence

Commercial software: see [LICENSE](LICENSE). One licence per seat. You own the videos you make with it.
Third-party components keep their own licences: [THIRD_PARTY_NOTICES.md](plugins/video-studio/THIRD_PARTY_NOTICES.md).
Support: [SUPPORT.md](SUPPORT.md). Security: [SECURITY.md](SECURITY.md).

---

## For maintainers

```bash
python3 -m unittest discover -s tests -v       # end-to-end tests on synthetic media (ffmpeg + numpy, ~3 min)
python3 scripts/gen_docs.py                    # regenerate docs/COMMANDS.md and docs/ADDONS.md
python3 scripts/check_release.py               # release gate (add --denylist <file outside the repo>)
scripts/build_release.sh                       # dist/video-studio-<version>.zip + SHA256SUMS
claude plugin validate plugins/video-studio && claude plugin validate .
```

Bump `version` in `plugins/video-studio/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and
the top of `CHANGELOG.md` together; the release gate fails if they disagree.

Layout: `plugins/video-studio/` (the plugin), `docs/` (product docs), `examples/starter-workspace/`,
`tests/`, `scripts/` (release tooling), `.github/workflows/ci.yml`.
