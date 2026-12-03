# Changelog

All notable changes to Video Studio by Nexa. Versions follow [Semantic Versioning](https://semver.org):
MAJOR for breaking changes to commands, files or workflows; MINOR for new features; PATCH for fixes.

## 3.1.1 - 2026-12-03

HyperScale build: 3.1.0 merged with the Hyperscale bridge (`vs hyperscale`, clip map, `vs pin` Pinterest references,
phone-UGC generation and the box-colour text fix).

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
