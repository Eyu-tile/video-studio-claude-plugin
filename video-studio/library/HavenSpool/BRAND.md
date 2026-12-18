# Haven & Spool brand guardrails

Source: `HavenSpool-BrandGuide-Updated.pdf`, 13 pages, shared by the editor in Dec 2026. The reference pages are in
`brand/`: `guide_p5.jpg` (tone and inspiration), `guide_p8.jpg` (logo), `guide_p9.jpg` (imagery and colors) and
`guide_p10.jpg` (typography).

Check every script, caption, graphic, end card and generation prompt against this file before it ships.
`REALISM.md` and `LESSONS.md` still decide how footage must look; this file decides how the brand speaks and
how our own graphics look.

## Who they are

- A direct-to-consumer wellness brand built on organic, cold-pressed oils.
  - Castor oil first, then other natural oils, in apothecary-grade packaging.
  - Expanding into creams and serums.
- The promise is "a considered daily ritual, honest guidance, real conversation".
- It is also a boutique and event space in downtown Logan, Utah. Instagram is @havenandspool. The brand was established in 2025.
- Values:
  - Connection: real relationships with the people they serve.
  - Quality: curating carefully, sustainability.
  - Creativity.
  - Community.
  - Accessible: good things for everyone, never exclusive.
- Vision:
  - A product with purpose: every detail is considered.
  - A brand for the long term: do less, better, with restraint.

## Tone and voice (scripts, captions, VO)

| Trait | What it means in an ad | Avoid |
|---|---|---|
| Calm and thoughtful | Unhurried sentences, a ritual framing ("every night before bed"), room to breathe | Shouting, caps lock rants, "STOP SCROLLING", alarm sounds |
| Community driven | Sounds like a trusted friend or host talking to you: "we", "my mom", "my friends asked me" | Talking down, guru voice, "you're doing it wrong" |
| Elegant yet approachable | Polished and warm, simple words, never cold or exclusive | Slang overload, cheap jokes, luxury snobbery |

**The clarity rule.** The guide says it directly: "The wellness category is loud, full of badges, claims and
urgency, making it difficult to trust what you are actually buying." Haven & Spool is meant to be the
opposite of that. In practice:
- Make one honest claim per ad and back it with a source, such as a cited study or a real customer. Never stack claims.
- No fake badges: "#1", "doctor approved", "clinically proven" without a citation, starbursts, seals.
- No manufactured urgency: countdown timers, "only 3 left", "ends tonight" (unless it's true and the strategist asks for it).
- Exaggerated miracle language ("erase", "melt away", "overnight") reads as the loud category. Prefer "softer", "smoother", "noticeably".

**Where this meets performance ads.** The winners in `launched/REPORT.md` are direct-response UGC with an offer
(BOGO, money-back guarantee). The guide doesn't forbid an offer; it forbids *loudness*. So:
- Keep the offer and state it once, calmly, in brand colors. Don't flash it, shake it or repeat it.
- When a brief asks for something louder than this file allows, build what the brief asks for. Then flag the clash to
  the strategist (Gabriel) in the hand-off note. Never silently tone a brief down.

## Imagery

The guide's mood is sophistication and warmth:
- Natural Utah landscapes: green valleys, soft hills.
- Artistic black-and-white photography: architecture, streets, people.
- High-contrast flash portraits: friends, events.
- Soft watercolor textures.
- Elegant product styling: linen, wood, stone, greenery, apothecary glass.

For ads this means:
- Lifestyle and b-roll lean natural and calm: morning light, a bathroom shelf, a nightstand ritual, friends at a table.
- Clutter, neon, glossy studio "beauty ad" sets and cartoonish AI looks are off-brand. They also break REALISM, which wins every time.
- B&W or flash-style moments are on-brand as accents, such as a memory or a friends-at-an-event beat.
- The product is always the real bottle, at true size (L1), with the label readable.

## Colors

| Name | HEX | RGB | ASS/ffmpeg (`&HAABBGGRR`) | Use |
|---|---|---|---|---|
| Dark Green | `#2C332C` | 44, 51, 44 | `&H002C332C` | Main brand color: caption boxes, end cards, offer card |
| Cream | `#EFEBE5` | 239, 235, 229 | `&H00E5EBEF` | Text on dark green; light backgrounds |
| Black | `#211F20` | 33, 31, 32 | `&H00201F21` | Text on cream (instead of pure #000) |
| Light Green | `#A4A387` | 164, 163, 135 | `&H0087A3A4` | Accents: underlines, dividers, small tags |

Pairings that come straight from the guide:
- Cream on Dark Green: the default for caption boxes and end cards.
- Black on Cream: the light alternative.
- Cream on a landscape photo: hang tags, end-card backgrounds.

Avoid pure white boxes, pure black text, saturated reds, yellows or neon, and any green other than these two.

## Typography

| Role | Brand font | Free stand-in until the licensed files are shared |
|---|---|---|
| Body, captions, UI text | ITC Franklin Gothic | Libre Franklin (OFL), Medium/SemiBold for captions |
| Headings, accents | Milky Regular (high-contrast display serif) | Playfair Display or Bodoni Moda |
| Script accent (one or two words only) | Chalice Regular (thin monoline script) | Sacramento |

- None of the three brand fonts is installed in the session yet. Ask for the font files and put them in `brand/fonts/`.
  Until then use the stand-ins and say so in the hand-off.
- Captions stay legible first: a Franklin-style sans with sentence case or modest caps, inside a cream-on-dark-green box.
- Keep the script font to a single word ("ritual", "tonight") on end cards. Never use it for captions.

## Logo

- The lockup is the H&S monogram above the "haven & spool" wordmark, always lowercase.
  - The H stands for haven, the & for connection and curation, the S for spool and craftsmanship.
- External use (ads count as external):
  - Cream lockup on Dark Green.
  - Black lockup on Cream.
  - Cream lockup on a landscape photo.
- The wordmark alone or the monogram alone is for internal and small uses.
- Never recolor it, stretch it, add effects or shadows, or put it on a busy frame.
- In ads, the logo belongs on the end card or offer card only, not watermarked through the video.
- We have no vector or PNG logo file yet; `brand/guide_p8.jpg` is reference only. Ask for the logo files before building an end card that needs it.

## Ad checklist (run before every export)

1. Copy: one main claim, sourced; no fake badges; urgency only if true and asked for.
2. Voice: calm, warm, friend-to-friend. Read it aloud; if it sounds like a late-night infomercial, rewrite it.
3. Graphics: caption, offer and end-card boxes use Dark Green and Cream (or Black on Cream), with no other greens and no pure white.
4. Fonts: Franklin Gothic (or Libre Franklin) for text; serif or script only as accents.
5. Logo: on the end card only, as a guide-approved lockup, undistorted.
6. Footage: REALISM and L1–L8 still apply. This file never overrides "looks like a real phone video".
7. Any clash between the brief and this file is written up in the hand-off note for the strategist.
