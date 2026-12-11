# Changelog

All notable changes to Video Studio by Nexa. Versions follow [Semantic Versioning](https://semver.org):
MAJOR for breaking changes to commands, files or workflows; MINOR for new features; PATCH for fixes.

## 3.3.0 - 2026-12-10

Ready to sell: one double-click installs it for Claude Code, Codex and Antigravity, activates the licence and sets
up the tools. It also works in Codex as well as Claude Code, and runs per brand: every new ad gets its own session.

### Added
- **One-click installer** (`Install Video Studio.command` / `.bat` / `(Linux).sh`, `install/install.sh`,
  `install/install.ps1`): copies the plugin to `~/.video-studio/<version>`, registers it with every agent found
  (Claude Code and Codex plugins, Antigravity global skills), puts `vs` on the PATH, activates the licence and runs
  `vs setup`. `START HERE.md` for buyers.
- **Licence keys** (`vs license activate | status | deactivate`): Lemon Squeezy (one activation per machine) or
  Gumroad, set by the seller in `defaults/license.json` (`scripts/build_release.sh --license FILE` writes it into the
  release zip only). Checked before each command, online every 14 days, 30 days offline grace; a store outage never
  locks anyone out. Cloud containers use `VS_LICENSE_KEY` without taking a seat.
- **First-run setup**: the session hook installs the toolchain in the background the first time a new version runs
  (`VS_AUTO_SETUP=0` turns it off) and tells the agent when it needs a hand or a licence key.
- **Windows**: `vs setup` installs ffmpeg, Node and Python with winget under Git Bash and finds the venv's
  `Scripts/python.exe`.
- **Frame.io delivery** (`vs frameio upload ... --project P --folder-name CODE --share`): chunked upload through the
  Frame.io V4 API into a folder per task, then a review link (comments on, downloads off). Sign in with Adobe once
  (`vs frameio login`, the token renews itself) or use a legacy developer token (`vs keys set frameio`).
- **Privacy notice** (`PRIVACY.md`, linked from the README): what is sent where, and when.

### Changed
- The `vs` command moved from `bin/vs` to `cli/vs` inside the plugin, because claude.ai and the Claude app refuse plugins
  with a `bin/` folder. `vs` on your PATH works as before.

### Added (continued)
- **Cloud agents** (`vs cloud init`): copies the tools and skills into a repository (`.claude/skills`,
  `.agents/skills`) for Claude Code on the web, Codex cloud and Antigravity workspaces, and prints the environment
  setup script.
- **Codex**: the plugin installs in OpenAI Codex (`codex plugin marketplace add <repo>`, then
  `codex plugin add video-studio@video-studio-marketplace`) with every skill; `.codex-plugin/plugin.json`.
  The session-start hook links `vs` into `~/.local/bin` under Codex (Claude Code keeps putting it on PATH).
- **Brands** (`vs brand new | list | where`): one folder per brand with its workspace, brand guide, lessons,
  library, task history and an AGENTS.md / CLAUDE.md that every session opened there reads.
- **A session per ad** (`vs brand job <Brand> "<brief>"`): a task code, a project, the brief and a kickoff prompt,
  then a new Claude Code or Codex session opened on it (new terminal window or tab, tmux, or a printed command;
  `--open cloud` for remote sessions). `vs brand jobs` is the board; `vs brand open <CODE>` reopens an ad's own
  session (Claude Code resumes the exact conversation).
- Skill `brand-studio`: "new ad for Acme" in any chat starts the ad in its own session instead of mixing it in.

### Fixed (end-to-end reviews before release)
- Multicam: renders no longer fail when the cameras carry their own sound, and `vs multicam` never cuts to a camera before it started recording.
- `dissolve` is now a smooth cross-dissolve (it was ffmpeg's pixel dither). Cached render chunks re-render once (render version 2.5.1).
- `--preview` keeps pixel-sized overlays (logos, `vs follow --overlay` callouts) where the final render puts them.
- Keyframed pans with a zoom can reach the edges of a wider shot, so `vs follow --punch` keeps the subject in a 9:16 cut of 16:9 footage.
- Lower thirds sit above burned-in captions instead of on top of them.
- CJK captions no longer put a space between every word.
- `vs retakes`: a false start no longer blocks every retake from being cut.
- CMX3600 and FCPXML exports follow speed changes, ramps and transitions, and write 29.97 fps correctly.
- `vs thumbs -o <folder>` works as `vs help` shows; `vs convert` explains a silent source instead of "Invalid argument"; `vs new` keeps `&` in project names.
- Plus fixes from the install, ads, skills and client-delivery reviews: installers, licence prompts, brand kits, delivery, Frame.io, notes, timeline and review pages, translations and social exports.

## 3.2.0 - 2026-12-08

Faster renders, cleaner talking heads, vertical podcasts, safer ad numbers, more handoffs, and a QA that looks at
every frame.

### Added
- **Hardware encoding** (`vs encoders`, `vs render --hw auto|on|off`): VideoToolbox, NVENC and QSV are probed once
  per ffmpeg build and used when they really work (default for `--preview` drafts), quality mapped from the CRF; an
  encoder that fails mid-render is marked broken and the render finishes on x264/x265.
- **Retakes** (`vs retakes`): repeated lines and false starts grouped, the last complete take kept; groups whose
  takes differ in numbers, negations or names are held back for the person. `--apply` cuts them from an EDL.
- **Frame-fault watch** (`vs qa watch`, and inside `vs qa`): stray frames and single black frames FAIL, white
  flashes and flicker WARN. `vs qa --strict` decodes every frame with errors fatal and checks seeking.
  `vs qa --fix-loudness <edl>` writes the one master gain that reaches the target (new EDL `audio.master_db`).
- **HyperFrames renders** (`vs hf render`): Chrome workers sized to the machine's real CPUs and memory (cgroups
  included), `--gpu` when hardware encoding works, retries with fewer workers.
- **Speaker-following reframe** (`vs reframe`): frames whoever is speaking in a wide shot and splits the screen while
  two or more talk. New EDL segment key `"split"` (2-4 stacked panels).
- **Offer cards** (`vs offer check | apply`): prices, discounts, savings, codes and countdowns computed from
  `offer.json` and checked against each other; written as EDL texts that replace themselves on re-run.
- **Object tracking** (`vs follow`): track a box both ways with a forward-backward check; the crop follows it
  (`--punch`) or an overlay is pinned to it (`--overlay`).
- **Exports**: `vs export --formats xml,otio,capcut`: Premiere/Resolve XML, OpenTimelineIO and CapCut drafts, every
  cut on a whole frame.
- **Edit merge** (`vs edl ids`, `vs edl merge`): three-way merge of the person's and the agent's changes, field by
  field; the person wins conflicts, all listed; undo-able.
- **Colour match to a reference over many frames**: `vs match ... --lut look.cube`, `vs ai match --frames 8`.
- **Animated word captions**: `vs captions --style highlight | rise | glow`, and `vs wordcaps` (libass, or the
  optional fframes sidecar `sidecar/vs-fx` for a transparent caption overlay).
- **Ducking on the words**: `"duck": {"mode": "words", "transcript": ...}` dips the music exactly while words are
  spoken (no pumping on breaths or effects).

### Changed
- Captions: a number is never split from its unit, quotes stay together, cards hold at least 0.7 s and at most 7 s,
  CJK text is measured wider.
- The limiter runs at 4x the sample rate so true peaks are caught.
- `vs qa visual` review.md lists every sheet's frame times as text.
- The timeline page's bin includes `assets/broll` and `assets/music`; music on the timeline starts at 0 (`start` is
  the offset into the song); a timeline page with a still (an end card) no longer fails; dropping the music that is
  already there is not a change.
