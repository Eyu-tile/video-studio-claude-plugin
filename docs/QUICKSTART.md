# Quickstart: your first edit in 10 minutes

You talk to Claude; Claude runs the `vs` toolkit. You approve the plan before anything is rendered,
and you review the result on a page made for comments.

## 0. Working for brands?

`vs brand new "Acme"` then `vs brand job "Acme" "<brief>"`: every ad gets its own task, project and session.
Inside it, the steps below run the same. For a single project without brands, start at step 1.

## 1. Make a workspace and a project

In the folder (ideally a git repository) where you keep a client's or brand's work:

```bash
vs init                  # video-studio/style/{brand,moves,notes}.md and video-studio/projects/
vs new launch-reel       # video-studio/projects/launch-reel/{raw,refs,work,out,assets}
```

Copy footage into `video-studio/projects/launch-reel/raw/`. Optional: put a reference video you like in
`refs/`, and fill in `video-studio/style/brand.md` (colours, fonts, caption style, words to avoid).

## 2. Ask for the edit

> Edit launch-reel into a 45-second vertical Reel. Bold captions, keep the pace of the reference in refs/,
> music under the voice. Show me the cut list first.

Claude will:

1. **Understand** the footage: transcript with word timings, shots, beats (`vs transcribe`, `vs scenes`).
2. **Plan** the edit as a cut list and wait for your approval. This is the first gate.
3. **Draft** a preview render (`vs render --preview`), then check it with `vs qa`: sync, cuts inside
   words, loudness, safe zones, caption sizes.
4. **Show** you the draft and take notes. This is the second gate.
5. **Finish** the final render, platform exports and an `.srt`.

## 3. Review and revise

After every finished video you get two links:

- **Review page** (`vs present`): a frame-accurate player where you and your client pin comments to a
  frame or a range.
- **Timeline page** (`vs timeline`): the edit laid out like an editing suite, with every shot on its
  track and the whole project bin. Drag a better clip onto a weak shot, remove a shot, move a start point,
  or leave a note. An ad with several hooks gets one page with a tab per hook.

Say "the client commented" or "I made changes on the timeline", and Claude turns the comments or changes
into the next version (`vs notes`, `vs timeline apply`) and renders only what changed.

## 4. Keep what you learn

Feedback becomes per-client lessons (`vs lessons`) that are applied before every plan and checked by
`vs qa`, so the same note never comes back twice. Each client job can carry a code with its full
history (`vs task resume <CODE>`), so any session can pick up where the last one stopped.

## 5. Going further

- **B-roll that matches the words:** `vs library index`, describe the clips once, then `vs broll suggest`.
- **Check the picture, not only the sound:** `vs qa visual` after every render.
- **Hooks as one ad:** `vs ad from` your hook edits; fix the body once, `vs ad render` reuses it for every hook.
- **Match a reference:** `vs match <reference> <draft> --edl work/edl.json`.
- **Stay in budget:** `vs spend budget --set`, and `vs spend check` before each paid generation.
- **Many ads at once:** `vs batch plan <briefs.md>`, `setup`, `run`, `status`.
- **Talking heads:** `vs retakes work/transcript.json --apply work/edl.json -o work/edl.retakes.json`.
- **Podcast to vertical:** `vs reframe work/edl.json --aspect 9:16 -o work/edl.v.json`.
- **Prices on screen:** `vs offer apply work/offer.json work/edl.json -o work/edl.offer.json` (numbers computed, never typed).
- **Word-by-word captions:** `vs captions ... --style highlight` (or `rise`, `glow`).
- **Finish in CapCut or Premiere:** `vs export work/edl.json -o out/cut --formats capcut,xml`.

## Next

- Every command: [COMMANDS.md](COMMANDS.md)
- Connect your own AI, voice, stock, Drive or social accounts: [ADDONS.md](ADDONS.md)
- Folders, settings and environment variables: [CONFIGURATION.md](CONFIGURATION.md)
- Something not working: [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
