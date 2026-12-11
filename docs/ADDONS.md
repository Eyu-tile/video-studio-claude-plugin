# Add-ons

Generated from `plugins/video-studio/addons.json` by `scripts/gen_docs.py`.

**Core editing toolkit** is always on: Everything that runs on your own machine with no outside account: transcribe, plan, cut, render, captions, colour, audio, music fitting, sound design, QA, exports, review and timeline pages, lessons and task history.

Needs: ffmpeg (with libass), Python 3.10+, Node 22+ (motion graphics), a Whisper backend (vs setup installs it).

Add-ons connect Video Studio to services **you bring yourself**. Each uses your own account or key,
and that service's own terms and charges apply. See what is set up on your machine with
`vs addons`, and the details of one with `vs addons show <id>`.

| Add-on | What it adds | What it needs | Set up |
|---|---|---|---|
| **AI generation (Higgsfield)** (`ai-generation`) | AI presenters, talking heads, b-roll, stills and voice generated inside Higgsfield, tracked as jobs and pulled back into the edit. Every generation's cost and outcome is remembered (vs spend) so budgets hold and the next prompt starts from what worked. | Your own Higgsfield account, connected in Claude Code (/connect-higgsfield). Generations bill that account. | `/connect-higgsfield` in Claude Code, then `vs higgsfield list` |
| **AI voice and music** (`ai-voice`) | Voiceover, voice cloning, dubbing for translations, and generated music beds. | An API key for at least one of: ElevenLabs, HeyGen, OpenAI, Google Gemini. | `vs keys ask elevenlabs   (or heygen, openai, gemini)` |
| **Stock libraries** (`stock-media`) | Search stock video, photos, music and sound effects. Free-internet sources (Internet Archive, Wikimedia, Openverse) work without this add-on. | Free API keys for any of: Pexels, Pixabay, Unsplash, Freesound, Jamendo. | `vs keys ask pexels   (or pixabay, unsplash, freesound, jamendo)` |
| **Client libraries in the cloud** (`cloud-libraries`) | Learn a client's footage library straight from Google Drive or Dropbox without downloading everything. | A Google Drive API key and/or a Dropbox token. Public links work without them, more slowly. | `vs keys ask gdrive   (or dropbox)` |
| **Drive delivery** (`drive-delivery`) | Deliver approved videos into a client's Google Drive folder at any size, with a delivery log. | A Google Drive folder you can edit and a one-time Apps Script set up by `vs deliver setup`. | `vs deliver setup <Drive folder link> --name <client>` |
| **Social posting** (`social-posting`) | Post finished videos to TikTok, Instagram Reels, YouTube, LinkedIn and X, with captions and a post log. Nothing is posted without approval. | A Composio account with your social accounts connected. | `vs setup --social` |
| **HyperFrames motion graphics** (`hyperframes`) | HTML-to-video motion graphics, 450 ready-made blocks, and rebuilding any video as an editable project. Third-party (HeyGen, Apache-2.0); its CLI sends usage telemetry unless disabled. | Node 22+ (npx downloads the HyperFrames CLI on first use). | `vs setup`, then `npx hyperframes telemetry disable` if you want no telemetry |
| **Local extras** (`local-extras`) | Heavier local tools: earshot listening for sound design, rea-video shot forensics, Demucs stem separation, OpenCV scene and subject tools. Optional vs-fx caption sidecar (fframes): word captions as a transparent overlay. | Disk space (Demucs is about 2 GB). No account. | `vs setup --earshot \| --rea \| --stems \| --ai; vs-fx: cargo build --release in plugins/video-studio/sidecar/vs-fx (needs Rust and libvpx headers)` |

## Skills and commands per add-on

- **ai-generation**: skills `ai-presenter`; commands `vs gen`, `vs higgsfield`, `vs spend`
- **ai-voice**: skills `video-translate`, `video-music`; commands `vs translate`, `vs music`
- **stock-media**: skills `video-assets`; commands `vs fetch`
- **cloud-libraries**: skills `library-learning`; commands `vs learn`
- **drive-delivery**: skills `video-delivery`; commands `vs deliver`
- **social-posting**: skills `social-post`; commands `vs social`
- **hyperframes**: skills `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `reverse-any-video`, `style-sampling`
- **local-extras**: skills `video-sound-design`, `video-breakdown`; commands `vs earshot`, `vs rea`, `vs ai`, `vs wordcaps`

Keys are stored outside your projects (`~/.config/video-studio/`, mode 0600) by `vs keys`, never in
chat or in the repository. `vs addons` reports which provider has a key but never prints a key.
