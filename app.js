/* ==========================================================================
   FBALedger — Amazon FBA Fee & Profit Calculator (US · 2027 rate card)
   Pure browser calculation · no external requests · inputs sync to URL query
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.FBA_LEDGER_CONFIG || {};

  /* ------------------------------------------------------------------------
     RATE POLICY — verified 2026-12-25
     · Referral fees: Amazon US referral fee schedule (unchanged for 2027;
       lower 3D printer referral fee from Nov 5, 2026 — not modelled here)
     · FBA fulfillment: 2027 US FBA fulfillment fee changes (effective
       Jan 15, 2027, non-peak through Oct 14, 2027) and the 2026 holiday
       peak card (Oct 15, 2026 – Jan 14, 2027); standard-size, non-apparel,
       non-dangerous-goods. Rates exclude the 3.5% fuel & logistics surcharge.
     · Storage: 2027 Unified Monthly Storage Fee (effective Feb 1, 2027),
       standard-size, non-dangerous-goods, per cubic foot per month.
     ------------------------------------------------------------------------ */
  var POLICY = {
    asOf: '2027-01-15',
    verified: '2026-12-25',
    surchargeRate: 0.035,   /* fuel & logistics surcharge on fulfillment fee (since Apr 17, 2026) */
    minReferral: 0.30,      /* most categories: $0.30 minimum referral fee per unit */
    lowPriceExcluded: ['automotive', 'compact-appliances', 'computers', 'musical-instruments', 'media'],

    categories: {
      'home-kitchen': { label: 'Home & Kitchen', kind: 'flat', rate: 15 },
      'toys': { label: 'Toys & Games', kind: 'flat', rate: 15 },
      'sports': { label: 'Sports & Outdoors', kind: 'flat', rate: 15 },
      'tools': { label: 'Tools & Home Improvement', kind: 'flat', rate: 15 },
      'office': { label: 'Office Products', kind: 'flat', rate: 15 },
      'pet-supplies': { label: 'Pet Supplies', kind: 'flat', rate: 15 },
      'beauty': { label: 'Beauty, Health & Personal Care', kind: 'band', bands: [{ max: 10, rate: 8 }, { max: Infinity, rate: 15 }] },
      'baby': { label: 'Baby Products', kind: 'band', bands: [{ max: 10, rate: 8 }, { max: Infinity, rate: 15 }] },
      'grocery': { label: 'Grocery & Gourmet', kind: 'band', bands: [{ max: 15, rate: 8 }, { max: Infinity, rate: 15 }] },
      'clothing': { label: 'Clothing & Accessories', kind: 'band', bands: [{ max: 15, rate: 5 }, { max: 20, rate: 10 }, { max: Infinity, rate: 17 }] },
      'consumer-electronics': { label: 'Consumer Electronics', kind: 'flat', rate: 8 },
      'electronics-accessories': { label: 'Electronics Accessories', kind: 'marginal', tiers: [{ max: 100, rate: 15 }, { max: Infinity, rate: 8 }] },
      'computers': { label: 'Computers', kind: 'flat', rate: 8 },
      'furniture': { label: 'Furniture', kind: 'marginal', tiers: [{ max: 200, rate: 15 }, { max: Infinity, rate: 10 }] },
      'compact-appliances': { label: 'Appliances – Compact', kind: 'marginal', tiers: [{ max: 300, rate: 15 }, { max: Infinity, rate: 8 }] },
      'fullsize-appliances': { label: 'Appliances – Full-size', kind: 'flat', rate: 8 },
      'automotive': { label: 'Automotive & Powersports', kind: 'flat', rate: 12 },
      'business-industrial': { label: 'Business, Industrial & Scientific', kind: 'flat', rate: 12 },
      'musical-instruments': { label: 'Musical Instruments & AV Production', kind: 'flat', rate: 15 },
      'jewelry': { label: 'Jewelry', kind: 'marginal', tiers: [{ max: 250, rate: 20 }, { max: Infinity, rate: 5 }] },
      'watches': { label: 'Watches', kind: 'marginal', tiers: [{ max: 1500, rate: 16 }, { max: Infinity, rate: 3 }] },
      'tires': { label: 'Tires', kind: 'flat', rate: 10 },
      'media': { label: 'Media (Books, DVD, Music, Software, Video)', kind: 'flat', rate: 15 },
      'everything-else': { label: 'Everything Else', kind: 'flat', rate: 15 },
      'custom': { label: 'Custom percentage', kind: 'custom' }
    },

    fulfillment: {
      small: {
        bandLabels: ['2 oz or less', '2+ to 4 oz', '4+ to 6 oz', '6+ to 8 oz', '8+ to 10 oz', '10+ to 12 oz', '12+ to 14 oz', '14+ to 16 oz'],
        bandUpperOz: [2, 4, 6, 8, 10, 12, 14, 16],
        y2027: {
          under: [2.64, 2.72, 2.80, 2.83, 2.87, 2.92, 2.96, 2.99],
          mid:   [3.75, 3.78, 3.92, 3.97, 4.06, 4.16, 4.30, 4.32],
          over:  [4.31, 4.34, 4.47, 4.53, 4.62, 4.73, 4.85, 4.88]
        },
        peak2026: {
          under: [2.62, 2.68, 2.76, 2.86, 2.98, 3.03, 3.14, 3.17],
          mid:   [3.51, 3.61, 3.65, 3.74, 3.89, 3.99, 4.13, 4.18],
          over:  [3.77, 3.87, 3.91, 4.00, 4.15, 4.25, 4.39, 4.44]
        }
      },
      large: {
        bandLabels: ['4 oz or less', '4+ to 8 oz', '8+ to 12 oz', '12+ to 16 oz', '1+ to 1.25 lb', '1.25+ to 1.5 lb',
                     '1.5+ to 1.75 lb', '1.75+ to 2 lb', '2+ to 2.25 lb', '2.25+ to 2.5 lb', '2.5+ to 2.75 lb', '2.75+ to 3 lb'],
        bandUpperOz: [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48],
        maxOz: 320,
        y2027: {
          under: [2.91, 3.13, 3.38, 3.78, 4.22, 4.60, 4.75, 5.00, 5.10, 5.28, 5.44, 5.85],
          mid:   [3.79, 4.01, 4.26, 4.67, 5.19, 5.57, 5.72, 5.98, 6.08, 6.26, 6.42, 6.85],
          over:  [4.35, 4.57, 4.83, 5.23, 5.75, 6.14, 6.29, 6.54, 6.64, 6.83, 6.99, 7.41]
        },
        peak2026: {
          under: [3.15, 3.39, 3.66, 4.07, 4.52, 4.91, 5.07, 5.33, 5.47, 5.67, 5.84, 6.26],
          mid:   [3.97, 4.21, 4.48, 4.89, 5.34, 5.73, 5.89, 6.15, 6.29, 6.49, 6.66, 7.08],
          over:  [4.23, 4.47, 4.74, 5.15, 5.60, 5.99, 6.15, 6.41, 6.55, 6.75, 6.92, 7.34]
        },
        extraPer4oz: 0.08,
        base3lb: {
          y2027: { under: 6.15, mid: 7.16, over: 7.73 },
          peak2026: { under: 6.69, mid: 7.51, over: 7.77 }
        }
      }
    },

    storage: {
      ageLabels: ['0–180 days', '181–270 days', '271–365 days', '366–455 days', '456+ days'],
      standardOffPeak: [0.78, 2.78, 6.68, 7.68, 8.68],
      peakAddStandard: 1.62
    },

    dimLimits: {
      small: { max: 15, mid: 12, min: 0.75, maxOz: 16, name: 'Small standard', dims: '15 × 12 × 0.75 in' },
      large: { max: 18, mid: 14, min: 8, maxOz: 320, name: 'Large standard', dims: '18 × 14 × 8 in' }
    }
  };

  /* ---------- helpers ---------- */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function num(v, fb) {
    var n = parseFloat(String(v).replace(/,/g, ''));
    return isFinite(n) ? n : (fb || 0);
  }
  function clampNum(v, min, max, fb) {
    var n = num(v, fb);
    if (n < min) n = min;
    if (n > max) n = max;
    return n;
  }
  function round2(x) { return Math.round((x + Number.EPSILON) * 100) / 100; }
  function fmtUsd(n) {
    var v = Math.abs(round2(n)).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return (n < 0 ? '-$' : '$') + v;
  }
  function fmtPct(n, digits) {
    var d = digits === undefined ? 1 : digits;
    return (Math.round(n * Math.pow(10, d)) / Math.pow(10, d)).toFixed(d) + '%';
  }

  /* ---------- referral fee ---------- */
  function referralFor(category, price, customRate) {
    var cat = POLICY.categories[category] || POLICY.categories['home-kitchen'];
    var raw = 0, rateLabel = '';
    if (cat.kind === 'flat') {
      raw = price * cat.rate / 100;
      rateLabel = cat.rate + '%';
    } else if (cat.kind === 'band') {
      var chosen = cat.bands[cat.bands.length - 1];
      for (var i = 0; i < cat.bands.length; i++) {
        if (price <= cat.bands[i].max) { chosen = cat.bands[i]; break; }
      }
      raw = price * chosen.rate / 100;
      rateLabel = chosen.rate + '%';
    } else if (cat.kind === 'marginal') {
      var prev = 0, parts = [];
      for (var j = 0; j < cat.tiers.length; j++) {
        var tier = cat.tiers[j];
        var upper = Math.min(price, tier.max);
        var portion = Math.max(0, upper - prev);
        if (portion > 0) {
          raw += portion * tier.rate / 100;
          parts.push('$' + prev.toLocaleString('en-US') + (tier.max === Infinity ? '+' : '–$' + tier.max.toLocaleString('en-US')) + ' @ ' + tier.rate + '%');
        }
        prev = tier.max;
      }
      rateLabel = parts.join(' + ') || cat.tiers[0].rate + '%';
    } else {
      var r = clampNum(customRate, 0, 45, 15);
      raw = price * r / 100;
      rateLabel = r + '% custom';
    }
    var fee = cat.kind === 'custom' ? round2(raw) : Math.max(round2(raw), POLICY.minReferral);
    return { fee: fee, rateLabel: rateLabel, categoryLabel: cat.label };
  }

  /* ---------- fulfillment fee ---------- */
  function priceBandOf(price) {
    if (price < 10) return 'under';
    if (price <= 50) return 'mid';
    return 'over';
  }
  function priceBandText(band) {
    return band === 'under' ? 'Under $10 band' : band === 'mid' ? '$10–$50 band' : 'Over $50 band';
  }

  function fulfillmentFor(period, size, weightOz, price, category) {
    var p = period === 'peak2026' ? 'peak2026' : 'y2027';
    var s = size === 'large' ? 'large' : 'small';
    var tbl = POLICY.fulfillment[s];
    var lim = POLICY.dimLimits[s];
    var pBand = priceBandOf(price);
    var lowPriceShift = p === 'y2027' && pBand === 'under' && POLICY.lowPriceExcluded.indexOf(category) >= 0;
    var usedBand = lowPriceShift ? 'mid' : pBand;
    var w = Math.max(0.1, weightOz);
    var notes = [];
    var weightBand = '';
    var rate = 0;

    if (w > lim.maxOz) {
      notes.push('Weight exceeds the ' + (s === 'small' ? '16 oz small' : '20 lb large') + ' standard limit — ' +
        (s === 'small' ? 'switch to Large standard or an oversize tier. ' : 'oversize tiers are not included. ') +
        'Rate shown uses the top standard band (' + (s === 'small' ? '16 oz' : '20 lb') + ').');
      w = lim.maxOz;
    }

    if (s === 'small') {
      var idx = tbl.bandUpperOz.length - 1;
      for (var i = 0; i < tbl.bandUpperOz.length; i++) {
        if (w <= tbl.bandUpperOz[i]) { idx = i; break; }
      }
      rate = tbl[p][usedBand][idx];
      weightBand = tbl.bandLabels[idx];
    } else if (w <= 48) {
      var idx2 = tbl.bandUpperOz.length - 1;
      for (var k = 0; k < tbl.bandUpperOz.length; k++) {
        if (w <= tbl.bandUpperOz[k]) { idx2 = k; break; }
      }
      rate = tbl[p][usedBand][idx2];
      weightBand = tbl.bandLabels[idx2];
    } else {
      var extraUnits = Math.ceil((w - 48) / 4 - 1e-9);
      rate = round2(tbl.base3lb[p][usedBand] + extraUnits * tbl.extraPer4oz);
      weightBand = '3+ to 20 lb (+$0.08 per 4 oz above 3 lb)';
    }

    var surcharge = round2(rate * POLICY.surchargeRate);
    var total = round2(rate + surcharge);
    if (lowPriceShift) {
      notes.push('From Jan 15, 2027 this category no longer gets the under-$10 Low-Price FBA rate — the $10–$50 rate is used.');
    }
    return {
      size: s, sizeLabel: lim.name, period: p, priceBand: pBand, usedBand: usedBand,
      rate: rate, surcharge: surcharge, total: total, weightBand: weightBand,
      weightBandLabel: lim.name + ' · ' + weightBand, notes: notes
    };
  }

  /* ---------- storage ---------- */
  function storageFor(ageIndex, season, cuFt, months) {
    var idx = Math.round(clampNum(ageIndex, 0, 4, 0));
    var peak = season === 'peak';
    var rate = round2(POLICY.storage.standardOffPeak[idx] + (peak ? POLICY.storage.peakAddStandard : 0));
    var fee = round2(cuFt * rate * Math.max(0, months));
    return {
      idx: idx, ageLabel: POLICY.storage.ageLabels[idx], rate: rate,
      fee: fee, rateLabel: '$' + rate.toFixed(2) + '/cu ft · ' + Math.max(0, months) + ' mo'
    };
  }

  /* ---------- master calculation ---------- */
  function calcAll(inp) {
    var price = Math.max(0, num(inp.price, 0));
    var cogs = Math.max(0, num(inp.cogs, 0));
    var inbound = Math.max(0, num(inp.inbound, 0));
    var category = POLICY.categories[inp.category] ? inp.category : 'home-kitchen';
    var customRate = num(inp.customRate, 15);
    var size = inp.size === 'large' ? 'large' : 'small';
    var weightOz = Math.max(0, num(inp.weightOz, 0));
    var period = inp.period === 'peak2026' ? 'peak2026' : 'y2027';

    var dimL = Math.max(0.01, num(inp.dimL, 0));
    var dimW = Math.max(0.01, num(inp.dimW, 0));
    var dimH = Math.max(0.01, num(inp.dimH, 0));
    var cuFt = dimL * dimW * dimH / 1728;
    var months = clampNum(inp.months, 0, 12, 0);
    var season = inp.season === 'peak' ? 'peak' : 'offpeak';
    var acos = clampNum(inp.acos, 0, 200, 0);
    var fbmCost = Math.max(0, num(inp.fbmCost, 0));

    var ref = referralFor(category, price, customRate);
    var ful = fulfillmentFor(period, size, weightOz, price, category);
    var stor = storageFor(inp.storageAge, season, cuFt, months);

    var cogsTotal = round2(cogs + inbound);
    var feesTotal = round2(ref.fee + ful.total + stor.fee);
    var fbaProfitPre = round2(price - feesTotal - cogsTotal);
    var adSpend = round2(price * acos / 100);
    var net = round2(fbaProfitPre - adSpend);
    var fbaMargin = price > 0 ? net / price * 100 : 0;
    var fbaRoi = cogsTotal > 0 ? net / cogsTotal * 100 : 0;
    var beAcos = price > 0 ? fbaProfitPre / price * 100 : 0;
    var beRoas = fbaProfitPre > 0 ? price / fbaProfitPre : 0;

    var fbmPre = round2(price - ref.fee - fbmCost - cogsTotal);
    var fbmNet = round2(fbmPre - adSpend);
    var fbmMargin = price > 0 ? fbmNet / price * 100 : 0;
    var fbmRoi = cogsTotal > 0 ? fbmNet / cogsTotal * 100 : 0;

    /* warnings & notes */
    var warnings = ful.notes.slice();
    if (price <= 0) warnings.unshift('Enter a sale price above $0.');
    var dims = [dimL, dimW, dimH].sort(function (a, b) { return b - a; });
    var lim = POLICY.dimLimits[size];
    if (dims[0] > lim.max || dims[1] > lim.mid || dims[2] > lim.min) {
      warnings.push('Unit dimensions (' + round2(dims[0]) + ' × ' + round2(dims[1]) + ' × ' + round2(dims[2]) +
        ' in) exceed ' + lim.name + ' limits (' + lim.dims + ') — Amazon may charge a larger size tier.');
    }

    return {
      price: price, cogs: cogs, inbound: inbound, cogsTotal: cogsTotal, category: category,
      ref: ref, ful: ful, stor: stor, cuFt: cuFt, months: months, season: season, acos: acos,
      fbmCost: fbmCost, feesTotal: feesTotal, adSpend: adSpend,
      fbaProfitPre: fbaProfitPre, net: net, fbaMargin: fbaMargin, fbaRoi: fbaRoi,
      beAcos: beAcos, beRoas: beRoas,
      fbmPre: fbmPre, fbmNet: fbmNet, fbmMargin: fbmMargin, fbmRoi: fbmRoi,
      fbaVsFbm: round2(net - fbmNet), warnings: warnings
    };
  }

  /* ---------- rendering ---------- */
  function readInputs() {
    return {
      price: ($('#salePrice') || {}).value,
      cogs: ($('#productCost') || {}).value,
      inbound: ($('#inboundCost') || {}).value,
      category: ($('#category') || {}).value,
      customRate: ($('#customRate') || {}).value,
      size: ($('#sizeTier') || {}).value,
      weightOz: ($('#weightOz') || {}).value,
      period: ($('#ratePeriod') || {}).value,
      dimL: ($('#dimL') || {}).value,
      dimW: ($('#dimW') || {}).value,
      dimH: ($('#dimH') || {}).value,
      months: ($('#storageMonths') || {}).value,
      season: ($('#storageSeason') || {}).value,
      storageAge: ($('#storageAge') || {}).value,
      fbmCost: ($('#fbmCost') || {}).value,
      acos: ($('#acos') || {}).value
    };
  }

  function setText(id, text) {
    var el = document.getElementById(id);
    if (el) el.textContent = text;
  }

  function renderBreakdown(res) {
    var host = $('#breakdownBars');
    if (!host) return;
    var items = [
      { key: 'referral', label: 'Referral fee', value: res.ref.fee },
      { key: 'fulfillment', label: 'Fulfillment + 3.5%', value: res.ful.total },
      { key: 'storage', label: 'Storage', value: res.stor.fee },
      { key: 'cogs', label: 'Cost + inbound', value: res.cogsTotal },
      { key: 'ads', label: 'PPC ads', value: res.adSpend },
      { key: 'profit', label: 'Net profit', value: res.net }
    ];
    var scale = Math.max(res.price, 1);
    host.innerHTML = items.map(function (it) {
      var isLoss = it.key === 'profit' && it.value < 0;
      var width = Math.max(0, Math.min(100, Math.abs(it.value) / scale * 100));
      if (Math.abs(it.value) > 0.0001 && width < 2) width = 2;
      var pctText = res.price > 0 ? fmtPct(it.value / res.price * 100, 1) : '0.0%';
      return '<div class="brow' + (isLoss ? ' is-loss' : '') + '" role="listitem" data-key="' + it.key + '" title="' + esc(pctText + ' of price') + '">' +
        '<span class="brow-label">' + esc(it.label) + '</span>' +
        '<span class="brow-track" aria-hidden="true"><span class="brow-fill" style="width:' + Math.round(width) + '%"></span></span>' +
        '<span class="brow-val">' + esc(fmtUsd(it.value)) + '</span>' +
      '</div>';
    }).join('');
  }

  function render() {
    var inp = readInputs();
    var res = calcAll(inp);

    var customField = $('#customRateField');
    if (customField) customField.hidden = inp.category !== 'custom';

    /* main result */
    setText('netProfit', fmtUsd(res.net));
    setText('fbaProfitLabel', 'FBA net margin ' + fmtPct(res.fbaMargin, 1));
    setText('fbaRoiLabel', 'ROI ' + fmtPct(res.fbaRoi, 1));

    var warn = $('#calcWarning');
    if (warn) {
      warn.hidden = res.warnings.length === 0;
      warn.textContent = res.warnings.join(' ');
    }

    setText('referralFee', fmtUsd(res.ref.fee));
    setText('referralRateLabel', res.ref.rateLabel);
    setText('fulfillmentFee', fmtUsd(res.ful.total));
    setText('fulfillmentBase', fmtUsd(res.ful.rate));
    setText('surchargeFee', fmtUsd(res.ful.surcharge));
    setText('weightBandLabel', res.ful.weightBandLabel);
    setText('storageFee', fmtUsd(res.stor.fee));
    setText('storageRateLabel', res.stor.rateLabel);
    setText('cogsTotal', fmtUsd(res.cogsTotal));
    setText('adSpend', fmtUsd(res.adSpend));
    setText('acosLabel', fmtPct(res.acos, 1) + ' ACoS');
    setText('netProfitRow', fmtUsd(res.net));
    setText('priceBandLabel', priceBandText(res.ful.priceBand));

    setText('beAcos', res.beAcos > 0 ? fmtPct(res.beAcos, 1) : '0%');
    setText('beAcosNote', 'max ad spend ' + fmtUsd(Math.max(0, res.fbaProfitPre)) + ' / unit');
    setText('beRoas', res.beRoas > 0 ? (Math.round(res.beRoas * 100) / 100).toFixed(2) + '×' : '—');
    setText('fbaProfitPreAds', fmtUsd(res.fbaProfitPre));
    setText('fbaMarginPreLabel', 'margin ' + fmtPct(res.fbaProfitPre / (res.price || 1) * 100, 1));
    setText('fbaRoi', fmtPct(res.fbaRoi, 1));

    var verdict = $('#acosVerdict');
    if (verdict) {
      var loss = res.net <= 0;
      verdict.classList.toggle('is-loss', loss);
      if (res.price <= 0) {
        verdict.textContent = 'Enter a sale price to see whether this unit works at your target ACoS.';
      } else if (res.fbaProfitPre <= 0) {
        verdict.textContent = 'This unit loses money before ads — fees and cost exceed the $' +
          res.price.toFixed(2) + ' sale price. Raise the price, shrink the weight band, or lower landed cost.';
      } else if (loss) {
        verdict.textContent = 'At ' + fmtPct(res.acos, 1) + ' ACoS this unit loses ' + fmtUsd(Math.abs(res.net)) +
          '. Break-even ACoS is ' + fmtPct(res.beAcos, 1) + ' — keep ad spend under ' + fmtUsd(res.fbaProfitPre) + ' per sale.';
      } else {
        verdict.textContent = 'At ' + fmtPct(res.acos, 1) + ' ACoS this unit nets ' + fmtUsd(res.net) +
          '. Ads can spend up to ' + fmtUsd(res.fbaProfitPre) + ' per sale (BEP ACoS ' + fmtPct(res.beAcos, 1) +
          ', BEP ROAS ' + (res.beRoas > 0 ? (Math.round(res.beRoas * 100) / 100).toFixed(2) + '×' : '—') + ') before it breaks even.';
      }
    }

    renderBreakdown(res);

    /* FBA vs FBM */
    setText('fbaProfit', fmtUsd(res.net));
    setText('fbaProfitPre', fmtUsd(res.fbaProfitPre));
    setText('fbaMargin', fmtPct(res.fbaMargin, 1));
    setText('fbaRoiCompare', fmtPct(res.fbaRoi, 1));
    setText('fbmProfit', fmtUsd(res.fbmNet));
    setText('fbmProfitPre', fmtUsd(res.fbmPre));
    setText('fbmMargin', fmtPct(res.fbmMargin, 1));
    setText('fbmRoi', fmtPct(res.fbmRoi, 1));

    var vs = $('#fbaVsFbm');
    if (vs) {
      var diff = res.fbaVsFbm;
      if (Math.abs(diff) < 0.005) {
        vs.textContent = 'FBA and FBM land at the same profit per unit (' + fmtUsd(res.net) + ').';
      } else if (diff > 0) {
        vs.textContent = 'FBA keeps ' + fmtUsd(diff) + ' more per unit than FBM after ads (' + fmtUsd(res.net) + ' vs ' + fmtUsd(res.fbmNet) + ').';
      } else {
        vs.textContent = 'FBM keeps ' + fmtUsd(Math.abs(diff)) + ' more per unit than FBA after ads (' + fmtUsd(res.fbmNet) + ' vs ' + fmtUsd(res.net) + ').';
      }
    }

    setText('cubicFeet', res.cuFt.toFixed(3));
    var bandHint = $('#bandHint');
    if (bandHint) {
      bandHint.innerHTML = 'Picked from your inputs: <strong>' + esc(res.ful.sizeLabel + ' · ' + res.ful.weightBand) +
        '</strong> at <strong>' + esc(priceBandText(res.ful.priceBand)) + '</strong>' +
        (res.ful.usedBand !== res.ful.priceBand ? ' → billed at the <strong>$10–$50</strong> rate (Low-Price FBA no longer applies)' : '') + '.';
    }

    syncQuery();
  }

  /* ---------- query sync ---------- */
  function syncQuery() {
    if (!window.history || !window.history.replaceState) return;
    try {
      var p = new URLSearchParams();
      var map = [['price', 'salePrice'], ['cogs', 'productCost'], ['inbound', 'inboundCost'], ['cat', 'category'],
                 ['rate', 'customRate'], ['size', 'sizeTier'], ['oz', 'weightOz'], ['period', 'ratePeriod'],
                 ['l', 'dimL'], ['w', 'dimW'], ['h', 'dimH'], ['months', 'storageMonths'], ['season', 'storageSeason'],
                 ['age', 'storageAge'], ['fbm', 'fbmCost'], ['acos', 'acos']];
      map.forEach(function (pair) {
        var el = $('#' + pair[1]);
        if (el) p.set(pair[0], el.value);
      });
      window.history.replaceState(null, '', window.location.pathname + '?' + p.toString());
    } catch (e) { /* ignore */ }
  }

  function readQuery() {
    try {
      var q = new URLSearchParams(window.location.search || '');
      var map = [['price', 'salePrice'], ['cogs', 'productCost'], ['inbound', 'inboundCost'], ['cat', 'category'],
                 ['rate', 'customRate'], ['size', 'sizeTier'], ['oz', 'weightOz'], ['period', 'ratePeriod'],
                 ['l', 'dimL'], ['w', 'dimW'], ['h', 'dimH'], ['months', 'storageMonths'], ['season', 'storageSeason'],
                 ['age', 'storageAge'], ['fbm', 'fbmCost'], ['acos', 'acos']];
      map.forEach(function (pair) {
        var v = q.get(pair[0]);
        var el = $('#' + pair[1]);
        if (v !== null && el) {
          el.value = v;
          if (pair[1] === 'acos' && $('#acosRange')) $('#acosRange').value = v;
        }
      });
    } catch (e) { /* ignore */ }
  }

  /* ---------- copy summary ---------- */
  function summary() {
    var res = calcAll(readInputs());
    return [
      '[FBALedger] Amazon FBA fee & profit estimate (2027 US rate card)',
      'Sale price ' + fmtUsd(res.price) + ' · ' + res.ref.categoryLabel + ' referral ' + fmtUsd(res.ref.fee) + ' (' + res.ref.rateLabel + ')',
      res.ful.sizeLabel + ' · ' + res.ful.weightBand + ' · ' + priceBandText(res.ful.priceBand) + ' → fulfillment ' + fmtUsd(res.ful.total) + ' (rate ' + fmtUsd(res.ful.rate) + ' + 3.5% ' + fmtUsd(res.ful.surcharge) + ')',
      'Storage ' + fmtUsd(res.stor.fee) + ' (' + res.cuFt.toFixed(3) + ' cu ft · ' + res.stor.rateLabel + ')',
      'Cost + inbound ' + fmtUsd(res.cogsTotal) + ' · ads ' + fmtPct(res.acos, 1) + ' = ' + fmtUsd(res.adSpend),
      'Net profit ' + fmtUsd(res.net) + ' / unit · margin ' + fmtPct(res.fbaMargin, 1) + ' · ROI ' + fmtPct(res.fbaRoi, 1),
      'Break-even ACoS ' + fmtPct(res.beAcos, 1) + ' · BEP ROAS ' + (res.beRoas > 0 ? (Math.round(res.beRoas * 100) / 100).toFixed(2) + 'x' : 'n/a'),
      'FBA ' + fmtUsd(res.net) + ' vs FBM ' + fmtUsd(res.fbmNet) + ' per unit after ads',
      'Estimate only — confirm final fees in Amazon Seller Central.'
    ].join('\n');
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement('textarea');
        ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.left = '-9999px';
        document.body.appendChild(ta); ta.select();
        var ok = document.execCommand('copy');
        document.body.removeChild(ta);
        ok ? resolve() : reject(new Error('copy failed'));
      } catch (e) { reject(e); }
    });
  }

  function init() {
    var form = $('#calcForm');
    if (!form) return;
    readQuery();

    form.addEventListener('input', render);
    form.addEventListener('change', render);

    var acos = $('#acos'), range = $('#acosRange');
    if (acos && range) {
      range.addEventListener('input', function () { acos.value = range.value; render(); });
      acos.addEventListener('input', function () { range.value = acos.value; });
    }

    var copyBtn = $('#copyBtn');
    if (copyBtn) {
      copyBtn.addEventListener('click', function () {
        var st = $('#copyStatus');
        copyText(summary()).then(function () { if (st) st.textContent = 'Copied'; })
          .catch(function () { if (st) st.textContent = 'Select and copy manually'; });
        window.setTimeout(function () { if (st && (st.textContent === 'Copied' || st.textContent === 'Select and copy manually')) st.textContent = ''; }, 2400);
      });
    }

    render();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  /* public API for tests / debugging (no network) */
  window.FBALedger = {
    POLICY: POLICY,
    calcAll: calcAll,
    referralFor: referralFor,
    fulfillmentFor: fulfillmentFor,
    storageFor: storageFor
  };
})();
