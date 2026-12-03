---
name: video-review
description: Present a finished video in a Frame.io-style review page - player with frame-accurate timecode, filmstrip timeline with comment pins, comments pinned to a frame or a range, replies, resolve - and bring the comments back as a revision checklist. Offer it at the end of EVERY finished task (final render, delivery, export, ad batch), together with the Premiere-style timeline page (`vs timeline`) where shots can be swapped from the project bin. Use for "present it for review", "frame.io style", "let me leave comments", "send it to the client for notes", "review link", or "the client commented on the review page".
---

# Review page

## At the end of every finished task: ask
When a task is finished (final render done, `vs task deliver`, `/video-export` done, an ad batch rendered), check
the person's standing answer first:
```bash
vs present pref          # ask (default) | always | never
```
- `never`: say nothing about it.
- `always`: make it (below) without asking.
Posting is offered at the same moment (`/social-post`, `vs social pref`): put both questions that are still at `ask`
into ONE AskUserQuestion call, so the person answers once.
- `ask`: ask with the AskUserQuestion tool, header "Review page":
  "Present <file name> in a Frame.io-style review page so you can leave comments on it?" with options
  1. **Yes, create it** - "Player with timecode, filmstrip and comments pinned to frames; I read your comments back."
  2. **No, we're good** - "Finish here."
  3. **Always** - "Create one after every finished task without asking." (then `vs present pref always`)
  4. **Never ask** - "Don't offer review pages." (then `vs present pref never`)

  No: finish with nothing more. Never ask twice for the same delivery.

## Create it
```bash
vs present $P/out/final.mp4 --project <P> [--task <CODE>] --version <v from vs task> --title "<project name>" [--client "<client>"]
```
It writes `$P/out/review/<version>/`: `index.html` (the page), `video.mp4` (a browser copy, H.264, keyframe every
second, under 14 MB so it can be published), `strip.jpg` (timeline filmstrip), `poster.jpg`, `local.html`, and
`publish.json`. Longer than about 6 minutes: present the part under review (`--section 0-300`).

**On claude.ai (the Artifact tool is available): publish it.** Read `publish.json` and call the Artifact tool with
its `file_path`, `files`, `capabilities`, `icon` and `description` (the video, filmstrip and poster go up as files
beside the page). Comments are then stored in the page's shared database: everyone the person shares it with sees
them live, and you can read them. To post there, people need edit access: invite an outside client **by email as
Editor**, and they must sign in with that email and open the invitation link (say so in one line). Everyone else
(Viewers, Commenters, the plain link, signed out) can watch; their notes stay on their device, marked **NOT sent**, with
a warning before they leave, and they send them with Copy notes or Export CSV. Those notes end with an "Access check"
line: `user=false` means claude.ai doesn't link their account to the invite; `write=false` means view-only access.
The page has a Refresh button that re-reads the shared list. Then:
```bash
vs present link $P/out/review/<version> <artifact url>     # remembered, and on the task's version when --task was given
```
Check once after publishing: `ArtifactData` `list` of collection `comments` (empty is fine).

**Anywhere else:** give the person `local.html` to open in a browser. Comments stay in that browser; the page's
**Export CSV** (Frame.io-style columns) or **Copy notes** sends them back.

## Bring the comments back
When the person says they commented (or "the client left notes"):
1. Published page: `ArtifactData` `list` on collection `comments` of the page's URL, save the result to
   `$P/work/review_<version>.json`. Local page: take the CSV they exported or the notes they pasted.
2. `vs present notes $P/work/review_<version>.json -o $P/work/review_<version>.txt` (open comments only; `--all`
   includes resolved). Each line is `0:12.50 text` or `0:27.00-0:30.00 text`, replies appended.
3. `vs notes add $P/work/notes.json --edl $P/work/edl.json --video $P/out/final.mp4 $P/work/review_<version>.txt`
   maps each comment to its shot and source time; for a client task also `vs task feedback <CODE> --file ... --split`.
4. Continue with the notes loop in `/video-edit` (GATE 2). After the revision, deliver it and offer a new review
   page for the new version (one page per version, so comments stay with the cut they were made on).

