# Haven & Spool: the 90 live Meta creatives

Built 17 Dec 2026 from six watcher reports (`swarm/out/live_1..6.md`). They used 90 unique videos pulled from the Meta Ad
Library on 10–12 Dec 2026. Each video was transcribed locally and its contact sheet was read. I re-checked 10 claims on
the sheets myself (2192493587965556, 1828330881518881, 2140455179912388, 1101026589601904, 29633507262908244,
2485536435287574, 1625834872627475, 2169620223634542, 1768079537607093, 1419859436947393 plus the #97 reference).
They hold up.

How to read this:
- **Signal** comes from Meta. ACTIVE means it was running on 12 Dec; otherwise you get the run dates. **n_ads** is the number of ads
  that use the creative: more than 1 means someone scaled it. Some library IDs repeat ("2 ids") without being scaled.
- **Brief** means the Hyperscale brief it most likely came from, with match confidence. Spend and ROAS come from `briefs_table.tsv`
  (up to 8 Dec). A low-confidence match is a guess from date, format and editor. Treat it as one.
- **UGC?** has five values. *Real* = real creator footage. *Real+AI* = a mix. *AI-UGC* = AI built to look like a phone
  video. *AI char* = a staged AI character. *No* = cartoon, 3D or designed.
- Meta's ad copy is often shared across different videos. Judge each ad by its video, never by its copy.
- Where I changed a watcher's brief match, the entry says so.

## Summary

| group | count | what is in it |
|---|---|---|
| A. Active and scaled (n_ads 2+, or 3 library ids) | 14 | 10 of 14 show a real or real-looking person using the roll-on on their own body. The exceptions are the fully-AI #160 listicle, the AI Amish healer (#407), the hands-only pantyliner loop and the café story (the product is never shown). |
| B. Active, 1 ad | 22 | Mostly real creators and VO mashups. Also two cartoon or AI-drama tests that are still young. |
| C. Stopped after 3+ weeks | 10 | Former workhorses: the "Laura" update, #78 Day 1–4, "we lied", #76 POV timeline. |
| D. Stopped in under 3 weeks | 44 | All 6 cartoons or 3D bodies, both soap operas, the whiteboard, glossy AI presenters, and music-only face montages. |

Two inferences change the brief table:
- **1828330881518881 is #97, not #107.** Its set and script match #97's reference: black beanie, cardigan, beige
  curtains, lamp, "update on my mole journey and on my skin tag journey". It also started on #97's launch day (16 Oct).
- **2920592258326969 is very likely #108**, a $53.2k winner. Its opening line and caption match #108's reference word
  for word ("I could just kiss you" / "i would bathe in castor oil if i could"). The watcher's #369 match was low.
- 1101026589601904 is the #106/#107 creative (a $127k pair). It is a shot-for-shot copy of the @laurelsontiktok GRWM reel
  with a different woman. The same reel later became #325's reference. The watcher had matched it to #2 (medium-low).

## Catalogue table

| # | id | brief (conf.) | brief cat · spend / ROAS | format | UGC? | len | signal |
|---|---|---|---|---|---|---|---|
| **A** | | | | | | | |
| 1 | 2169620223634542 | #199 (med; alt #159) | winner $4.7k / 1.02 | VO + many-women mashup, embarrassment story, skin tags | Real+AI | 42 s | ACTIVE since 13 Nov, **9 ads** |
| 2 | 1101026589601904 | #106/#107 (med, my inference) | winners $65.5k / 1.19 + $61.7k / 1.08 | GRWM, satin turban, own VO, no captions | Real-looking | 30 s | ACTIVE, **8 ads, 109 ids** |
| 3 | 2920592258326969 | #108 (med, my inference; watcher #369 low) | winner $53.2k / 1.20 | creator testimonial, propped phone, bedroom, "I could just kiss you" | Real-looking | 38 s | ACTIVE since 13 Nov, **8 ads** |
| 4 | 29633507262908244 | #165 (high) | winner $37.1k / 1.34 | practitioner demo on a model, 3 lymph spots + b-roll | AI char + real inserts | 55 s | ACTIVE since 22 Oct, **8 ads** |
| 5 | 2140455179912388 | #160 (high) | winner $20.0k / 1.24 | AI avatar + AI b-roll, "Do not buy" #No.1–5 list | No (AI) | 85 s | ACTIVE since 28 Oct, **7 ads** |
| 6 | 2192493587965556 | #120 (med-high) | winner $5.0k / 1.29 | one creator in towel + shower cap, bathroom, own voice, no captions | Real-looking | 50 s | ACTIVE since 24 Oct, **7 ads** |
| 7 | 1167021295669418 | #349 (high) | scaling $22.1k / 0.92 | VO + AI-UGC b-roll, clinics vs us | AI-UGC | 75 s | ACTIVE since 23 Nov, **6 ads** |
| 8 | 1101658079222571 | #2 (high) | winner $18.5k / 1.27 | founder VO + real UGC / store b-roll, "why we started" | Real | 52 s | ACTIVE since 24 Sep, **5 ads** |
| 9 | 1141234008819927 | #400 (med) | winner $4.9k / 1.18 | VO + mashup, "skin tags make her look older" | Real+AI | 50 s | ACTIVE since 18 Nov, **5 ads** |
| 10 | 1182607924454293 | #407 (high) | scaling $34.5k / 0.94 | AI Amish healer at farmhouse table + pop-ups | AI char | 3:05 | ACTIVE since 23 Nov, **5 ads** |
| 11 | 27978371848503324 | #221 (high) | winner $5.3k / 1.37 | real mashup + calm VO, "3 reasons to refill" | Real | 70 s | ACTIVE since 26 Oct, **3 ads** |
| 12 | 1677901877084816 | #81 (high) | scaling $1.8k / 0.96 | outdoor café one-take story, product never shown | Real | 3:04 | ACTIVE since 22 Oct, 3 ids |
| 13 | 1092743903564226 | #246 (high) | scaling $4.4k / 1.18 | hands-only pantyliner, text + music | Real (hands) | 10 s | ACTIVE since 28 Oct, **2 ads** |
| 14 | 1785029012539980 | #224 (med; alt #221) | scaling $9.3k / 1.09 | text + real creator b-roll, "3 habits" | Real | 41 s | ACTIVE since 26 Oct, **2 ads** |
| **B** | | | | | | | |
| 15 | 1508968507944792 | #2 or #58 (low) | — | real belly-pack hook + stock/AI mashup + VO, plastic drums | Real+AI | 70 s | ACTIVE since 30 Sep |
| 16 | 2485536435287574 | Sep cohort, maybe #9 (low) | — | real selfie, "castor oil is a scam" comment reply | Real | 29 s | ACTIVE since 30 Sep |
| 17 | 1125796100335403 | #95 (med-high) | winner $6.9k / 1.22 | real "Laura" 5-min comment reply, bottle composited | Real (bottle swapped) | 5:01 | ACTIVE since 27 Nov, 2 ids |
| 18 | 1651577413017731 | #260 (med) | scaling $1.9k / 1.57 | wake-up before/after + 3-spot demo, text + music | Real (mostly) | 38 s | ACTIVE since 29 Oct |
| 19 | 1754280505678005 | #199 (low) | winner $4.7k / 1.02 | UGC/AI mashup + brisk VO, skin tags | Real+AI | 41 s | ACTIVE since 22 Oct |
| 20 | 4574426302796340 | #302 (low-med) | scaling $726 / 0.74 | man, propped phone, one take, lymph, refill bottle + gloves | Real | 46 s | ACTIVE since 11 Nov |
| 21 | 1757247405376876 | #126 (low-med) | scaling $804 / 0.71 | shirtless man outdoors + borrowed herbalist audio | Real (remake) | 58 s | ACTIVE since 29 Oct |
| 22 | 1856825282320080 | #400 or #442 (low) | — | "Warning" numbered list, comic VO + mashup + Pixar inserts | Real+AI | 55 s | ACTIVE since 23 Nov, 2 ids |
| 23 | 1578231047393188 | #234 (med-low; alt #120) | scaling $427 / 0.82 | real creator, satin PJs, "4 spots" + mess demo | Real | 44 s | ACTIVE since 26 Oct |
| 24 | 1382885147112400 | #368 (med-low) | testing $0.66 | educator at apothecary table, "how little you need" | Real-looking (brief says AI) | 104 s | ACTIVE since 3 Dec |
| 25 | 1677052400633102 | #279 (med) | loser $131 / 0.25 (data conflict) | borrowed lecture audio over POV UGC rolling clips | Real | 40 s | ACTIVE since 11 Nov |
| 26 | 1695296575373025 | none (#421/#80 low) | — | Pixar friction story, calm VO | No | 80 s | ACTIVE since 28 Nov, 2 ids |
| 27 | 1768079537607093 | #316 (high) | winner $19.5k / 1.07 | man at office desk ranks methods 1–10 | AI-UGC | 85 s | ACTIVE since 26 Nov |
| 28 | 1154446253817318 | #89 (med-high; alt #87) | testing $82 / 1.55 | young AI woman, multi-use, golden light | AI-UGC | 64 s | ACTIVE since 22 Oct |
| 29 | 1625834872627475 | #128 (low) | — | one-take selfie, "no wrinkles", product never shown | Real | 33 s | ACTIVE since 28 Oct |
| 30 | 1801489097801472 | #297 (high) | testing $24 | realistic AI cinematic drama, belly wrap | No (AI) | 7:38 | ACTIVE since 3 Dec, 2 ids |
| 31 | 2122679508454530 | #242 (high) | winner $4.0k / 1.00 | "Other products" vs ours day count, eyelid tag, music | Real-looking | 13 s | ACTIVE since 8 Nov |
| 32 | 2402105303860997 | #442 (med) | scaling $442 / 1.16 | VO + mashup, tags where skin rubs | Real+AI | 45 s | ACTIVE since 19 Nov, 2 ids |
| 33 | 1088078264030386 | #181 (high) | winner $8.9k / 1.28 | offer hands + AI women + 3D skin, "When I dropped the price" | Real+AI | 57 s | ACTIVE since 28 Oct |
| 34 | 1488184769828110 | none (#256 is a later version) | — | VO + b-roll, "plastic drums before bottling" | Real+AI | 53 s | ACTIVE since 26 Oct, 2 ids |
| 35 | 1806836587089117 | #419 (high) | winner $1.1k / 1.28 | #316 face with S–F tier board | AI-UGC | 67 s | ACTIVE since 30 Nov |
| 36 | 2251736802430146 | none (low) | — | real creator comment reply, "plastic ball = fake" | Real | 67 s | ACTIVE since 27 Nov |
| **C** | | | | | | | |
| 37 | 1846747369826048 | #78 (high) | winner $3.7k / 1.21 | POV "down there" Day 1–4 timeline, music | AI-UGC | 17 s | 8 Oct–24 Nov, **12 ads** |
| 38 | 1828330881518881 | **#97** (med-high, my correction; watcher #107) | winner $10.0k / 1.10 | one-take "Laura" skin-tag update, younger AI face | AI face on real audio (inferred) | 62 s | 16 Oct–23 Nov, **7 ads** |
| 39 | 4467313056928736 | #76 (high) | scaling $888 / 1.60 | AI POV avatar + Week 1/3 timeline, VO | AI-UGC | 49 s | 8 Oct–23 Nov (46 d) |
| 40 | 1416434840048047 | #79 (high) | winner $1.3k / 1.17 | "Do not buy… because we lied" mashup | Real (mostly) | 53 s | 13 Oct–23 Nov (41 d) |
| 41 | 2889784274710361 | #79 (high) | winner $1.3k / 1.17 | "We want to publicly apologize… we lied" mashup | Real (mostly) | 55 s | 13 Oct–23 Nov (6 wk) |
| 42 | 1460904549242107 | #77 (med; alt #83) | testing $69 / 1.32 | comment-reply AI avatar + b-roll | AI-UGC | 53 s | 8 Oct–15 Nov (38 d) |
| 43 | 1760371331853094 | #83 (low-med) | scaling $451 / 1.20 | VO sister story mashup, $29 vs $500 | Real+AI | 67 s | 8 Oct–18 Nov (6 wk) |
| 44 | 1475684257788676 | #80 (high) | scaling $612 / 0.73 | Pixar talking skin tag | No | 77 s | 29 Oct–23 Nov (25 d), 2 ids |
| 45 | 2102490130368217 | #9 (low) | scaling $2.7k / 0 | real "Laura" 4-min testimony | Real | 4:03 | 24 Sep–18 Oct (24 d) |
| 46 | 944050178465317 | #199 (low-med) | winner $4.7k / 1.02 | AI-UGC mashup, "cutting skin tags for two years" | AI-UGC | 80 s | 22 Oct–13 Nov (22 d) |
| **D** | | | | | | | |
| 47 | 1680529773483829 | #189 (med) | testing $111 / 1.37 | Pixar skin-tag character | No | 51 s | 13 Nov–2 Dec (19 d) |
| 48 | 1668575944908928 | #187 (high) | scaling $3.1k / 0.98 | VO + CG/AI b-roll vs freezing kits | No | 54 s | 13 Nov–2 Dec (19 d) |
| 49 | 1267584775506113 | Sep 30 cohort (low) | — | stock/AI opener + UGC, purity | Real+AI | 27 s | 30 Sep–18 Oct (18 d) |
| 50 | 1627035835883361 | Sep 30 cohort (low) | — | product b-roll + calm VO, "single ingredient" | Real | 24 s | 30 Sep–19 Oct (19 d) |
| 51 | 1679682550355836 | Sep 30 cohort (low) | — | scraped UGC mashup, hexane | Real | 54 s | 30 Sep–18 Oct (18 d) |
| 52 | 2475653112925274 | Sep 30 cohort (low) | — | store-shelf + fake chat, "organic labels lie" | Real+fake chat | 72 s | 30 Sep–19 Oct (19 d) |
| 53 | 1059037357201843 | #249 (med) | testing $20 | neck wrap ritual, question header, music | Real | 9 s | 18 Nov–4 Dec (16 d) |
| 54 | 1132534125852294 | #281 (high) | loser $119 / 0.58 | AI 3D see-through body, belly wrap | No | 78 s | 11–26 Nov (15 d) |
| 55 | 1419859436947393 | none (predates #182; became #178's reference) | — | real "Laura" comment reply | Real | 4:21 | 10–20 Oct (10 d) |
| 56 | 1080084195053333 | #158 (med) | scaling $350 / 1.84 | green-screen AI nurse + testimonials | No (AI) | 1:42 | 13–20 Nov (7 d) |
| 57 | 1519832529995412 | #408 (high) | scaling $1.9k / 1.16 | "Mama" + frozen patient, one take | AI char | 2:06 | 2–9 Dec (7 d) |
| 58 | 1135230186085490 | #469 (high) | scaling $1.3k / 0.97 | AI VO + AI b-roll, "Do not use… three problems" | No (AI) | 68 s | 2–9 Dec (7 d) |
| 59 | 1372606684843163 | none (Laura family, low) | — | real beanie update, kids behind her | Real | 62 s | 2–9 Dec, <100 impressions |
| 60 | 1693488522233829 | #283 (med) | loser $123 / 0.47 | Pixar bloat timeline | No | 2:38 | 2–9 Dec |
| 61 | 940797535667019 | #291 (high) | scaling $201 / — | silent selfie eye-bag before/after | Real-looking | 26 s | 2–10 Dec (8 d) |
| 62 | 2268401610687333 | #549 (high), Pod 5 | testing $40 / **2.82** | creator demo, lymphatic massage roll-on | Real | 25 s | 2–8 Dec (6 d) |
| 63 | 1674365141018073 | #157 (high) | winner $1.1k / 1.24 | AI bald man in polo, "$150 per skin tag" + macro days | AI-UGC | 36 s | 2–8 Dec (relaunch) |
| 64 | 2734393743640450 | #503 (high) | scaling $243 / 1.40 | AI Amish elder demo on tag-covered neck | AI char | 1:40 | 2–8 Dec (6 d) |
| 65 | 28515021934838785 | #155 (med) | testing $39 / 2.41 | real hook + AI b-roll, garbled AI label | Real+AI | 47 s | 2–8 Dec (6 d) |
| 66 | 1839588040619180 | #522 / #457 (med-high), Pod 5 | testing $43 / loser $53 | paper-collage mini-doc, "$90 jar" | No (AI) | 2:06 | 2–8 Dec (6 d) |
| 67 | 1682982676833256 | #78 (high) | winner $3.7k / 1.21 | POV Day 1–4 thigh tags (relaunch) | AI-UGC | 17 s | 2–7 Dec (5 d) |
| 68 | 1709155557462805 | #323 (high) | scaling $302 / 0.53 | Pixar family drama | No | 8:20 | 2–7 Dec (5 d) |
| 69 | 4629467367332707 | #458 (high), Pod 5 | scaling $240 / 0.50 | "Wait… did you get Botox?" 50+ montage, music | Real-looking | 29 s | 2–6 Dec (4 d) |
| 70 | 4098636270431690 | #489 (high), Pod 5 | turned off | "62. No makeup. No filler." 10 s | Real-looking | 10 s | 2–5 Dec |
| 71 | 1444160451136158 | #371 (med-high) | testing | AI-heavy mashup, "Botox in a bottle" | Mostly AI | 2:04 | 2–5 Dec |
| 72 | 1127775576729631 | #474 (high), Pod 5 | testing | "Age 60 → 64" montage, music | Real-looking | 30 s | 2–4 Dec |
| 73 | 2357923554995136 | #245 (med-high) | testing $51 / 1.13 | AI "TCM master" | AI char | 74 s | 2–4 Dec |
| 74 | 860983113774699 | #285 (high) | scaling $269 / 0.53 | Pixar revenge story | No | 6:00 | 2–4 Dec |
| 75 | 2267859517123646 | #318 (med) | testing $6 | AI influencer + 3D gut | No (AI) | 3:02 | 18 h |
| 76 | 3340672692785888 | #454 (high) | turned off $179 / 0.20 | young AI man, brows | AI-UGC | 68 s | 19 h |
| 77 | 2646145315898815 | #586 (high) | scaling $1.6k / 0.64 | green-screen reaction + AI psoriasis story | No (AI) | 4:17 | 7–8 Dec |
| 78 | 1612862760644009 | #505 (high) | testing $15 | AI podcast "founder" remake of #2 | No (AI) | 57 s | 3–8 Dec (5 d) |
| 79 | 2531199777403615 | #350 (high) | turned off | brand PSA "spot a fake", brand-colour captions | Real+AI | 53 s | 28 Nov–3 Dec |
| 80 | 1472184354572147 | #511 (high) | turned off | 2D cartoon talking tags | No | 99 s | 30 Nov–4 Dec |
| 81 | 1175793454878360 | #421 (high) | testing $12 | 3D see-through skeleton woman | No | 60 s | 23 Nov–2 Dec (9 d) |
| 82 | 2059938658054046 | #406 (high) | scaling $3.8k / 0.94 | whiteboard "biomed professor" | No | 3:34 | 23 Nov–2 Dec |
| 83 | 2534459467048814 | #315 (med) | testing $71 / 1.43 | real "testing the trend" belly-button diary | Real (label pasted) | 50 s | 24–28 Nov |
| 84 | 4235254173438546 | #315 (med) | testing $71 / 1.43 | overhead belly-button POV, music | AI-ish | 11 s | 23–27 Nov (4 d) |
| 85 | 1302963008640582 | #316 (high) | winner $19.5k / 1.07 | #316 man, "neck or under your arms" hook variant | AI-UGC | 89 s | 17–19 Nov (2 d) |
| 86 | 2399081457561538 | #178 (med) | testing $0.70 | "Laura" comment reply re-cast on a new face | AI/face swap (inferred) | 4:21 | 13–16 Nov (3 d) |
| 87 | 1711683430573100 | #341 (high) | winner $7.6k / **1.57** | hand + 3 bottles, "final warning / ENDS TODAY" | Real (hands) | 30 s | 14–15 Nov (11 h sale burst) |
| 88 | 1471160374940946 | #178 (med; alt #325) | testing $0.70 | "Hi Deb, this is the skin tag video" reply | Real (probably) | 103 s | 11–12 Nov (1 d) |
| 89 | 4096466983819008 | #105 or #88 (low) | testing | silent 12 s GRWM, 25-year-old | Real | 12 s | 21–29 Oct, <100 impressions |
| 90 | 928875216537700 | #3 (med) | turned off $112 | AI "5 things" listicle, parasites shock frame | No (AI) | 2:36 | 24–28 Sep (4 d) |

---

## A. Active and scaled

### 1. 2169620223634542: many-women mashup, embarrassment story (9 ads)
- **Hook:** "Be honest, do your skin tags embarrass you?" It opens on an extreme close-up of an eye ringed with small tags, then the same eye clear.
- **On screen:** about 15 women aged 35–60, 1–2 s each, in real bedrooms, bathrooms and couches. A man leans in to kiss a woman's neck and she
  flinches. Bold white caps, one keyword in yellow. One first-person female VO and no music bed. About 29 cuts in 42 s.
- **Product:** at 21 s ("A friend told me about Haven and Spool"), held to the lens, then rolled on the neck. The tag shrivels and lands in a palm.
- **Why it works:** it opens on intimacy shame rather than looks. Failed fixes, the "why", and day 10 / week 3 all land within 25 s.
  The BOGO is said once. **Weak spots:** a CG oil-drop poster, "nothing grows back", and the "I" gets a new face every second.

### 2. 1101026589601904: GRWM in a satin turban (8 ads, 109 library IDs)
- **Hook:** "I started using castor oil on my brows, lashes, deeper wrinkle lines, everywhere really." She is already rolling at 0.5 s.
- **On screen:** a woman of about 40, pink satin turban, black waffle robe, gold hoops, a grey bedroom with plants and a white door,
  soft daylight. Selfie close-ups, then propped medium shots. About 13 cuts in 30 s. No captions. Her own calm VO over soft music.
- **Product:** in hand from frame 0. Label to the lens at 20 s, rose-quartz ball to the lens at 23 s, gold cap at the end.
- **Why it works:** a calm ritual from a real-looking ordinary woman, with the product on skin from the first frame. It is the most scaled
  creative on the page. **Weak spots:** no problem on screen, a stacked quality list, and smeared label text in one close-up (the label was swapped in).

### 3. 2920592258326969: "I could just kiss you" creator (8 ads)
- **Hook:** "(Thank you to the girl who) turned me on to the roller ball castor oil… I could just kiss you." A small lowercase caption reads
  "i would bathe in castor oil if i could".
- **On screen:** a fit, tanned woman of 33–38 in an olive crop top and sweat shorts in a bedroom. Propped phone, then a close selfie. 2–3 jump
  cuts, fast excited talk, no music.
- **Product:** in hand from frame 1, rolling on her belly. Label to the lens at 4.6 s, cap off and refill shown, rolled under the eye at 16–22 s.
- **Why it works:** a genuine-fan energy and a tactile demo. It is the same script as #108's reference. **Weak spots:** "before they run out" urgency.

### 4. 29633507262908244: practitioner demo on a model, 3 lymph spots (8 ads)
- **Hook:** "Rub castor oil behind your ears and along your jawline." She rolls behind a seated model's ear in the first second.
- **On screen:** a woman of about 40 in a mauve cardigan in a treatment room with anatomy posters, diplomas and tall windows. Propped phone. She kneels
  to do a standing model's knees. Bold white caps with a yellow active word. Inserts at 28–43 s: a double-chin selfie, oily palms, an
  oily handprint on a pillow, rose quartz, 3D skin.
- **Product:** in hand from frame 1. The 100 ml bottle sits on the table the whole time. Ends on two roll-ons (BOGO) and a towel-turban user.
- **Why it works:** an instruction hook you can copy tonight, a demo on a second person, and the pillowcase handprint as the mess pain.
  It is #165, the account's best lymph brief. **Weak spots:** the presenter is AI per the brief, the "tightens blood flow" claim, and the big bottle as the hero.

### 5. 2140455179912388: "Do not buy Haven and Spool" AI listicle (7 ads)
- **Hook:** "Do not buy Haven and Spool until you hear why the company lied about it."
- **On screen:** an AI woman of about 25 at a café table, then lab, warehouse, 2D skin illustrations, an X-ray neck. Dark-green "#No. 1–5"
  header boxes and small white caption boxes. About 40 shots. AI female VO.
- **Product:** at 0.5 s on the table. The watcher saw a "10 mL / NEVER HEAT EXTRACTED" label in the 3.5 s close-up, which is an invented label.
- **Why it works:** the anti-hook names the brand, the numbered list holds viewers to No. 5, and "the lie" is the BOGO. **Weak spots:** fully AI, too
  young, a wrong label, stacked claims, and fake "back to full price" urgency. Structure is the thing to copy, not the look.

### 6. 2192493587965556: towel and shower cap, armpit lymph (7 ads)
- **Hook:** "To the girl who said to put castor oil on your armpits because you have lymph nodes in your armpits, baby I could kiss your face."
- **On screen:** a woman of about 30, sage shower cap, white towel, a bright bathroom with a bamboo shade, plants and a window. Arm up and
  rolling at 0.6 s. Selfie at arm's length, about 24 jump cuts in one take. No captions, no music.
- **Product:** in hand from frame 0. Roller and label to the lens at 7–12 s. Rolled on armpits, chest, knees and belly.
- **Why it works:** a native reply opener, mid-action from frame 0, a pretty but ordinary real bathroom, no polish. This is the best realism
  reference on the page. **Weak spots:** no captions for sound-off viewers, mumbled words, stacked claims.

### 7. 1167021295669418: "This skin tag remover is taking the world by storm!" (6 ads)
- **Hook:** that line, over a macro of a gloved hand rolling onto a neck tag at 1 s.
- **On screen:** AI-UGC clips of women 35–55 (pillow, phone call "Costs $200+", car, clinic), a "Skin Clinics 👎 vs Haven & Spool 👍" box,
  3D tag falling off, review cards, an unboxing of 6 bottles. Small white captions. A fast TikTok Shop VO.
- **Product:** named at 17 s, then rolled on tags.
- **Why it works:** the tag is in frame 0 and the clinic is a clear villain. **Weak spots:** loud, with 4 offer lines (buy 3 get 3, $24); ROAS under 1 on $22k.

### 8. 1101658079222571: founder VO, "why we started" (5 ads, live since 24 Sep)
- **Hook:** "This is why we started our own castor oil company, because every other option on the market was cutting corners."
- **On screen:** the bottle in a terracotta pot, real store shelves of other oils, plastic jugs, a woman sniffing a big bottle and grimacing,
  an unboxing at a kitchen counter. All handheld phone b-roll in natural light; nobody talks to camera. A dark-green title box with cream text.
- **Product:** frame 1. Unboxed at 8 s, rolled on forearm and belly.
- **Why it works:** one reason to believe, every claim shown, real people and places. The offer is said once ("Two bottles for the price of one
  today"). It is the closest live ad to BRAND.md. The AI remake of it (#505, row 78) died in 5 days.

### 9. 1141234008819927: "For the woman whose skin tags make her look older" (5 ads)
- **Hook:** "For the woman whose skin tags make her look older than she is, those aren't wrinkles." Frame 0 is an armpit tag by a lace bra edge.
- **On screen:** about 15 women aged 40–60, one clip each, in their own homes. Small white boxes with black lowercase text. A calm second-person VO.
- **Product:** at 10.6 s rolled on a neck. Held up at 25 s ("one roll does both").
- **Why it works:** an identity hook, tags reframed as ageing, and a future-pacing payoff (hair up, necklace flat, "a friend asks"). The calm
  offer is "Two for 29 right now. One for you, one for the friend who keeps asking." **Weak spots:** an unsourced "chokes that vessel" line and a gory 3D render.

### 10. 1182607924454293: AI Amish healer (5 ads, $34.5k)
- **Hook:** "Skin tags can start coming off overnight." Header: "The secret Amish remedy to remove skin tags overnight".
- **On screen:** an AI woman of about 55 in a prayer cap and apron at a farmhouse table with herbs, a stone hearth and fields. A locked camera with about 25
  pop-up squares. A slow folksy voice ("folks", "Plain and simple", "Listen close").
- **Product:** roll-on in hand at about 35 s, named at 126 s, box on the table to the end.
- **Why it spends:** a strong identity versus "Big Pharma", concrete pains (sleeves, strapless, intimacy), a nightly how-to, then hexane vs
  cold-pressed. **Why ROAS is under 1:** 3 min long, "overnight" contradicts "a few weeks", a 60-day guarantee vs 30 elsewhere, and it is obviously staged.

### 11. 27978371848503324: "Three reasons to pour that old castor oil into this refillable roller" (3 ads)
- **Hook:** that line, over a studio pour from the refill bottle into the roller.
- **On screen:** about 20 real creators at 1–2 s each: a spa-headband "stop" hand, women 35–55 rolling cheeks and brows, a stained pillow, a satin bonnet.
  Small white boxes with a tick and an X on "glass, not plastic". A warm friend-tone VO.
- **Product:** from frame 0. Proof by demo: upside down and nothing drips, the stone is cold, the ball pops off with a thumb.
- **Why it works:** the mess problem, real demo proof, soft results, and "buy one get one right now, so there's one for your sister too". This is the house template for refill and mess ads.

### 12. 1677901877084816: outdoor café story (3 ids)
- **Hook:** the overlay "You Can't Remove Skin Tags At Home Without Leaving Scars" over a neck with about 8 tags, then "Yeah, that's me. Both of them. Everybody in my comments asking what I used."
- **On screen:** a woman of about 35 at a New York café table, phone propped low, overcast daylight, passers-by. A few jump cuts in 3 min. White boxes, black text.
- **Product:** **never on screen**; named at 2:28.
- **Why it runs:** a before/after in second 1 and a very natural voice. **Why ROAS is 0.96:** 3 minutes long and no product shot.

### 13. 1092743903564226: pantyliner question (2 ads)
- **Hook (text):** "What would happen if you put Castor Oil in your pantyliner for 30 days?"
- **On screen:** hands only on a speckled counter. Fixed phone, 2 shots, music, a black-on-white TikTok box.
- **Product:** the roll-on lines oil on a liner. The 100 ml bottle is lifted at 8 s. The roll-on looks far too small (an L1 error).
- **Why it works:** a weird, specific curiosity question in a 10 s loop. The long ad copy does the selling.

### 14. 1785029012539980: "WELLNESS HABITS WITH CASTOR OIL THAT ARE WORTH THE HYPE" (2 ads)
- **Hook:** the header, over a smiling woman of about 45 with a shaggy bob in a bikini top on a cabana daybed, holding the roller and the wrap.
- **On screen:** "1. Over the liver / 2. The soles of my feet / 3. The neck pack". Brand b-roll includes rose quartz over grass and an upside-down no-drip demo.
  Music only. Story lines in small white text ("I quit castor oil twice. It wasn't the oil. It was the bottle").
- **Why it works:** a happy real non-model, a numbered list, and one objection (mess) answered. **Weak spots:** no problem shown, and liver and thyroid wording.

## B. Active, 1 ad

### 15. 1508968507944792: "Nobody warned you…" (live since 30 Sep)
- **Hook:** "Nobody warned you castor oil packs could regulate your cycle until you learned the oil sat in plastic drums for six months before it hit the bottle."
- **On screen:** a real woman of about 28 in a Red Sox tee unwraps a belly pack in a bathroom doorway, looking annoyed. Then a real shocked phone reaction,
  then a mashup of real women with packs plus stock drums and an AI "phthalates" molecule. Word-by-word caps.
- **Product:** at 37 s, rolled on the belly ("30 seconds, no cloth, no mess").
- **Why it runs:** an awkward real body moment in second 1 and a hidden-process fear. **Risk:** cycle and thyroid claims, and a fake competitor label.

### 16. 2485536435287574: "castor oil is a scam" reply (live since 30 Sep)
- **Hook:** "If castor oil doesn't work, then explain to me why my skin looks like this now." Reply sticker: "Castor oil is a scam, it does absolutely nothing for skin".
- **On screen:** a real woman of about 38 in a black tee and a beige shirt-jacket, rolling on her lips at 0.5 s. Handheld selfie, then hydrangeas outside, a lamp-lit side
  table. Bold white captions. Navy nails. Her own relaxed voice.
- **Product:** from 0 s. Label macros show "1.7 fl oz / 50ml", "USDA organic", and a red circle on "Cold-pressed" (I checked this on the sheet).
- **Why it works:** the objection is the hook, her face is the proof, the label is readable, and the one offer is a 30-day money-back. This is the cleanest house look that keeps running.

### 17. 1125796100335403: "Laura", nightmares comment (5 min)
- **Hook:** "Hi, good morning. I am so happy to see this comment. This is absolutely related to castor oil and… liver function."
- **On screen:** the real 51-year-old practitioner: green beanie, tortoiseshell glasses, nose ring, a royal-blue wall, lamp light. One take, 0 cuts. Only the reply sticker on screen.
- **Product:** our roll-on held to the lens again and again. It looks composited (sharper than her hand), because the original showed a competitor's bottle.
- **Why it runs:** a weird specific comment, a credible unpolished practitioner, and watch time as proof. **Risk:** liver claims, the brand never spoken, and
  a real creator's footage and identity carrying our product.

### 18. 1651577413017731: "how i used to wake up" (best ROAS match here, #260 1.57)
- **Hook (text):** "how i used to wake up (proof that wellness habits work)". A real woman of about 40 lies puffy in bed in cool light, then is in a sunlit car: "how i wake up now".
- **On screen:** a numbered how-to: "1. Behind the ears. Down the jawline. / 2. Inside the elbows. / 3. Behind the knees." Then "Lymph has no pump. It moves when you move. Or when you roll it." Music only.
- **Product:** from 4.6 s. "A roller. Real rose quartz. It stays cold."
- **Why it works:** a relatable before/after in 3 s, a saveable how-to, and calm captions. **Weak spot:** the demo model looks like a fitness shoot.

### 19. 1754280505678005: "you don't want them gone that bad"
- **Hook:** "If you have skin tags and you haven't tried castor oil yet, you don't want them gone that bad." It opens on CG tweezers, then a turban woman holding the bottle to the lens, then a dried tag in a palm by 3 s.
- **Why it runs:** problem, product and result in 3.5 s, and day 5 / day 10 / day 14. **Weak spots:** a cartoon-blue AI opener, frantic pace (about 1 s per shot), and an unsourced "rancid" foil.

### 20. 4574426302796340: man doing 3 spots in his bathroom
- **Hook:** "This is what I do every night so I do not wake up with sinus issues or pain. Do this tonight." Header typo: "DO THIS EVERYTHING! = NO PAIN".
- **On screen:** a fit man of about 30 with locs, a cap and black nitrile gloves, a propped phone, one take.
- **Product:** the 100 ml bottle only; he pours into gloved hands. The roll-on never appears and the brand is never said.
- **Lesson:** a pattern-break presenter, but it sells mess, the opposite of our pitch. ROAS 0.74 if the match is right.

### 21. 1757247405376876: shirtless man + borrowed herbalist audio
- **Hook:** "Castor oil can be applied to the chest if there's a condition of scarring in the chest." Header "Use Castor Oil daily & this happens 😱".
- **Lesson:** a creator remake with a leftover "Comment homemade" sticker, oil poured by hand, and disease claims (IBS, fibroids, kidney stones). ROAS 0.71. The same reference won when the team moved it to skin tags (#244, 1.29; see REFERENCES.md).

### 22. 1856825282320080: "Warning, this skin tag roller will ruin your favorite excuse to wear your hair down."
- **On screen:** a woman of about 55 rolls her neck in a salon chair. A busy mashup with Pixar "dead clippers" inserts. A sarcastic comic VO ("Thanks, Linda").
- **Why it runs:** humour in a reverse-psychology list, "$700 derm appointment cancelled", and "It's two for 29, so you can annoy your sister too." **Weak spots:** the cartoon inserts and emoji captions.

### 23. 1578231047393188: "To the woman in my comments who told me to roll castor oil behind my knees, I owe you one."
- **On screen:** a slim woman in a cream satin cami set in a laundry room, then a bedroom. Propped full-body with close b-roll (armpit, knee, elbow, jaw,
  oily-hands "crime scene" pillowcase, an upside-down no-drip demo). Grey-box captions. Her own voice.
- **Why it runs:** a gratitude reply, a "4 spots" list, the mess demo, and "I gave the second one to my sister". **Watch-out:** she says she is 54 and looks about 45.

### 24. 1382885147112400: educator, "how little you need"
- **Hook:** "Take some castor oil and I'm going to show you today how much to put on, because a lot of people don't realize… how little you need."
- **On screen:** a woman of about 50 in glasses and a pink scarf at an apothecary table. Locked tripod, word captions with italic-serif keywords.
- **Product:** the 100 ml bottle for 85 s. The roll-on only at 89 s ("more consistent and not apply too much").
- **Why it is useful:** zero claims, one tip, calm. It is the format to copy for a no-claims value ad, but bring the roll-on forward.

### 25. 1677052400633102: borrowed "she said it right" lecture audio
- **Hook:** "It penetrates deeper than any other oil and wherever it penetrates it can break up lumps, bumps, adhesions, congestion." It plays over top-down POV legs rolling a knee.
- **Risk:** a real public speaker's voice used without clear rights, plus bone-spur and kidney-stone claims and "sale ends today". The data conflicts: Meta shows it live, but the brief logs ROAS 0.25.

### 26. 1695296575373025: Pixar friction story
- **Hook:** "Cutting off a skin tag is worse than doing nothing. Here's why." A 3D woman snips at a tag with clippers.
- **Why it survives:** the calmest, most honest script on the page ("It's not a miracle. It's the step every other fix skipped."), one idea (friction), and "Two for 29". It is still a cartoon, the weakest type.

### 27. 1768079537607093: #316 ranking, main hook
- **Hook:** "Freezing kits, three, it burns, it blisters, and half the time it grows right back in the same spot." Header: "Rating skin tag removal methods on a scale of 1-10 (recommend the last one)".
- **On screen (checked):** a clean-cut man of about 40 in a light-blue button-up at an office desk with a city window and a cork board. Locked tripod, one take,
  a square photo pop-up for each item, the score in caps ("THREE.", "FOUR.", "NINE.").
- **Product:** held back to 43 s ("Castor oil, nine"), then the 3D root graphic and "BUY 1 GET 1 FREE / 30 NIGHTS OR IT'S FREE".
- **Why it works:** the open loop carries 43 s without the product, it ranks fairly (the dermatologist gets a 6), and the man is ordinary with a job identity. AI (Wan 3.0), but it passes.

### 28. 1154446253817318: young AI woman, "everything castor oil can do"
- **Hook:** "Castor oil very much transformed my skin, my hair, my body care…" Header "THIS IS EVERYTHING CASTOR OIL CAN DO FOR YOU...".
- **Lesson:** a woman of about 22 in golden sunbeam stripes, a dorm bedroom, mushy label text. The reviewer wrote "looked obviously AI". Low spend, never scaled.

### 29. 1625834872627475: "This is why I don't have any wrinkles on my face."
- **On screen (checked):** a South Asian woman of about 28 with a nose stud and a striped tee, oily bare skin, a handheld selfie in a lamp-lit living room. Tiny
  white TikTok captions at the top. About 6 jump cuts. **The product is never shown.**
- **Lesson:** pure authenticity can hold a 1-ad slot for 6+ weeks, but it relies entirely on the copy. It also shows a younger creator can run when nothing is staged.

### 30. 1801489097801472: realistic AI drama (7:38)
- **Hook:** "Brittany!" / "Hey pretty girl." at a daycare lobby. Built as realistic AI, not cartoon. The product arrives at 200 s. New (3 Dec), not judged. The soap-opera family has never won (see REFERENCES.md).

### 31. 2122679508454530: "Other products…" vs ours, eyelid tag (13 s)
- **Hook (text):** "Other products... 👀 / Day 1", over a freckled eyelid tag dabbed with a white pen, then "Day 5" scab and "Day 15" red mark.
- **On screen:** a woman of about 48, blonde bob, no makeup, car selfie with the seatbelt on. Rolls the roll-on on her eyelid at 5.9 s and holds up the fallen tag at 12.3 s, laughing. Music only.
- **Why it works:** the problem on a scary spot in frame 1, a dead-simple comparison, and an ordinary 45+ face. **Weak spot:** "disappeared by day 5" is too fast and unsourced.

### 32. 2402105303860997: "This skin tag remover is the reason skin tag clinics are getting quiet."
- **On screen:** an older Asian woman rolls the roll-on up a neck covered in tags (AI, too even). A husband with reading glasses tweezes his wife's tags.
  The same VO family and 3D stalk render as row 9.
- **Close:** "It's two for 29 right now. One for your neck, one for everywhere else." **Weak spot:** a walking-bottle cartoon end card.

### 33. 1088078264030386: "When I dropped the price, you didn't buy it." (7 weeks)
- **On screen:** POV older hands with two gold-cap roll-ons over marble under a fixed "50% OFF + A FREE BOTTLE" banner. Then AI women of 55–65 in satin pyjamas
  at a vanity, 3D "sits on top vs soaks in" skin tiles, and plastic drums. Caps captions with one red word.
- **Why it works:** the offer is the hook, framed as reverse psychology. This is #181, the account's offer winner. **Brand clash:** red banners and "keeps selling out".

### 34. 1488184769828110: "The most dangerous part of castor oil happens before it's bottled." (7 weeks)
- **On screen:** an older hand with a generic white roll-on under a red header, a gloved hand draining a dirty blue drum, a factory line. Our roll-on appears at 32 s.
- **Why it runs:** a fear about something hidden, with gritty visual proof. It is the only purity hook still live.

### 35. 1806836587089117: S–F tier board
- **Hook:** "I'm gonna rank every way people try to get rid of skin tags. My favorite is the last one."
- **On screen:** the #316 face holds a rainbow tier board in a dark slat-wall studio and slaps cards on (ACV F, dermatologist A, patches D, clippers F, castor oil S). Caps captions.
- **Why it works:** an honest concession ("Dermatologist: A tier. It works, I'm not gonna pretend it doesn't") and a fair fight. Same face and voice as the top spender.

### 36. 2251736802430146: "plastic ball = fake" reply
- **Hook:** "Hi there, well today's the day for video replies about castor oil." The sticker covers her forehead: "…the oil is not thick and NO quartz roll on".
- **On screen:** a real woman of about 40 with a pixie cut, sunglasses on her head, nose ring and mala, in an old house with teal walls. Handheld and messy.
- **Product:** at 44 s she reads our label line by line. **Risk:** "I've worked for this company" (undisclosed affiliation) and a combative tone.

## C. Stopped after 3+ weeks

### 37. 1846747369826048: "POV: I fixed my "down there" skin tags without anyone ever knowing 🤫🍑" (12 ads, 7 weeks)
- A woman on a sofa looks at her inner thigh. A macro of thigh tags at 1.5 s, the roll-on pressed on at 3 s, then Day 1–4 macros and a dried tag in a palm. Music only, 17 s.
- **Why it worked:** a taboo private-area worry, the problem by 1.5 s, one promise. **Why it was retired:** AI faces change between shots, and "Day 4, gone" is too fast. Its 2 Dec relaunch (row 67) died in 5 days.

### 38. 1828330881518881: "Laura" skin-tag update, #97 remake (7 ads, 38 days)
- **Hook:** "All right, my name is Laura, I practice East Asian medicine… First of all, yes, all my skin tags are gone."
- **On screen (checked):** black beanie, cardigan, beige curtains, lamp light, one 62 s take, no captions. The set matches #97's reference exactly. The face looks
  about 35, younger than the real 51-year-old creator. Inferred: an AI face driven by the real audio.
- **Lesson:** this format scaled to 7 ads. But a claimed age of 51–52 on a 35-year-old face, and a real person's name and credential on a different face, are honesty and impersonation risks.

### 39. 4467313056928736: "POV, you finally found something that actually removes skin tags at home." (46 days)
- A low-angle selfie of a jaw with one neck tag. Her eyes widen at 2.5 s. Then a Week 1 / Week 3 timeline, a 2D cross-section, a tag in a palm. White boxes, yellow week labels.
- **Why it worked:** the result is promised in second 1 and the tag is visible from frame 1. AI-UGC that mostly passes (a reused robe avatar, an arm of identical tags).

### 40. 1416434840048047: "Do not buy Haven and Spool because we lied." (41 days)
- **And 41. 2889784274710361:** "We want to publicly apologize to everyone who bought Haven and Spool because we lied." (6 weeks). Both are #79.
- Mostly real UGC women 20–50, a tag visible at 0.5 s (a teen rolling tags on the back of her neck in a mirror). About 40 cuts. White boxes. A brand-voice VO.
- **Why they worked:** a pattern-break confession, every "lie" turns out to be a benefit, and the problem on many body sites. **Brand clash:** "losing money… hurry", "50,000 customers", buy 2 get 2.

### 42. 1460904549242107: "Does the Haven and Spool castor oil actually work on skin tags?" (38 days)
- An AI woman of about 40 in a grey beanie and glasses, a TikTok reply sticker, Week 1 / Week 3 in three outfits. The tags look like rows of beads.
- **Lesson:** a product-aware question as a reply works even when it is AI. It was replaced, not revived.

### 43. 1760371331853094: "If someone told me a $29 oil would remove skin tags that were going to cost me $500 to freeze off, I would have laughed." (6 weeks)
- A comic sister story over a mashup. Clickbait header "Viral Ancient Oil Fades Skin Tags In 11 Days 😱" and yellow Hormozi captions.
- **Keep:** the price-gap first line, "day 11 deodorant, no sting", and the honest safety lines ("Lots of skin tags, get your blood sugar checked. Anything changing colour or getting bigger is a doctor thing, not a roller thing.").
- **Drop:** the header and captions.

### 44. 1475684257788676: "I'm your skin tag, and here's how you actually get rid of me." (25 days)
- A Pixar talking tag with badges and a "Made in USA" seal. ROAS 0.73. Do not model this.

### 45. 2102490130368217: real "Laura" testimony (24 days, 4 min)
- Opens on a wide-eyed stare, then "Hi, my name is Laura. I practice East Asian medicine. I'm 51 years old." Black beanie, blue-grey wall. The product only appears at 51 s.
- **Lesson:** total authenticity, but 4 minutes and many unsourced claims (moles, fungus, warts). Brief #9 logs $2.7k at ROAS 0.

### 46. 944050178465317: "I was cutting skin tags off for two years. They always came back." (22 days)
- An AI-UGC mashup of about 15 women plus 3D inserts. A thread-tying opener. Day 5 / day 11 ("I literally checked the floor").
- **Keep:** the specific story. **Drop:** the gross opener and too many faces for one "I".

## D. Stopped in under 3 weeks

Short notes. The pattern: AI faces, cartoons, late product, no problem on screen, or music-only face montages.

- **47. 1680529773483829, #189 Pixar tag:** "Stop, I am your skin tag, never cut me off with clippers." A mirrored, upside-down bottle. 19 days.
- **48. 1668575944908928, #187:** "POV, my skin tags laughed at freezing kits until I tried this." A CG ice-crystal tag hook and an ad-read voice. 19 days, ROAS 0.98.
- **49. 1267584775506113:** "If you actually care what's in your castor oil, this is worth a look." A stock dropper and a model open it. On-brand copy, no problem, no real person in the hook. 18 days.
- **50. 1627035835883361:** "We don't do filler oils or mystery ingredients." The calmest ad on the page. No problem, no result, nothing stops the scroll. 19 days.
- **51. 1679682550355836:** "Most castor oils contain hexane, and it's completely defeating the purpose." Scraped clips that show **other brands' products**. Brand-green caption boxes didn't save it.
- **52. 2475653112925274:** "I used to think organic meant I didn't have to check anything else. I was wrong." A fake iMessage chat and named competitor bottles with a red X. Legal risk. 19 days.
- **53. 1059037357201843:** "WHAT WOULD HAPPEN IF YOU PUT CASTOR OIL ON YOUR NECK FOR 30 NIGHTS?" A big pour bottle and the wrap, never the roll-on, and no payoff. 16 days.
- **54. 1132534125852294, #281:** "14 nights in a castor oil pack, and this is what drains out." A glowing see-through AI body and a toilet shot. ROAS 0.58.
- **55. 1419859436947393:** "Hi, Anna, thanks for this question… my name is Laura, I practice East Asian medicine. I'm 51 years old…" (checked). The real creator: grey beanie, tortoiseshell
  glasses, black zip jacket, reply sticker, plain white subtitles. 4:21 long with blood-sugar, mole and wart claims. 10 days. Its exact opening was later remade as #178.
- **56. 1080084195053333, #158:** "Your dermatologist doesn't want you to know this about skin tag removal." A green-screen AI nurse of about 30 with a conspiracy tone. 7 days.
- **57. 1519832529995412, #408:** "Rub castor oil under your armpits before bed." An AI "Mama" with a patient frozen for 2 minutes, sells-out urgency, a 60-day guarantee. 7 days.
- **58. 1135230186085490, #469:** "Do not use haven and spool castor oil unless you're ready for these three problems." Golden AI faces, a new woman every shot. 7 days, ROAS 0.97.
- **59. 1372606684843163:** "Hi, my name is Flora… I practice East Asian medicine…" A real 50-year-old in a beanie with kids playing chess behind her. The most natural footage on the page, but no hook line and mole talk. Under 100 impressions.
- **60. 1693488522233829, #283:** "How fast does it take to drain the lymph sludge?" A Pixar bloat story with a voice that doesn't match the character. ROAS 0.47.
- **61. 940797535667019, #291:** "How I softened my wrinkles in 2 weeks." A real-looking 45-year-old with a before/after, but "2 weeks" in the hook vs "3 weeks later" in the after, and claim stacking. 8 days.
- **62. 2268401610687333, #549 (Pod 5):** "Wanna know how to apply castor oil for lymphatic massage without pouring it into your hands?" Unscrews the gold cap over a tub at 0 s. Real,
  calm, each feature said once. **ROAS 2.82 on $40, then paused.** It is worth relaunching with a result shot.
- **63. 1674365141018073, #157:** "My dermatologist wanted $150 per skin tag." An AI bald man of about 55 in a yellow polo, with a Day 1–6 macro. A good price-villain hook, but the 2 Dec relaunch died in 6 days.
- **64. 2734393743640450, #503:** "Did you know that if you roll cold-pressed castor oil directly onto your skin tags before bed, it can actually start shrinking overnight?" An AI Amish elder of about 85 rolls up a neck of bead-like tags. 6 days, though the brief logs ROAS 1.40 (budget likely moved to #407).
- **65. 28515021934838785, #155:** "The new at-home skin tag remover dermatologists don't want you to know." A real creator pushes the bottle into the lens, then AI b-roll with a **garbled AI label** ("WIII NNC CASSTY PAFEE"). 6 days.
- **66. 1839588040619180, #522/#457 (Pod 5):** "What's the oldest anti-aging secret in the world? I'll give you a hint. It doesn't come in a $90 jar." The most on-brand ad
  (serif, cream, AAD source), but an unaware history opener, the product at 45 s and an AI older woman. 6 days.
- **67. 1682982676833256, #78 relaunch:** the thigh-tag POV with new "I rolled castor oil on X every night for 30 days" copy. 5 days.
- **68. 1709155557462805, #323:** "My dad's sidepiece showed up to my parents' 40th anniversary party." Pixar, 8:20. 5 days.
- **69. 4629467367332707, #458 (Pod 5):** "Wait… did you get Botox?" Eight real-looking women aged 45–62, music only, quote captions on different faces. ROAS 0.50.
- **70. 4098636270431690, #489 (Pod 5):** "62. No makeup. No filler." A silver-haired woman who looks mid-40s and wears eye makeup, in golden sun. An honesty risk.
- **71. 1444160451136158, #371:** "This is Botox in a bottle, but I need to warn you about the side effects before you try it." Young AI faces for an anti-aging buyer, and a yellow "LIMITED TIME" card. 3 days.
- **72. 1127775576729631, #474 (Pod 5):** "Age:60 / 'I will never be able to get rid of these wrinkles...'" The "same woman" at 60 and 64 is two different women. 2 days.
- **73. 2357923554995136, #245:** "Roll castor oil behind your ears and along your jawline." An AI TCM elder, "ends tonight". 2 days. The stereotype is a brand risk.
- **74. 860983113774699, #285:** "My husband cheated on me with a model, so I became one at his agency at 51." Pixar, 6 min. 2 days.
- **75. 2267859517123646, #318:** "This is what's actually lining your intestines right now if you're bloated every single day." An endoscopy opener and a young AI influencer. 18 hours.
- **76. 3340672692785888, #454:** "Your eyebrows are the most important feature on your face as a man…" A model-pretty man of about 25, with the product at 31 s. 19 hours, ROAS 0.20.
- **77. 2646145315898815, #586:** "This woman cleared my psoriasis after 11 years of steroid creams. Just listen to what she said." An "EXPOSED HIDDEN TRUTH" header and the product at 2.5 min. ROAS 0.64.
- **78. 1612862760644009, #505:** the #2 script on an AI podcast host with glossy b-roll and a line that plays twice. Died in 5 days while the real #2 (row 8) is still live after 11 weeks. **This is the cleanest A/B on the page.**
- **79. 2531199777403615, #350:** "Copycats are stealing our name, our bottle, and even our ads." The only ad in **cream on dark-green captions**, and it died in 5 days. Showing look-alike bottles plants doubt.
- **80. 1472184354572147, #511:** "Ew! Ew! What is she pressing on us?" 2D talking tags. 4 days.
- **81. 1175793454878360, #421:** "This is what happens to a skin tag when she rolls castor oil on it every night." A 3D see-through skeleton. $12 in 9 days.
- **82. 2059938658054046, #406:** "So skin tag sufferers. You'll find this whiteboard left over from a class I taught earlier this week…" No face, and the product at 3 min. ROAS 0.94.
- **83. 2534459467048814, #315:** "TESTING THE CASTOR OIL TREND". A real 28-year-old diary with the refill bottle (pasted label) and stickers that irritated her skin. Wrong product, negative ending.
- **84. 4235254173438546, #315:** "I put Castor Oil in my belly button for 30 nights / Here's what happened!" An overhead AI-ish POV that never shows what happened. 4 days.
- **85. 1302963008640582, #316 alt hook:** "If you've got skin tags on your neck or under your arms, I'm gonna rank every way people try to get rid of them." Same body, weaker first line than row 27. 2 days.
- **86. 2399081457561538, #178:** "Hi, Anna, thanks for this question…" The real creator's script and name on a different face (mauve beanie). 3 days. An impersonation risk.
- **87. 1711683430573100, #341:** "This is your final warning to grab Haven and Spool at the lowest price ever." One hand, three bottles, hydrangeas, "50% OFF SALE 🚨 ENDS TODAY!". An 11-hour sale-day ID. The brief's ROAS of 1.57 is the best for its size.
- **88. 1471160374940946, #178:** "Hi Deb, okay, this is the skin tag video." A real-looking woman of about 52 with a crepey neck and a calm teacher voice, plus a good safety line.
  103 s, with the product at 52 s. 1 day.
- **89. 4096466983819008:** "put castor oil on your thyroid. put castor oil on your brows. put castor oil under your eyes." A 25-year-old in a spa headband. No delivery.
- **90. 928875216537700, #3:** "5 things that happen when you start rolling castor oil on your body every night. 1. You wake up with a flat stomach." Parasites drawn on abs and miracle claims. 4 days.

---

## What the 90 say, in one screen

1. **Real or real-looking people using the roll-on on their own body is what stays live.** Of the 14 scaled creatives, 10 have one. All 6
   cartoon or 3D-body ads, both soap operas, the whiteboard and every glossy AI presenter stopped within 3 weeks.
2. **The two exceptions show where the money is.** The fully AI #160 listicle (7 ads) and the AI Amish healer (5 ads, $34.5k) scale on
   **structure and character**, not looks. The healer sits at ROAS 0.94.
3. **Problem or product by 3 s**, or an explicit open loop (#316 "recommend the last one"). Ads that held the product past 45 s with no loop stopped.
4. **The cleanest A/B: real beats AI copy of the same script.** #2 is real and live for 11 weeks; #505 is an AI copy and lasted 5 days.
5. **Music-only face montages fail; music-only body proof works.** #458 and #474 died. #78, #242 and #260 ran on macro proof or a how-to.
6. **The 2 Dec batch:** 23 IDs started on 2–3 Dec. They were old creatives relaunched with new "I rolled castor oil on…" copy, plus new Pod 5 tests.
   21 were off within 8 days. New copy does not revive a tired or weak creative.
7. **Product errors appear even in scaled ads.** An invented "10 mL" label, a mirrored bottle, garbled AI labels, the 100 ml bottle or gloves instead of the
   roll-on, and a roll-on too small next to the refill.
8. **Offers and numbers contradict each other** across live ads: BOGO / buy 2 get 2 / buy 3 get 3 / 47% / 50% + free bottle / 2 for $29;
   30 nights vs 30 days vs 60 days; 43,000 vs 50,000 vs 56,200; 85% vs 90%.
