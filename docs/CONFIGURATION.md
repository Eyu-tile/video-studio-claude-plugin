# Configuration

## Where things live

| What | Where | Commit it? |
|---|---|---|
| The plugin (tools, skills, agents) | installed by Claude Code; `vs where` prints the path | no, it is managed by Claude Code |
| Your workspace | `video-studio/` at the root of the current git repository (or the current folder) | yes: style files, lessons, task history |
| Style files | `video-studio/style/brand.md`, `moves.md`, `notes.md` | yes |
| Per-client libraries and lessons | `video-studio/library/<Client>/` | yes |
| Task history | `video-studio/history/<CODE>.json` and `.md` | yes |
| Generation ledger | `video-studio/library/<Client>/generations.jsonl` (or `video-studio/generations.jsonl`) | yes: what every generation cost and whether it was kept |
| Project budget | `video-studio/projects/<name>/work/budget.json` | with the project |
| Clip index | `video-studio/projects/<name>/work/library/index.json` (+ frame sheets) | with the project |
| Batches | `video-studio/batch/<name>/batch.json`, `briefs/`, `logs/` | yes (logs optional) |
| Projects | `video-studio/projects/<name>/` (`raw`, `refs`, `work`, `out`, `assets`) | no: footage and renders are git-ignored by the generated `.gitignore` |
| API keys | `~/.config/video-studio/keys.env` (machine-wide) and `projects/<name>.env` (per project), mode 0600 | never |
| Toolchain | `~/.cache/video-studio/` (Python venv, models, sound packs, optional tools) | no |

`vs init` creates the workspace; `vs new <name>` creates a project inside it. A ready-made starter
workspace is in `examples/starter-workspace/`.

## Keys

Keys are entered with `vs keys ask <provider>` (a hidden pop-up) or `vs keys set <provider>` (hidden
prompt), never pasted into chat. A project key overrides the environment variable, which overrides the
machine-wide key. `vs keys list` shows only the last four characters. Providers: `elevenlabs`, `heygen`,
`openai`, `gemini`, `gdrive`, `dropbox`, `pexels`, `pixabay`, `unsplash`, `freesound`, `jamendo`.

## Environment variables

All optional.

| Variable | Default | Effect |
|---|---|---|
| `VS_WORKSPACE` | `<git root or cwd>/video-studio` | use a different workspace folder |
| `VS_VENV` | `~/.cache/video-studio/venv` | Python environment the tools run in |
| `VS_KEYS_DIR` | `~/.config/video-studio` | where keys are stored |
| `VS_BRAND` | (none) | default client for `vs lessons` and `vs qa --brand` |
| `VS_CACHE` | `<output folder>/.vs-cache` | render work cache |
| `VS_HASH_CACHE` | `~/.cache/video-studio/hashes.json` | file fingerprints used by render reuse (`vs render --since auto`) |
| `VS_PACKS_CACHE` | `~/.cache/video-studio/packs` | downloaded sound packs |
| `VS_LEARN_CACHE` | `~/.cache/video-studio/learn` | library-learning cache |
| `VS_EARSHOT_HOME`, `VS_REA_HOME` | `~/.cache/video-studio/earshot`, `.../rea-video` | optional local extras |
| `VS_NO_AI` | unset | set to `1` to use the built-in methods instead of optional libraries (librosa, PySceneDetect) |
| `VS_ENCODER_CACHE` | `~/.cache/video-studio/encoders.json` | which hardware encoders passed their probe (`vs encoders --refresh` re-probes) |
| `VS_HW_CANDIDATES` | per OS (VideoToolbox; NVENC, QSV; AMF) | comma list of encoders `vs render --hw` may try |
| `VS_HF_CMD` | `npx --yes hyperframes` | the HyperFrames command `vs hf render` runs |
| `VS_FX_BIN` | `vs-fx` on PATH, or the plugin's sidecar build | the fframes caption sidecar for `vs wordcaps --engine fframes` |
| `VS_YTDLP_CMD` | the venv's `yt-dlp` | use a different downloader |

## Review and delivery preferences

- `vs present pref ask|always|never`: offer a review page after each finished task.
- `vs social pref ask|never`: offer social posting (social-posting add-on).
- Timeline pages are built after every finished ad, beside the review page.

## Telemetry and network

Video Studio itself sends no telemetry. It only contacts the services you use: free media sources when
you search them, the add-on services you connect, and package registries during `vs setup`. The
third-party HyperFrames CLI sends usage telemetry unless you run `npx hyperframes telemetry disable`
(see `plugins/video-studio/THIRD_PARTY_NOTICES.md`).

### Install, licence and first run

| Variable | Default | What it does |
|---|---|---|
| `VS_LICENSE_KEY` | - | licence key for cloud/CI containers: checked without taking a seat |
| `VS_LICENSE_FILE` | `~/.config/video-studio/license.json` | where this machine's activation is kept (0600) |
| `VS_AUTO_SETUP` | `1` | `0` stops the session hook from installing the toolchain on first run |
| `VS_STATE_DIR` | `~/.cache/video-studio` | first-run setup markers and log (`setup-<version>.log`) |
| `VS_HOME` | `~/.video-studio` | where the installer keeps the plugin (`<version>/`) |
