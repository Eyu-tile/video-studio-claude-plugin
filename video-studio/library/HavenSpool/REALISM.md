# Haven & Spool: how the approved clips get their realism

Learned 2026-12-10 from the whole Hyperscale Library (261 saved items from every editor: frames of all of them, and the
87 prompts still retrievable). Supersedes LESSONS.md L9 ("slightly harsh lighting... iPhone-style"): pushing grit, harsh
light, redness and sharpening made #605 v2 look worse, not more real.

## What the natural clips have in common (look)
- **Plain daylight or ordinary room light.** Cool, slightly uneven window light, or a warm lamp/vanity at night. Not
  golden-hour sun on every face (our own prompts used golden sun in 19 of 32; the team in 4 of 55).
- **Real but healthy skin.** Pores, fine lines, a natural sheen where the oil went. No forced redness, sun spots or
  crushed shadows, and no beauty glow either.
- **Ordinary, pleasant women** with everyday hair and clothes (robe, tee, beanie, towel turban), not models and not
  "rough".
- **Close and imperfect framing.** Selfie at arm's length or a phone propped in front; often the face fills the frame
  and the bottle comes close to the lens; slightly below eye level; a bit off-centre.
- **Image quality:** slightly soft, mild digital noise in the shadows, small exposure and autofocus shifts, everything
  in focus. Never over-sharpened, no colour grade, no background blur. (A sharpening or HDR "iPhone filter" in the edit
  makes it worse.)

## How the team prompts it (Seedance 2.5, 5 to 10 s, 720p)
| technique | team (55) | ours (32) |
|---|---|---|
| a reference image: start frame or character sheet (`@Image1 is the shot...`) | 43 | 13 |
| a real person's video as motion reference only (`@Video1 ... copy ONLY her body language`) | 9 | 0 |
| says "iPhone UGC" / smartphone recording | 23 | 2 |
| autofocus and exposure fluctuations | 11 | 0 |
| normal 1× speed, no slow motion | 24 | 12 |
| timed actions (0–2 s, 2–4 s ...) | 31 | 27 |

Lines that recur in the approved prompts:
- "Authentic everyday smartphone footage with slightly soft image quality, ordinary digital noise, subtle exposure
  imperfections, realistic skin tones and natural facial shadows. Resembles an unedited personal phone recording rather
  than professional photography." (Haseeb)
- "Raw UGC footage she films of herself at arm's length... a small natural handheld sway the whole clip, never locked
  off; plain daylight, real un-retouched skin with natural detail, never over-sharpened, everything in focus, no
  background blur, no colour grading. Real time, never slow motion." (Lliana)
- "All movements at normal everyday human speed, with natural acceleration and comfortable transitions." Movement is
  brisk and flows from one action into the next; the woman is mid-action from the first frame.
- A real woman's clip as `@Video1` for body language only ("ignore its person, face, top, room, light and framing").

## Recipe
1. Start frame: a still in plain daylight (or lamp light at night), a pleasant ordinary woman, real healthy skin,
   selfie framing, the real product photos as references.
2. Seedance 2.5 with `@Image1` = that still (+ product photos), and when the action is tricky, `@Video1` = a few
   seconds of a real woman doing the same gesture (body language only).
3. Prompt: iPhone UGC selfie recording; plain light; real un-retouched skin; slightly soft, mild noise, small
   autofocus/exposure shifts; handheld sway; everything in focus; no grade, no filter; brisk real-time timed actions,
   1× speed, no slow motion.
4. In the edit: no sharpening, no HDR or "phone" filter; only light grain if the whole ad needs it to match.
