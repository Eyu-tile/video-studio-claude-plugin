# Starter workspace

A blank workspace in the layout Video Studio expects. Copy the `video-studio/` folder into the root of a
project (or run `vs init`, which creates the same thing) and fill in the three style files:

| File | What goes in it |
|---|---|
| `video-studio/style/brand.md` | Colours, fonts, logo rules, caption style, words to avoid. |
| `video-studio/style/moves.md` | Editing moves that work for this brand (pacing, transitions, zooms). |
| `video-studio/style/notes.md` | Feedback that should never be repeated. `vs lessons` adds to it. |

Projects are created with `vs new <name>` under `video-studio/projects/`. Footage and renders are
git-ignored by default; style files and lessons are meant to be committed.
