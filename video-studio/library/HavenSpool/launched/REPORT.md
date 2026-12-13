# Haven & Spool: what the 441 launched ads teach us

Source: the Completed / Launched export from Hyperscale (all time, up to 8 Dec 2026), every brief read in Hyperscale,
27,471 team generations with their prompts, and the 263 Library items. Built 13 Dec 2026.

Files next to this one:
- `briefs_launched.csv`: every launched brief with status, spend, ROAS, video type and a short summary.
- `UGC_PROMPTS.md`: the full prompts most likely behind each UGC winner, scaling and testing ad.
- `sheet_winners.jpg`, `sheet_scaling.jpg`, `sheet_losers.jpg`: frames from those clips.

## The groups

| Group | Briefs | Spend | ROAS | What it means |
|---|---|---|---|---|
| Winner | 41 | $582k | 1.23 | 79% of all spend. Every winner spent at least $1,058. |
| Scaling | 72 | $148k | 0.93 | Spent $200 to $35k; median ROAS 0.89. |
| Loser (Testing, $50+ spent, ROAS under 0.8) | 32 | $3.4k | ~0.3 | Got money and didn't convert. |
| Turned off | 57 | $0.8k | | Mostly killed before spending. |
| Other Testing | 239 | $3.7k | | Most have under $10 spent: not judged yet. |

Total: $738k at ROAS 1.17.

## What wins, from the numbers

- **Skin tags carries the account.** 23 of the 41 winners and $395k of spend. Next: Multi-use, Lymph Nodes, Value
  (price/offer), Anti-aging. Bloating has 42 briefs and only 1 winner. Lymph drainage has 22 briefs and none.
