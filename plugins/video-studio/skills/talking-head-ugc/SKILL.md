---
name: talking-head-ugc
description: The editor's standing rules for building AI talking-head / UGC ads from a Hyperscale brief (first written for Haven & Spool #769, Pod 5) - analyse the brief and every reference video first, tell the plan and price before generating, build the person from a reference photo (not a start frame) with Muse Video 2, keep product size, cap state, lighting, voice and pace consistent across takes, rebuild take 1 for every hook, captions plain white inside the Reels safe zone, QA every take, review page per hook, upload only when asked. Use for any talking-head, selfie, testimonial, "friend recommendation", UGC or Muse build, any H1/H2/H3 hook set, or when the person says "next ad", "new brief", "build it like 769".
---

# Talking-head / UGC ads: the editor's rules

These are the person's own instructions from building #769 ("I Had It Backwards", Sip2Sleep talking-head
reference) and #754. Follow them on every new ad unless they say otherwise. Hyperscale mechanics (tools,
`vs hyperscale`, uploads) live in the `hyperscale-briefs` skill; brand rules in
`video-studio/library/<Brand>/` (for Haven & Spool: `BRAND.md`, `REALISM.md`, `launched/UGC_PLAYBOOK.md`).

## 1. Analyse before anything else
1. `get_brief(number)`: idea, angle, script rows, editing notes, avatar/environment notes, hooks, sizes, target length.
2. **Open the reference doc and watch everything in it**, including the strategist's screen-recording walkthrough
   (it often says what they really want, e.g. "use the new Meta AI video").
   - Google Doc: Drive connector, or `docs.google.com/document/d/<id>/export?format=txt|html` for link-shared docs.
   - Videos: `vs watch <url>` (Drive, TikTok, IG, FB), or a plain download of a media link in the doc.
   - Transcribe with word timings (`tools/words.py`) and make a frame sheet.
3. **If the doc or a video won't open, say so and ask** ("set General access → Anyone with the link → Viewer, or paste
   the links"). Never substitute a guessed reference: on #769 a guessed Sip2Sleep ad from the Ad Library was the
   wrong one. Never bypass a login or bot check.
4. Report the reference **second by second** (what she says / what we see), its format facts (framing, light,
   cuts, B-roll, music, captions, pace in words/s, where the product goes to the lens), and a table mapping the
   reference's beats to our script line by line. Then the shot plan per take.
5. Flag, don't fix silently: script length vs target (words ÷ pace), "real creator" vs AI, claims that clash
   with the brand guide. Never trim or reword the strategist's script on your own.

## 2. Tell the plan, then wait
- **Before generating anything, say exactly what you will do** (takes, lines per take, references, start state,
  lighting, pace, captions, edit) **and the price**, and wait for a yes. When the person corrects the plan,
  restate it and confirm you understood before spending.
- Default to **one take per section** unless they ask for more.
- Quote with `quote`; Muse bills about $0.012/s (a 20 s take ≈ $0.24). Report the real total after.
- "Stop" means stop now: kill your background jobs, start nothing new, say what is still rendering.
- "Keep the rest as it is" means touch only what they named.

## 3. Model and inputs (talking heads)
- **Muse Video 2** (`muse-video-2`, Meta): 4-30 s with sound, 720p, 9:16. Takes **either** a start frame **or**
  reference images, never both.
- **The person's photo is a REFERENCE image, not the start frame.** Pass it in `reference_image_urls` with the
  product photos so the woman, her room, the bottle's true size and how she holds it carry over, while each take
  starts in its own natural pose. (Upload local images with `start_reference_upload` + `curl -X PUT`.)
- Product photos come from the Products tab (`list_products`). For the Haven & Spool roll-on: the cap-off photo
  (`…hs-c-rollon.webp`) and the cap-on photo (`…_resize.jpg`). The ball is **pale, frosted, milky rose quartz,
  almost white**, never bright pink. Real label, true 50 ml size (about as tall as her face when held up).
- If a still needs fixing (product size, cap), keep the person identical: cut the real product out
  (`recraft-bg`), composite it at the right size, then one `nano-banana-edit` pass only to blend the hand.
  Don't feed the person's photo into an edit as a reference: the editor copies the whole person.

