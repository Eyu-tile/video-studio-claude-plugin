# Command reference

Every `vs` command in Video Studio 3.3.0, generated from `vs help` by `scripts/gen_docs.py`.
Run `vs <command> --help` for the full options of a command. Commands marked *add-on* need the
add-on named after them (see [ADDONS.md](ADDONS.md)); everything else is core and needs no account.


## Setup / workspace

| Command | What it does |
|---|---|
| `vs setup [--packs] [--earshot] [--remotion] [--rea]` | install whisper venv, numpy, yt-dlp, gdown; free SFX packs / earshot / Remotion / rea-video |
| `vs doctor` | check tools |
| `vs license activate [KEY] \| status \| deactivate` | unlock this machine with the key from your receipt (once) |
| `vs cloud init [--dir repo]` | put Video Studio into a repo for cloud agents (Claude Code on the web, Codex cloud); prints the setup script |
| `vs init` | create ./video-studio/{style,projects} here |
| `vs new <name>` | video-studio/projects/<name>/{raw,work,out} + project.md |
| `vs brand new <Name> [--prefix AC] \| list \| where` | one folder per brand: workspace, brand guide, AGENTS.md/CLAUDE.md, task history |
| `vs brand job <Name\|.> "<brief>" [--brief f --host claude\|codex --open auto\|tmux\|print\|cloud]` | new ad: task code + project + its OWN session |
| `vs brand jobs [<Name>] \| brand open <CODE>` | the board of every ad; reopen an ad's session |
| `vs where` | plugin, workspace and venv paths |
| `vs version` | installed plugin version |
| `vs addons [show\|check <id>]` | optional add-ons (your own Higgsfield, voice, stock, Drive, social accounts) and their status |

## Understand footage

| Command | What it does |
|---|---|
| `vs probe <file>` | stream info |
| `vs ingest <dir> -o work/media` | catalogue clips + contact sheets |
| `vs transcribe <in> -o work/transcript` | word timestamps [--model large-v3 --lang en --prompt "names"] |
| `vs pack <transcript.json> -o x.md` | LLM-readable transcript |
| `vs scenes <in> -o work/scenes` | shot detection + sheet (b-roll, measuring references) |
| `vs library index\|todo\|describe\|search\|show --project P` | searchable index of every clip: what is on screen, tags, download/prompt text |
| `vs watch <link\|file> -o work/watch/x` | download + watch any video link (yt-dlp sites, Instagram fallback, Drive, direct): watch.md, frames, transcript |
| `vs breakdown <ref.mp4> -o work/ref` | how a reference was made: cuts, camera moves, look, beat sync, hits + remake_edl.json |
| `vs rea decompose <ref.mp4> -o out/ref` | deep forensics (optional, vs setup --rea): live/AI/3D/screen per shot, OCR text *(add-on: local-extras)* |
| `vs silences <in> -o work/sil.json [--edl work/edl.json]` |  |
| `vs retakes <transcript.json> [--apply work/edl.json -o work/edl.retakes.json]` | repeated lines + false starts: keep the last complete take; numbers/negations/names that differ are held back |
| `vs filmstrip <video> -o x.png --every 5 \| --at 1,2 \| --cuts edl.json` |  |
| `vs beats detect <music> -o work/beats.json` |  |
| `vs sync <ref> <other>... -o work/sync.json` | align cameras/recorders by audio |

## Get media

| Command | What it does |
|---|---|
| `vs fetch search "<query>" --type video\|photo\|music\|sfx --project P [--provider archive,youtube,wikipedia,...]` |  *(add-on: stock-media)* |
| `vs fetch get <results.json> 2 5 7 [--quality hd --section 95-110]` | download picks / only a section (logged with licences) *(add-on: stock-media)* |
| `vs fetch inspect <results.json> N \| archive:<id> [--window 4:00-9:00 --file f --page 2]` | archive film: scenes + keyframe sheet *(add-on: stock-media)* |
| `vs add <files\|folders\|zips\|URLs>... --project P [--as broll\|music\|sfx\|logo\|font\|lut\|ref\|raw] \| --library` |  |
| `vs keys ask <provider> [--project P]` | pop-up to enter an API key (hidden; per project or machine-wide) |
| `vs keys set\|unset\|check\|list\|exec` | elevenlabs heygen openai gemini (audio), pexels pixabay unsplash freesound jamendo (stock) |
| `vs credits --project P` | regenerate assets/CREDITS.md |
| `vs broll suggest <edl> --project P --transcript tx.json [--changes c.json]` | b-roll that shows what is said: best clips per shot, swaps for vs timeline apply |
| `vs spend budget\|check\|log\|outcome\|recall\|reuse\|report\|import --project P` | generation budget + memory: cost, kept/rejected and why, what worked *(add-on: ai-generation)* |

