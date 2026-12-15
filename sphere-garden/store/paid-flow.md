# Sphere Garden — paid flow (updated 2026-12-15)

1. Buyer builds a Personal ($29) or Business ($79) garden on the landing page.
2. The server builds it **locked**: the garden shows a "PREVIEW — this garden unlocks after payment" ribbon.
3. Buyer pays on Beacons (PayPal / card) with the **same email** as on the order form.
4. The Beacons receipt reaches the Sphere Garden email watcher. The watcher finds the garden by email + tier and tells the server to unlock it.
5. The server rebuilds the **same link** without the ribbon. The landing tab (it checks every 10 s) then shows "⬇ Download my garden" + "📋 Copy my garden link". The buyer also gets the link by email.
6. No match (different email at checkout) → Stefan gets a warning email and unlocks by hand.

Free Bestie Gift: no payment, never locked.
Full technical notes: Sphere Garden HANDOVER.md (not public).