## 4. Writing each take's prompt (fixed sections, every take)
```
REFERENCES: Image 1 = the woman (face, age, hair, clothes, room) + true bottle size and grip; Image 2 = product cap off; [Image 3 = cap on]
SHOT: real phone selfie at arm's length, slightly below eye level, one continuous take, small handheld sway
LIGHTING: soft, even, slightly cool window daylight like an overcast day; even on her face, gentle shadows,
          slightly underexposed house light, true neutral colours; no golden sun, warm glow, streaks, backlight or grade;
          unedited phone footage, slight softness, mild grain
START: the product's exact state at frame 0 (cap on / cap off, where it is held)
VOICE + PACE: "about 3.8 words per second", one consistent voice description (e.g. American woman ~60, warm,
              slightly husky, friendly Midwestern, close phone mic, quiet room)
LINE: She says, word for word, once: "…"
ACTIONS: keyed to words ("on 'roll-on' she pushes the bottle to the lens…")
PRODUCT: same real size as Image 1 the whole take; [castor oil is clear: only a subtle dewy shine, no white residue]
AUDIO: her voice + room tone, no music. No captions, no on-screen text, no other people.
```
- **Pace**: the person sets it (3.6 → 3.8 words/s on #769, about 55 s). Take length = words ÷ pace, rounded up;
  keep takes ≤ about 25 s; split at sentence ends.
- **Continuity across takes, like one real recording**: write each take's START from how the last one ended.
  #769: take 1 starts closed and she twists the gold cap off at the lens on the hook; takes 2-3 start cap off.
- Copy the reference's product moves: product at the lens on the hook, on the product name, in a use demo, on the CTA.
- Content filter refusals: reword the direction (e.g. "exasperated" → "honest"), keep the script line, re-send.

## 5. Hooks (H1 / H2 / H3)
- Only the hook line changes; same person, room, light, take style.
- **Make a new take 1 for every hook**, with the new line flowing straight into the bridge in one continuous take
  until take 2. Never splice a new hook onto H1's take 1: the cut into the bridge feels fast and awkward.
- Takes 2 and 3 are shared by all hooks.

## 6. Edit and captions
- Jump cuts between takes; trim each take just after its last word. No music unless the reference has it.
  Loudness -14 LUFS, true peak -1.5 dBTP, metadata stripped.
- **Captions follow THIS ad's reference, never a previous ad we made** (editor's rule, #774): copy its font
  style, case, colours (box, outline, highlight word), words per caption, where it breaks a sentence, and its
  timing against the speech. Analyse the reference frame by frame first (caption change times vs word timings).
  Only the position is ours: always inside the safe zone below. (Plain white / no outline was #769's reference,
  not a default.)
- **Lip sync:** cut every shot to an exact frame count from the master timeline, and build the voice
  sample-exact (no per-take loudnorm: it drops ~100 ms per file and the voice drifts ahead). Verify both
  picture and voice against the source takes before delivering.
- **Always inside the Reels safe zone** (`video-studio/library/HavenSpool/brand/safe_zone_9x16_meta_reels.png`;
  red = covered by the app): safe area x 52-1024, y 284-1362 in 1080×1920; the profile picture + page name cover
  x 86-437, y 1256-1340, so captions end above y 1250. Default talking-head line: bottom edge y ≈ 1235
  (ASS bottom-centre, MarginV 685), under the chin, off the face and the product. Never in the "Shop now" / ad-copy band.
- Captions must match the script's spelling, not the transcriber's: "fifty", "Ten seconds", "cold-pressed",
  "onto", rejoin hyphenated words.
- `tools/assemble.py` does all of this (takes, trims, captions, loudness); see its header.

## 7. QA before showing anything
For every take: transcribe and compare to the script word for word, measure words/s, frame sheet (12 frames),
check product size / cap state / label / ball colour, white residue on skin, face and voice consistency across
takes (median pitch within ~15 Hz). For the cut: overlay the safe-zone template on several frames, loudness,
length vs target, every cut point. Report slips honestly (e.g. Muse tends to say "ugh, all the time" for
"Oh, all the time"), and offer the cheapest fix (redo only that take).

## 8. Deliver
- One review page per hook (`vs present <mp4> --out <dir> --title "H1 769" --version vN`; if over 14 MB,
  first make a 540×960 CRF 26 copy). Republish the same page for new versions so the link stays.
- Send the full-quality MP4s with `SendUserFile`.
- **Upload to the brief only when asked** (`start_brief_upload` per hook → `curl -X PUT` → `finish_brief_upload`).
  Don't send to review unless asked: that notifies the strategist.
- Hand-off note: deviations (wording slips, length vs target, AI vs "real creator", brand-guide clashes).