- `vs qa visual` flags repeated b-roll only when the same stretch of a source comes back.

### Fixed
- Text boxes take their `box` colour (they were always black).

## 3.1.0 - 2026-12-03

A more capable editing agent: it picks b-roll by what is said, checks its own picture, keeps hooks as one ad,
measures itself against references, spends within budget, runs batches, and is measured release to release.

### Added
- **B-roll that matches the words** (`vs library`, `vs broll suggest`): a searchable index of every clip (frame
  sheet, the agent's description and tags, download titles and generation prompts), and per-shot rankings of the
  clips that best show what is spoken over each b-roll shot, with swaps written for `vs timeline apply`.
- **Visual QA** (`vs qa visual`): a frame sheet per shot taken from the render and a board of all shots, with
  machine checks for black or frozen picture, repeated footage, short b-roll and b-roll that does not match its
  words. New lesson check `broll_min` (b-roll minimum length) for `vs lessons` and `vs qa --brand`.
- **One ad, many hooks** (`vs ad from | split | info | render`): a shared body plus one opening per hook in one
  ad file; body fixes reach every hook; rendering reuses the body and encodes only each opening.
- **Reference matching** (`vs match`): pace, hook, motion, look and sound of a draft against a reference, a
  0-100 closeness score overall and per area, and the gaps with their times and fixes.
- **Generation budget and memory** (`vs spend`): per-project budgets with a check before paying, a per-brand
  ledger of every generation (cost, prompt, kept or rejected and why), recall of what worked, a search of clips
  you already own before generating, reports, and import of existing catalogues. `vs gen done/fail` log to it.
- **Batch production** (`vs batch plan | setup | run | status | continue`): a brief document becomes one task per
  ad, worked on by parallel headless Claude Code sessions up to the approval gate, with one status board.
- **Timeline page**: drag a shot onto a shot to swap them (lengths kept), edit on-screen text inline (one hook or
  all), drop a sound from the bin on the music track, sound files in the bin; `vs timeline preview` renders a
  quick low-res look at the page's changes.
- **Evaluation suite** (`vs eval list | prepare | score | compare`) with a starter suite of three cases; regressions
  between runs exit non-zero.

### Fixed
- `vs render --since auto`: a revision that only removes shots no longer crashes; it joins the earlier render's
  picture around the removed shots.

## 3.0.0 - 2026-12-03

First commercial release, packaged as a standalone product.

### Added
- **Timeline page** (`vs timeline make | apply | link`): a Premiere-style editing window after every
  finished ad, beside the review page. Every shot with thumbnails on its track, overlays, text, voice,
  sound and music tracks, and the project bin. Drag a clip onto a shot to swap it, remove or retime
  shots, leave notes. One page per ad with a tab per hook: the body the hooks share is shown once, a body
  change goes into every hook and a hook change into one. 9:16 monitor by default (`--aspect`).
- **Add-ons** (`vs addons`, `addons.json`): the core toolkit needs no outside account; optional add-ons
  (AI generation, AI voice and music, stock libraries, cloud libraries, Drive delivery, social posting,
  HyperFrames, local extras) are declared with what they need, and their status is checked on your machine.
- `vs version` / `vs --version`.
- Product documentation in `docs/`: install, quickstart, command reference, add-ons, configuration,
  troubleshooting. The command and add-on references are generated from the code.
- Release tooling: `scripts/check_release.py` (versions, required files, front matter, secrets, caches,
  file sizes, optional denylist) and `scripts/build_release.sh` (zip + SHA256SUMS from git).
- Tests for the timeline, add-ons and release gate; CI runs them with the existing suite.

### Changed
- Licence: commercial licence (`LICENSE`) replaces MIT. Third-party components keep their own licences
  (`plugins/video-studio/THIRD_PARTY_NOTICES.md`).
- `vs help`: review, revision and delivery commands have their own section.
- Examples and test fixtures use neutral sample names.

### Removed
- Customer workspaces, the legacy in-repo toolkit and customer example files from the distribution.

## 2.17.1 and earlier

Internal releases before the commercial package: review page, fast revisions with render reuse,
lessons, task history, Drive delivery, social posting, Higgsfield accounts, sound design and more.