- **Copy what already works.** The Duplicates pod (real TikTok/Instagram creator ads remade with our product) holds
  $426k of spend at ROAS 1.21, including 4 of the top 6 winners. Pod formats that copy a viral reel shot for shot
  (#165, #316, #407, #243) are the next biggest.
- **Formats:** Us vs Them, Storytelling, Transformation and Reverse Psychology have the most winners. Ranking and
  Symptom to Root Cause win 2 of 10 each. Problem into Solution: 18 briefs, no winner, ROAS 0.55.
- **Awareness:** Problem aware and Product aware win. Unaware: 33 briefs, no winner, ROAS 0.78.
- **Video type:** AI Animation has 49 briefs, 1 winner and ROAS 0.71 (the cartoons are the weakest group). Voiceover + B-roll,
  Talking Head, AI talking head and Doctor carry the spend.
- **Pod 5 (ours):** 28 briefs, no winner yet, 6 scaling (#578, #600, #476, #529, #458, #589), ROAS 0.83.

## The UGC winners, scaling and testing ads: what they have in common

(Frames in `sheet_winners.jpg` and `sheet_scaling.jpg`; prompts in `UGC_PROMPTS.md`.)

| Brief | Status | Spend / ROAS | What's on screen |
|---|---|---|---|
| #182 | Winner | $60.6k / 1.10 | Remake of a TikTok creator: close selfie of a 40s woman in a bathroom with a skin tag on her face, a big shocked reaction, then the bottle in hand. |
| #108 | Winner | $53.2k / 1.20 | Duplicate of a TikTok Shop creator video. |
| #165 | Winner | $37.1k / 1.34 | Copy of a viral lymph reel: extreme close-ups rolling behind the ear, jaw and collarbone on a couch, then a "snatched" reveal. |
| #316 | Winner | $19.5k / 1.07 | An ordinary man in a blue shirt at his office desk rates skin-tag methods 1 to 10, deadpan; pop-up photo cards. |
| #181 | Winner | $8.9k / 1.28 | Price-drop offer ("When I dropped the price, you didn't buy it") with a woman rolling it under her eyes. |
| #75 | Winner | $6.0k / 1.29 | "Don't buy this", green-screen woman ~40. |
| #561 | Winner | $2.7k / 1.35 | Extreme close selfie of one skin tag under the eye: roll on, dries, falls off. Music and a POV header only. |
| #419 | Winner | $1.1k / 1.28 | Same man as #316 with a tier board (S to F), slapping cards on it. |
| #157 | Winner | $1.1k / 1.24 | A bald man in his 50s in a yellow polo in his living room: "My dermatologist wanted $150 per skin tag." |
| #407 | Scaling | $34.5k / 0.94 | An Amish woman at her kitchen table: castor seeds, a cheap plastic bottle vs ours, "Big Pharma" remedy talk. |
| #349, #256 | Scaling | $22.1k, $3.7k | A woman in her 40s–50s, glasses, cardigan, in her bathroom, holding the bottle and talking fast to her phone. |
| #243, #408 | Scaling | $17.1k, $1.9k | An older African woman healer rolling it on a younger woman's neck; the tags visibly drop. |

The pattern:
1. **The problem is on screen in the first second.** A skin tag on the face or neck, a puffy jaw, a cheap plastic
   bottle. The winners show the thing, not a pretty face.
2. **Ordinary people with a strong identity.** A middle-aged office guy, a bald man in a polo, an Amish woman, an
   older healer, a 40s mum in glasses. Never a model. When the face is too pretty or too young (#326, #412, #548), it loses.
3. **One fixed phone camera and one continuous take.** Desk, kitchen table, couch, bathroom. Plain room light. The
   prompts say "a real amateur home video", "an ordinary TikTok someone filmed at their own desk", "nothing it films
   with is ever visible".
4. **Copied from a proven reel.** The structure, pacing and shot order come from a reference that already went viral.
   The winners change the face, the product and the words, nothing else.
5. **Fast talk or no talk.** Either a quick creator delivery (#349: "200–220 words per minute, start speaking in the
   very first frame") or music with one fixed header (#561).
6. **The real product in hand, label to camera**, often next to a cheap generic bottle for contrast.

## How the winning clips were made (prompt recipe)

From the prompts in `UGC_PROMPTS.md` (Seedance 2.5 for nearly all; Wan 3.0 and Genjutsu Motion Transfer for #316/#419;
Kling and Genjutsu for the early Duplicates):

- **A start still first.** A Seedream / Nano Banana / GPT Image still of the person in the exact room and framing
  ("ultra realistic vertical 9:16 phone photo from a tripod at eye level, an ordinary frame from a TikTok someone
  filmed at their own desk: not professional, not a campaign").
- **A reference map at the top of the video prompt:** `@Image1` = master frame (frame one is this exact image),
  `@Image2` = face only, `@Image3` = clothes, `@Image4` = our roll-on only, `@Video1` = motion only (head tilts, nods,
  pauses; "do not copy its person, room or audio"), `@Audio1` = voice only.
- **Look lines:** "real unedited iPhone front-camera selfie", "true-to-life colour, mild shadow noise, slight digital
  sharpening, no grade, no polish", "auto-exposure drifting slightly", "NOT a 3D render, NOT a cartoon, NOT an advert".
- **Locks:** background lock (every object named, "they never change, never morph"), light identical in every take,
  exactly one person, same clothes throughout.
- **Dialogue written into the prompt**, word for word, with pronunciation spelled out ("HECK-sane", "riss-in-oh-LEE-ick"),
  accent and age of the voice, and "every word exactly once, no ad-libs".
- **Timed actions:** "On 'the remedy' she lifts the bowl…", "FIRST: … LAST: …".
- **Negatives:** no smooth plastic AI skin, no younger face, no golden glow, no rim light, no blurred background,
  no beauty retouching, no text.

## What the losers did (don't repeat)

(Frames in `sheet_losers.jpg`.)
- **Cartoons and 3D characters** (#560 castor-bean character, #501 Pixar-style women, #283 animated bloating story,
  #288): AI Animation is the weakest video type, ROAS 0.71 overall.
- **Pretty, young or polished faces** where the brief needed an ordinary woman (#326 young woman in a beanie, #412 a
  model-looking man in a pink shirt), and rosy, glowing skin in a towel turban (#548, #457, both ours).
- **No problem on screen**: routines and B-roll montages where nobody shows a tag, a puffy jaw or a reason to buy
  (#548, #457; #529 is still on Scaling but at ROAS 0.11).
- **Unaware-level openers and mechanism-first stories** (#322 "one worker in your body", #320 "3 signs of stuck waste").
- **Empty briefs**: several Pod 4 storytelling briefs went out with no script (#583, #161, #82) and spent with ROAS 0.
- **Broken AI tells** flagged in review notes: lip-sync drift (#92), the voice changing mid-video (#428), brand-name
  audio that sounds pasted in (#94).

## For Pod 5's next briefs

1. Start every UGC ad from a reference reel that already won, and copy its shots exactly.
2. Cast ordinary 45–65 faces with something specific about them (glasses, a cardigan, a job, a kitchen). No models.
3. Show the problem in frame one, then the roll-on, label to camera.
4. One fixed phone, one take, plain room light; build the still first, then Seedance with the reference map above.
5. Avoid cartoons, glowing skin and "routine" montages with no problem in them.

## Limits of this analysis

- Hyperscale doesn't record which generation went into which ad. Clips were matched by editor, the 3 weeks before
  launch, and words shared with the brief. Confidence is listed per match in `UGC_PROMPTS.md`. Two matches are wrong
  (#325, #476).
- The Duplicates pod's editor works under an account that isn't named in Hyperscale. It was matched by the tools used
  (Genjutsu Motion Transfer, Kling Motion Control).
- Many briefs (mostly Duplicates and Pod 4) have no script, only a reference link and "copy reference" notes.
- Testing ads with under $50 spent are not judged.
