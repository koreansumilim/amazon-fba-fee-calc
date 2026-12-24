/* ==========================================================================
   FBALedger — Amazon FBA Fee & Profit Calculator (US · 2027 rate card)
   --------------------------------------------------------------------------
   Edit this file to change links; everything else lives in app.js POLICY.

   1) siteUrl — deploy URL (canonical · og:url)
   2) listingPull — our own product card (ListingPull Pro, $9.99, Gumroad)
   3) everbee — editor's tip affiliate inset under the fee table
      · rel="sponsored noopener" · 11px affiliate disclosure caption
   4) No shopping-network banners on English tools (per team policy — affiliate inset + own product only)
   ========================================================================== */

window.FBA_LEDGER_CONFIG = {
  siteName: 'FBALedger — Amazon FBA Fee & Profit Calculator',
  publisherName: 'FBALedger',
  updated: '2026-12-25',

  /* deploy URL */
  siteUrl: 'https://koreansumilim.github.io/amazon-fba-fee-calc/',

  /* our own product card */
  listingPull: {
    enabled: true,
    name: 'ListingPull Pro',
    url: 'https://standby76.gumroad.com/l/listingpull-pro',
    price: '$9.99'
  },

  /* affiliate editor's tip inset (EverBee — ecommerce/seller topic) */
  everbee: {
    enabled: true,
    url: 'https://www.everbee.io/?via=sumi',
    rel: 'sponsored noopener',
    disclosure: 'Affiliate link — we may earn a commission at no extra cost to you.'
  }
};
