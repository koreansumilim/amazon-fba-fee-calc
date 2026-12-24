# FBALedger — Amazon FBA Fee & Profit Calculator (US · 2027 rate card)

Free web tool. GitHub Pages `koreansumilim/amazon-fba-fee-calc` → https://koreansumilim.github.io/amazon-fba-fee-calc/

## Layout

- `index.html` — coral-peach · butter-cream · dusty-blue editorial 2-column layout + breakdown card. `<head>` has `google-site-verification`, OG/Twitter, JSON-LD (FAQPage 10 questions + WebApplication).
- `styles.css` — editorial ledger look (serif headings, tabular numerals, horizontal breakdown bars), mobile 390 / 320px safe.
- `app.js` — `window.FBALedger` engine. `POLICY` holds the 2027 rate card, referral fee schedule and 2027 unified storage rates.
- `config.js` — `window.FBA_LEDGER_CONFIG` (ListingPull Pro link, EverBee affiliate link + disclosure). No shopping-network banners.
- `a2hs.js` — byte-identical to `projects/shared/a2hs.js` (Add to Home Screen button). `favicon.svg`, `manifest.webmanifest`, `icons/`.
- `tests/verify.py` — local Playwright verification (86 checks) → `tests/report.json`.
- `previews/` — og.png (1200×630) and screenshots.
- `robots.txt`, `sitemap.xml` (lastmod 2026-12-25), `.nojekyll`.

## Rates (verified 2026-12-25)

- **Referral fee** — category rates: most 15% (min $0.30); tiered exceptions: Electronics Accessories 15% ≤ $100 → 8% above; Furniture 15% ≤ $200 → 10%; Compact Appliances 15% ≤ $300 → 8%; Jewelry 20% ≤ $250 → 5%; Watches 16% ≤ $1,500 → 3%; Clothing 5% ≤ $15 / 10% $15–$20 / 17% above; Beauty & Baby 8% ≤ $10 → 15%; Grocery 8% ≤ $15 → 15%; Consumer Electronics, Computers, Full-size Appliances 8%; Automotive & Business 12%; Tires 10%.
- **FBA fulfillment fee** — 2027 rate card (effective Jan 15, 2027, non-peak): small standard (8 weight bands) and large standard (12 bands + $0.08 per 4 oz above 3 lb) × price band (under $10 / $10–$50 / over $50), plus the 3.5% fuel & logistics surcharge. 2026 holiday peak card (Oct 15, 2026 – Jan 14, 2027) is also selectable; 2027 peak rates are not yet published.
- **2027 changes** — average fulfillment fee up $0.19/unit; referral fees unchanged; from Jan 15, 2027 Low-Price FBA under-$10 rates no longer apply to Automotive, Compact Appliances, Computers, Musical Instruments & AV Production, and Media.
- **Storage** — 2027 Unified Monthly Storage Fee (effective Feb 1, 2027): standard-size $0.78 (0–180 days) / $2.78 (181–270) / $6.68 (271–365) / $7.68 (366–455) / $8.68 (456+) per cu ft per month; +$1.62 Oct–Dec. Fee = (L×W×H ÷ 1,728) × rate × avg. months.
- **FBA vs FBM** — same referral fee and cost; FBA adds fulfillment + storage, FBM adds the user's shipping + packaging cost. Profit, margin, ROI compared before and after the same ACoS.
- **Break-even ACoS** = profit before ads ÷ sale price; **BEP ROAS** = 1 ÷ BEP ACoS.

## Monetization

| Slot | State | Placement |
| --- | --- | --- |
| ListingPull Pro ($9.99) card | enabled | bottom `#listingPullCard`, `https://standby76.gumroad.com/l/listingpull-pro` |
| EverBee editor's tip inset | enabled | below the fee reference table `#everbeeTip`, `rel="sponsored noopener"`, 11px affiliate disclosure |
| Shopping-network banners | none | — |

## Verify

```bash
python3 tests/verify.py   # 86/86
```
