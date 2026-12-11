# Selling Video Studio (for Nexa, not shipped to buyers)

This file is not in the release zip.

## 1. Set up the store product (once)

**Lemon Squeezy** (recommended: real per-machine activations)
1. Create the product.
2. Turn on **License keys** and set the activation limit to the seat count (for example 2 machines per licence).
3. Note the **product ID**.

**Gumroad**
1. Create the product and tick **Generate a unique license key per sale**.
2. Note the **product ID** shown under the licence key settings.

Write the settings to a file outside the repo, for example `~/nexa/vs-license.json`:

```json
{ "provider": "lemonsqueezy", "product_id": "123456", "store_url": "https://nexa.lemonsqueezy.com/buy/...", "max_uses": 0 }
```

For Gumroad, `max_uses` caps activations per key (0 means no cap).

## 2. Build the release

```bash
scripts/build_release.sh --license ~/nexa/vs-license.json --denylist ~/nexa/client-names.txt
```

This runs the release gate and writes `dist/video-studio-<version>.zip` with your licence settings inside. The
repository itself keeps licensing off, so development and tests never need a key. Upload the zip as the product's
file.

## 3. What buyers do

They follow `START HERE.md`:
1. Double-click the installer.
2. Paste the key from the receipt.
3. Open their agent.

Their agent tells them when setup needs a hand. Refunds and disabled keys stop working at the next online check (at
most 14 days later).

## Support cheatsheet

| Buyer says | Answer |
|---|---|
| "Too many machines" | Lemon Squeezy: deactivate an old instance in the dashboard, or they run `vs license deactivate` there. Gumroad: reset the use count. |
| "Tools didn't install" | Ask them to tell their agent "finish setting up Video Studio" (it runs `vs doctor`), or send `~/.cache/video-studio/setup-<version>.log`. |
| "Using Claude Code on the web / Codex cloud" | `vs cloud init` in their repo, plus the printed setup script and `VS_LICENSE_KEY` as a secret. |
| "macOS won't open the installer" | Right-click → Open → Open (the installer is unsigned). Signing and notarising the `.command` would remove this step. |
