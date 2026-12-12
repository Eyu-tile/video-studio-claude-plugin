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

## What the live ads look like (Meta Ad Library)
Haven & Spool's page has about 1,100 video ads on Meta (Sept–Dec 2026). The first verified 58 live unique creatives
(2026-12-10) are frame-checked; the rest are still being pulled.
- **Most of them are a woman talking to her own camera:** arm's length or phone propped, mid-sentence from the first
  frame, captions burned in. 35–55, ordinary and pleasant. Hoodie and beanie, towel turban (GRWM), apron in her kitchen,
  bathrobe, tank top. Bedroom, bathroom, kitchen, living room.
- **Light** is whatever the room has: window daylight or a soft lamp. Never golden-hour glow, never harsh.
- **Long runners** (live since 24 Sept): the "3 mistakes buying castor oil" mashup (product b-roll + towel-turban
  GRWM woman), "Fifty-one? You're lying" (talking head in a beanie), "Less puffy everywhere" (a woman demonstrating
  the three spots in her living room).
- **Mashups**: many different women, 1–2 s each, cut to one voiceover; product in hand in real rooms; oil on the
  roller close to the lens.
- **Proof shots**: skin-tag Day 1 → Day 4 on real-looking skin; 3D mechanism animation; a doctor or a man as presenter
  in a few.
- Product shots are hands holding the real bottle on a counter or by a window, never floating or glossy.

**Stopped ads (round 2, 19 more creatives, 77 unique in all).** These ran and were switched off, so they show what
was tried, not what won:
- Angles beyond depuff: skin tags (neck, underarm; "no cutting, no burning"), castor-oil belly packs ("night one →
  morning three"), wrinkles with age labels ("Age: 60" on real older faces), a man using it on brows and hairline,
  store-shelf comparisons ("I was wrong buying the cheap one"), 50%-off and "ends today" sale cards.
- Styles that were stopped: long Pixar-style 3D cartoon stories (2.5–8 min), a cartoon skeleton explaining skin
  tags, glowing-organ "drainage" AI, a whiteboard professor (3.5 min). Treat these as tests, not the house look.
- The real-person ones match the live ads: a woman in a tank top or beanie talking to her phone in her own room,
  plain window light, captions. The AI clips that pass for real do the same: a woman in a knit sweater by a window
  holding the bottle, older women with real lines and no retouching filmed as a selfie.
- Round 3 (84 unique in all): the longest stopped ads (4–5 min) are one woman answering a viewer's comment, with the
  comment sticker on screen. Beanie or head wrap, zip hoodie, a plain wall behind her, rolling the oil on her neck
  while she talks. The short ones are a 12 s GRWM (spa headband, tank top, "thyroid, brows, under your eyes")
  and belly-wrap mashups that mix a real woman in her bedroom with 3D gut close-ups.
- The page also carries a few ads for another brand ("Koji", a collagen night mask). Leave those out.
- Round 4 (95 unique in all, incl. ads running on 11 Dec): the most natural new ones are a woman in a beanie giving
  an "update" from her living-room couch with her kids playing behind her (real life going on in the background
  sells it), and a 10 s bare-face selfie of a 62-year-old with long silver hair in soft morning light ("62. No
  makeup. No filler."). That one is the best reference for an older woman that doesn't look plastic.
  Also new: a founder sitting on a sofa under lamp light talking to camera, a quick bathroom demo (hand + bottle
  close-ups, roll on the forearm, massage the jaw), an elderly herbalist in an apothecary, and a Pixar-style
  skin-tag character.
- Angles now running beyond depuff and skin tags: lymph points (jaw, armpits, elbows, knees), neck/thyroid wrap,
  belly wrap for bloating, psoriasis and eczema, joints and stiff hands, period cramps, "how to spot a fake",
  tier lists of skin-tag removal methods.
- Pull finished 12 Dec 2026: 218 ad IDs, 95 unique videos. Further listings only repeat the same creatives
  (most of the page's ~1,100 ads are the same video run as several ads).

## Recipe
1. Start frame: a still in plain daylight (or lamp light at night), a pleasant ordinary woman, real healthy skin,
   selfie framing, the real product photos as references.
2. Seedance 2.5 with `@Image1` = that still (+ product photos), and when the action is tricky, `@Video1` = a few
   seconds of a real woman doing the same gesture (body language only).
3. Prompt: iPhone UGC selfie recording; plain light; real un-retouched skin; slightly soft, mild noise, small
   autofocus/exposure shifts; handheld sway; everything in focus; no grade, no filter; brisk real-time timed actions,
   1× speed, no slow motion.
4. In the edit: no sharpening, no HDR or "phone" filter; only light grain if the whole ad needs it to match.