## Review, revise & deliver

| Command | What it does |
|---|---|
| `vs fix <project> "<time> <note>" ...` | revision step 1: the exact words, pauses, shots and cut commands at each note |
| `vs fix <project> --render [--how "..."]` | revision step 2: captions, render only what changed, check, before/after |
| `vs lessons brief\|add\|learn\|check\|list\|retire --brand <Client>` | what feedback taught us, applied and QA-checked |
| `vs present <final.mp4> --project P [--task CODE --version v2]` | Frame.io-style review page: comments pinned to frames |
| `vs present notes <comments.json\|csv> -o notes.txt \| present link <dir> <url> \| present pref [ask\|always\|never]` |  |
| `vs timeline make --hook H1 <edl> <final.mp4> [tx] --hook H2 ... --project P --version v6` | Premiere-style editing window, ONE per ad: a tab per hook, shared body once, project bin; drag a clip onto a shot to swap it |
| `vs timeline apply out/timeline/<v> <changes.json> --project P --suffix v7 (new EDL per hook) \| timeline make <edl> --video f.mp4 (no hooks) \| timeline link <dir> <url>` |  |
| `vs timeline preview out/timeline/<v> <changes.json> --project P [--hook H2]` | quick low-res render of the page's changes |
| `vs ad from <h1.edl> <h2.edl>... -o ad.json \| split ad.json \| info \| render ad.json -o out/ads` | one ad, many hooks: shared body + openings |
| `vs batch plan <briefs.md> --client C --prefix AC \| setup \| run --stage plan\|draft \| status \| continue <b> <CODE> "msg"` | many ads, headless, one board |
| `vs frameio upload out/*.mp4 --project "Acme" [--folder-name AC0001] --share` | push finished ads to Frame.io, print the review link (login: vs frameio login) |
| `vs deliver setup <Drive folder link> --name N` | one-time: delivery target + its Apps Script (any file size, no local copy) *(add-on: drive-delivery)* |
| `vs deliver plan <project> [--to N]` | latest version of every file -> request \| deliver upload <project> <res.json> \| deliver verify <project> <listing.json> *(add-on: drive-delivery)* |
| `vs social prep <final.mp4> --platforms tiktok,reels,shorts,youtube,linkedin,x --project P` | files + captions to approve *(add-on: social-posting)* |
| `vs social check <post.json> \| social log <post.json> <platform> --url U \| social pref [ask\|never]` | (posts via Composio) *(add-on: social-posting)* |

## Build the edit

