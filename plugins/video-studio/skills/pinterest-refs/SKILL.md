---
name: pinterest-refs
description: Bring real photos from Pinterest into a project as references - pins the person picks (any pin or pin.it link) or every pin on one of their own boards (official API) - logged as reference-only with the creator, then used to steer generations (light, pose, framing, setting, wardrobe, mood) or as an edit base for a new image that keeps the look but not the person or the photo. Use for "get images from Pinterest", "use this pin as a reference", "pull my mood board", "make something like these pins", "change this Pinterest photo", or when a character or scene needs real-world reference photos.
---

# Pinterest references

`vs pin` brings pins in; Hyperscale (or another generator) turns them into something new. A pin is someone
else's photo: it steers our picture, it never *is* our picture.

## 1. Bring pins in
```bash
vs pin add https://www.pinterest.com/pin/123.../ https://pin.it/AbCd --project <P>   # pins the person picked
vs pin boards                                                     # their boards (needs a token)
vs pin board "night routine refs" --project <P> --limit 60       # every pin on one of their boards
vs pin list --project <P>                                         # creator, title, link per ref
vs pin sheet --project <P> -o <P>/refs/pinterest/sheet.png        # look at them together
```
- Files land in `<P>/refs/pinterest/pin_<id>.jpg` (largest size Pinterest serves), with `index.json`, and every
  one goes in `<P>/assets/credits.json` as **reference only, not publishable**, with the creator and pin link.
- `pin add` uses Pinterest's public oEmbed: no account needed. `pin board(s)` uses the official API v5 with the
  person's token. In a cloud session: `request_credential` for host `api.pinterest.com` (Bearer); the proxy
  sends it. Elsewhere: `export PINTEREST_TOKEN=...` (a token from developers.pinterest.com with `boards:read`
  and `pins:read`). A 401 means no token yet.
- **No scraping.** Don't crawl Pinterest search or other people's boards, don't loop over pages with a browser,
  don't work around a login or bot check. For a theme, the person saves pins to a board and we pull the board.

## 2. Use them
| Goal | How | Check |
|---|---|---|
| A shot's look (light, framing, room, colour) | Describe what you see in the prompt; or pass the pin as a **style/scene** reference ("Image 3 is only for the lighting and the room; ignore the person") | the result shares the look, not the photo |
| A pose or gesture | Describe the pose in words; a pin as pose reference only, our character as identity | our character's face, not the pin's |
| Wardrobe, props, set dressing | Name the items; pin as reference for those objects | no logos or brand marks from the pin |
| "Change this photo" (new image from a pin) | Edit model (GPT Image 2.5 / Nano Banana edit) with the pin as the base, and change the person, the setting details, the text: a new picture inspired by it | not recognisably the original photo or person |
| A mood board for the team | `vs pin sheet`, send it, or put it on a Hyperscale Board | credits kept |

To send a pin to Hyperscale: `start_reference_upload` with the local file, then use the returned url in
`reference_image_urls` (GPT Image 2.5 takes up to 16) or as `image_url` for an edit model. Quote first.

## Rules
- **Never use a real person from a pin as a character**: no face, no likeness, no "same woman as Image 1" with a
  pin as Image 1. Our people come from `/phone-ugc` (an invented character) or someone with written consent.
- **Never ship a pin**: not as footage, a still, a background or a texture in an ad. It's a reference; the ad
  gets our own generated or licensed image.
- Don't reproduce a recognisable photo, artwork, brand, logo or product from a pin.
- Keep the credits file with the project. `vs credits` shows them; `publishable: false` marks every pin.
