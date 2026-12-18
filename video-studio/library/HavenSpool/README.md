# Haven & Spool library

Everything video-studio has learned about Haven & Spool's ads. Standalone: built only from Haven & Spool's own
Hyperscale briefs; no other brand's folder applies here.

For any UGC build, read `launched/UGC_PLAYBOOK.md` first: the ranked UGC formats, verbatim hooks, casting, rooms,
captions, product spec, proof beats and a one-page build checklist. It was built from the 90 live Meta creatives
(`launched/LIVE_ADS.md`) and the reference reels the briefs copied (`launched/REFERENCES.md`).

Start with:
1. `AD_PLAYBOOK.md`: product, offer, audience, angles, formats, hooks, mechanism, editing defaults.
2. `WINNING_ADS.md`: the winners and what to reuse from each (with the briefs' own evidence).
3. `DO_NOT_USE.md`: what reviewers keep sending back, ranked.
4. `LESSONS.md` / `lessons.json`: the same mistakes as checks (`vs lessons brief --brand HavenSpool`).
5. `BRAND.md`: the brand guardrails from the official brand guide: tone, the "no loud claims or urgency" rule,
   colors (Dark Green #2C332C, Cream #EFEBE5), fonts, logo use, and a pre-export checklist.
6. `REALISM.md` and `launched/REPORT.md`: how footage must look, and what the 441 launched ads taught us.

Generated from the briefs (`vs hyperscale learn`; don't edit by hand):
- `ads/briefs/<number>.json`: raw `get_brief` results (139 briefs)
- `ads/briefs_index.json`, `ads/CATALOGUE.md`, `ads/HOOK_BANK.md`, `ads/WINNER_SIGNALS.md`,
  `ads/REVIEW_NOTES.md`, `ads/EDITING_RULES.md`, `ads/STATS.md`

Refresh after new briefs launch: save their `get_brief` JSON into `ads/briefs/`, then
`vs hyperscale learn video-studio/library/HavenSpool/ads/briefs --brand "Haven & Spool"`, then update the three
hand-written files above.