| Command | What it does |
|---|---|
| `vs cuts <transcript.json> -o work/edl.json [--max-pause 0.45]` |  |
| `vs reframe <edl> --aspect 9:16 -o work/edl.v.json [--hold 1.2 --no-split]` | podcasts/interviews: frame whoever speaks, split-screen when two talk |
| `vs beats snap <edl> --beats work/beats.json -o work/edl.beat.json [--every 2]` |  |
| `vs multicam --sync s.json --angle V=MIC ... [--wide V] --mix A --end T -o work/edl.json` |  |
| `vs captions <transcript.json> <edl.json> -o work/captions --style bold-pop\|clean\|minimal\|karaoke\|highlight\|rise\|glow --aspect 9:16` |  |
| `vs wordcaps <transcript> <edl> -o work/wc --style highlight [--engine auto\|ass\|fframes --edl-out e.json] \| --status` | animated word captions *(add-on: local-extras)* |
| `vs render <edl.json> -o out/draft.mp4 [--preview --preset reels --captions c.ass --range 10-20]` |  |
| `vs encoders [--refresh]` | hardware encoders that work here; vs render --hw auto\|on\|off (auto for --preview), software fallback |
| `vs edl show\|at\|lint\|trim\|split\|cut\|delete\|move\|insert\|set\|undo\|redo\|history\|diff\|ids\|merge <edl>` | small edits with version history |
| `vs edl merge <edl> --base v3 --person their.json` | three-way merge of the person's and the agent's edits (person wins conflicts) |
| `vs follow <edl> --seg 3 --box x,y,w,h --at 12.4 --punch --preset reels \| --overlay 0 -o e.json` | crop follows an object (give the render's aspect), or pin an overlay |
| `vs offer check work/offer.json \| apply work/offer.json <edl> -o e.json` | price drops, codes, countdowns, end cards: every number computed |
| `vs hf render [hyperframes render args] \| hf workers` | HyperFrames renders with the right number of Chrome workers, retried on failure |
| `vs review <edl> [--preset reels --captions c.ass --transcript t.json]` | lint + preview render + QA + images -> work/review/rNN/review.md |
| `vs notes add work/notes.json --edl work/edl.json notes.txt \| list \| done <id> --how "..."` | timestamped feedback as a checklist |
| `vs translate export <transcript> <edl> -o work/tr/es.json --lang es \| check \| subs \| dub --clips dir` | subtitles + dubbing *(add-on: ai-voice)* |
| `vs ads brief work/brief.json \| plan <brief> -o work/ads \| qa <video> --edl e --brief b \| sheet out/ads -o review.html` | UGC/VSL ads |
| `vs learn source\|scan\|sample\|next\|tag\|atlas\|find\|fetch\|use\|status <Library>` | learn a client's footage from Drive, Frame.io, Dropbox, OneDrive, web pages, links or a folder *(add-on: cloud-libraries)* |
| `vs task new\|deliver\|feedback\|resume\|done\|note\|restore <CODE> \| list [--open]` | client task history by code: versions, feedback, pick up where you left off |
| `vs higgsfield add <account> \| list \| use <account> [--project p] [--workspace id] \| current \| remove` | one MCP connection per Higgsfield account *(add-on: ai-generation)* |
| `vs gen plan <script.json> \| next \| done <jobs> <id> --url u \| fetch --project p \| edl -o e.json` | AI presenter + b-roll via Higgsfield MCP *(add-on: ai-generation)* |
| `vs proxy <files\|folder> [--height 540]` | light proxies for 4K/long sources (used by --preview) |
| `vs ai track <edl> --aspect 9:16 \| match <ref> <clip> -o x.cube \| stems \| cutout \| upscale \| interpolate \| status` | (AI with fallbacks) *(add-on: local-extras)* |

## Music & sound design

| Command | What it does |
|---|---|
| `vs music analyze <track> \| music fit <track> --edl e.json -o work/music_fit.wav` | BPM/sections; fit to edit length on downbeats *(add-on: ai-voice)* |
| `vs packs list \| packs install --defaults \| packs add <git-url> --name n --path p --license L` | free GitHub sound libraries |
| `vs sfx plan --edl e.json \| --hyperframes dir \| --video v.mp4 [--style talking-head\|tutorial\|ugc-ad\|montage\|launch]` |  |
| `vs [--words draft_words.json] [--risers] -o work/sfx_plan.json` | find every moment, place measured recordings |
| `vs sfx apply <video> --plan p.json -o out.mp4 [--stem sfx.wav]` | \|  sfx merge <edl> --plan p.json -o edl.sfx.json |
| `vs sfx plan ... --snap out/draft.mp4 --sheet` | snap cues to the frame the picture changes; frame per cue to judge |
| `vs sfx check --plan p.json` | measured landing of every sound vs its frame (EBU R37 limits) |
| `vs sfx library \| sfx analyse <files\|dirs> \| sfx bank --from earshot` | what's available / onset-hit-crest-level / earshot bank |
| `vs earshot critique <video> \| timeline <video> \| describe <wav> \| ...` | (optional; vs setup --earshot) *(add-on: local-extras)* |

## Check & deliver

| Command | What it does |
|---|---|
| `vs qa <video> --edl e.json --transcript t.json [--preset reels --max-length 60 --strict --fix-loudness e.json]` |  |
| `vs qa watch <video>` | frame-by-frame faults: stray frames, single black frames, white flashes, flicker (in vs qa too) |
| `vs qa visual <edl> --video out/draft.mp4 [--transcript tx --project P --min-broll 3]` | shot sheets + black/frozen/repeat/short/off-topic b-roll checks |
| `vs match <ref.mp4> <draft.mp4> [--edl e.json --lut work/look.cube]` | how the draft differs from a reference: pace, hook, motion, look, sound (score + fixes) |
| `vs eval list \| prepare -o evals/run \| score <run> \| compare <old run> <new run>` | evaluation suite: does each release edit better? |
| `vs convert <in> -o out.gif\|.webm\|.mov\|.mp3\|.wav\|.mp4 [--target-mb 15 --enhance-voice --height 1080]` |  |
| `vs thumbs <video> -o work/thumbs [--at 12.4 --title "TEXT" --size 1280x720]` |  |
| `vs export <edl.json> -o out/rough_cut [--formats edl,fcpxml,xml,otio,capcut]` | Premiere/Resolve/FCP/OTIO/CapCut |
| `vs yt-dlp <args>` | downloader from the plugin venv |