## The page
- Player: Space play/pause, ←/→ one frame, Shift+←/→ one second, J/L ∓1 s, M mute, F full screen, C comment.
- Timecode HH:MM:SS:FF on real time (the frame within that second), so it matches the `0:27` in notes.
- Comments: pinned to the paused frame, or a range with **+ end point**; replies; Resolve/Reopen; Open/Resolved/All
  tabs; the comment at the playhead shows over the picture; pins on the timeline jump to it.
- Shared names come from claude.ai (only ids are stored); the local page asks for a name once.

## Timeline page (Premiere-style editing window) - build it as soon as the ad is finished
Do not ask: the moment a finished edit or ad is rendered, build and publish its timeline page and give the link
beside the review page. It is the whole edit laid out like Premiere: every clip and asset used, on tracks, with the
project bin, so the person can pick the bad shot and swap in another clip.

**One page per ad, a tab per hook.** Hook variants (H1, H2, H3 ...) share the body; only the opening changes. Pass every
hook of the ad with `--hook`; the page detects the shared body (shots identical from the end), shows a tab per hook
that switches the opening (and the player keeps its place when you are in the body), and marks shots
**Hook only** vs **Body - every hook**. A change on a body shot goes into every hook's EDL; on a hook shot only into
that hook.
```bash
vs timeline make --project <P> --version <v> --title "<name>" \
    --hook H1 $P/work/ads/<ad>_h1.edl.json $P/out/<final_H1>.mp4 [$P/work/<tx_h1>.json] \
    --hook H2 ... --hook H3 ...             [--bin raw,assets/graphics,work/gfx] [--max-bin 160]
vs timeline make <edl.json> --video $P/out/<final>.mp4 --project <P> --version <v> [--transcript tx.json]   # no hooks
```
It writes `$P/out/timeline/<version>/` (`index.html`, `video_<hook>.mp4`, `poster_<hook>.jpg`, `shots.jpg`,
`bin.jpg`, `local.html`, `publish.json`). Publish exactly like the review page (Artifact tool with publish.json's
`file_path`, `files`, `capabilities`, `icon`, `description`), then `vs timeline link $P/out/timeline/<version> <url>`.
Rebuilding is quick: program copies are reused while the finals are unchanged.

The page: hook tabs (or keys 1-9), program monitor (Space, `[` `]` shot to shot), V1 with a thumbnail of every shot at
its true length and number (hook shots outlined, the hook marked on the ruler), plus V2 overlays, T1 text, A
voice/ambience/foley and M1 music tracks; inspector (3 frames, the words spoken over the shot, source in/out, hook or
body); project bin (every clip and graphic in the project with hover-scrub thumbnails, search, All / Unused / In this
edit). Changes: drag a bin clip onto a shot (or click a shot, click a bin clip, **Replace**), drag a shot to the remove
box (or Delete), move a shot's in-point, or leave a note; drag a shot onto another shot to swap them (each keeps its
length, so the voice stays in sync); click an on-screen text to rewrite it (this hook or every hook); drop a sound
from the bin (Sound filter) onto the music track to change the music. Each change has Undo.
`vs timeline preview $P/out/timeline/<v> <changes.json> --project <P> [--hook H2]` renders a quick low-res look at
the changes before the real render. Changes are stored in the page's
`changes` collection (local page: this browser, sent with Copy changes / Export JSON).

Bring them back:
1. `ArtifactData` `list` collection `changes` of the timeline URL -> save to `$P/work/timeline_<version>.json`.
2. `vs timeline apply $P/out/timeline/<version> $P/work/timeline_<version>.json --project <P> --suffix <vN>`
   (writes `<edl>_<vN>.edl.json` for every hook; a single EDL: `vs timeline apply <edl.json> <changes> -o <new>`)
   - replace keeps the shot's on-screen length (slows a short clip to no less than 0.75x, else flags it);
   - remove: b-roll under the voice is covered by its neighbours and never rippled (VO stays in sync); if they
     have no spare footage it is NOT removed and you are told to replace it instead; a talking shot ripples;
   - in-point moves only when the source has enough footage; notes are listed for you to act on.
   - replacing a talking shot: its sound changes too, so you are told to keep the line (audio track or VO);
3. Render the new EDLs (2.17 `--since auto` re-encodes only changed shots), QA, deliver, and make a new review page
   **and** a new timeline page (all hooks) for the new version.
