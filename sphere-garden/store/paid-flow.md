# Paid flow — from beacons payment to the buyer's own garden link (updated after audit)

## How it works now (locally tested)
1. Buyer fills the wizard → **Send my sphere garden** → the garden is built in seconds and the modal shows:
   **👁 View my garden preview →** (free to look at) + 🔒 "Your download link is locked" + gold **Pay $29 — unlock my garden link →** (opens beacons in a NEW tab) + **"✓ I've paid — unlock my download"** button.
2. Buyer pays on beacons (PayPal / card). Beacons **Success screen** sends them to the builder with the paid token:
   `https://www.berniusconsulting.com/sphere-garden/?paid=1&k=sg7f3k2`
   (the token is the page constant `PAID_TOKEN = "sg7f3k2"` in `index.html`).
3. That page writes the paid token to the browser (localStorage). Two ways to finish:
   - **Back in the ORIGINAL wizard tab** (photos still there): press **"✓ I've paid — unlock my download"** → the modal rebuilds and shows **⬇ Download my garden → open** + **📋 Copy my garden link**.
   - **Fresh page** (the tab opened from beacons): build right there — since the token is in the URL, no pay button appears; the download button is unlocked immediately.
4. `?paid=1` WITHOUT the `k` token does NOT unlock (audit fix). Free tier (Bestie Gift) needs no payment.

## Business Garden ($79)
No beacons product yet → the modal shows **✉️ Email my Business Garden order →** (mailto to stefan@berniusconsulting.com, prefilled with the order summary). Reply with a payment link (PayPal/beacons), then deliver the garden link by hand.

## What to set in beacons
- Success screen text (plain, no image):
  > Payment received — thank you! 🎄 Next step: go back to your garden tab and press "I've paid — unlock my download". (Fresh here? build your garden below.) → https://www.berniusconsulting.com/sphere-garden/?paid=1&k=sg7f3k2
- **Email receipt**: same line with the link.
- **Product files**: remove `store-personal-garden.jpg` (the cover is not the product) or replace with a one-page PDF carrying the link.
- **Product image** (ordering slot): `store/beacons-order-image.jpg`.

## Audit corrections already applied
- `?paid=1` alone no longer unlocks (secret `k` token + localStorage persistence + "I've paid — unlock" in the original tab).
- Photo file keys now use the same items[] index on both sides (photos no longer lost when a fact/decoration comes before a photo sphere).
- Photos are downscaled in the browser (max 1600 px JPG) before upload.
- Paid tiers keep ALL their selected spheres (the 5-ball cap removal); the free Bestie Gift keeps bestie + paw + 5 decorations.
- Removed DRAFT badge/footer/draft promises; instant-build copy; OG tags for the landing page; Esc/backdrop close for the modal; send button now says WHY it is disabled.
- Business tier: no more dead checkout (email-order handoff); feature text fixed; GBP hint honest; gift popup URL = real landing URL.

## Still required before public launch (not done)
1. **Hosting**: the builder/receiver (`garden-server.mjs` + `auto-build.mjs` + rubber3d engine files) runs only on this Mac (localhost:8298). Needs a VPS runner + https endpoint + nginx route for `/gardens/<slug>/`, and the landing page published on berniusconsulting.com.
2. **Secure unlocked link**: the preview/link is still a public URL once known; consider unguessable slugs (`crypto.randomBytes`), serving previews from a dedicated folder (never the repo root — localhost:8197 currently exposes the whole project incl. .env), and the `deliver` step (email the link after payment) once hosted.
3. **Upload hardening on the server**: body-size limit, extension whitelist (iPhone .heic/.jpeg!), video size limit, rate limiting, CORS origin whitelist, order ledger/backup outside .tmp, retention policy.
4. **Automatic backup email** via n8n Gmail watcher (beacons receipt → match order email → send garden link) — design in the earlier version of this doc / vault note.
