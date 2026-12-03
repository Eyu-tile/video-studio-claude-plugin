# Changelog

All notable changes to Video Studio by Nexa. Versions follow [Semantic Versioning](https://semver.org):
MAJOR for breaking changes to commands, files or workflows; MINOR for new features; PATCH for fixes.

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
