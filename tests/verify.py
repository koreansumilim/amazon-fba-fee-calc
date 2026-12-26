#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FBALedger — Amazon FBA Fee & Profit Calculator 로컬 Playwright 전수 검증

실행 (프로젝트 루트 기준):
    python3 tests/verify.py
"""
import json
import math
import os
import re
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")
TODAY = "2026-12-25"
DEPLOY_URL = "https://koreansumilim.github.io/amazon-fba-fee-calc/"
AI_FINDER_URL = "https://koreansumilim.github.io/ai-income-finder/"
LISTINGPULL_URL = "https://standby76.gumroad.com/l/listingpull-pro"
EVERBEE_URL = "https://www.everbee.io/?via=sumi"
DISCLOSURE = "Affiliate link — we may earn a commission at no extra cost to you."
SHARED_A2HS = "/workspace/projects/shared/a2hs.js"

BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

results = []
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} — {name}" + (f" :: {detail}" if detail else ""))
    return ok


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close(); return port


def start_server():
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 10
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("server did not start")


class ConsoleTracker:
    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []; self.page_errors = []; self.external_requests = []; self.failed_requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if not req.url.startswith("data:"):
                self.failed_requests.append(f"{label}: {req.url}")

        page.on("console", on_console); page.on("pageerror", on_pageerror)
        page.on("request", on_request); page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate("""() => {
        const de = document.documentElement; const win = window.innerWidth; const offenders = [];
        document.querySelectorAll('body *').forEach(el => {
            if (el.closest('.skip-link')) return;
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            let anc = el.parentElement, inScroll = false;
            while (anc && anc !== document.body) {
                const acs = getComputedStyle(anc);
                if (/(auto|scroll|hidden)/.test(acs.overflowX)) { inScroll = true; break; }
                anc = anc.parentElement;
            }
            if (inScroll) return;
            const r = el.getBoundingClientRect();
            if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
            }
        });
        return {docScrollWidth: de.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
    }""")


def no_overflow(page, label):
    o = overflow_info(page)
    check("mobile.overflow." + label, f"가로 스크롤 없음 ({label})",
          o["docScrollWidth"] <= o["innerWidth"] + 1 and not o["offenders"], o)


# ---------------- Independent Python reference model ----------------
def r2(x):
    return math.floor(x * 100 + 0.5 + 1e-9) / 100


CATS = {
    "home-kitchen": ("flat", 15), "toys": ("flat", 15), "sports": ("flat", 15), "tools": ("flat", 15),
    "office": ("flat", 15), "pet-supplies": ("flat", 15), "consumer-electronics": ("flat", 8),
    "computers": ("flat", 8), "fullsize-appliances": ("flat", 8), "automotive": ("flat", 12),
    "business-industrial": ("flat", 12), "musical-instruments": ("flat", 15), "tires": ("flat", 10),
    "media": ("flat", 15), "everything-else": ("flat", 15),
}
BAND_CATS = {
    "beauty": [(10, 8), (math.inf, 15)], "baby": [(10, 8), (math.inf, 15)],
    "grocery": [(15, 8), (math.inf, 15)], "clothing": [(15, 5), (20, 10), (math.inf, 17)],
}
MARGINAL_CATS = {
    "electronics-accessories": [(100, 15), (math.inf, 8)], "furniture": [(200, 15), (math.inf, 10)],
    "compact-appliances": [(300, 15), (math.inf, 8)], "jewelry": [(250, 20), (math.inf, 5)],
    "watches": [(1500, 16), (math.inf, 3)],
}
LOW_PRICE_EXCLUDED = ["automotive", "compact-appliances", "computers", "musical-instruments", "media"]

SMALL = {
    "upper": [2, 4, 6, 8, 10, 12, 14, 16],
    "y2027": {
        "under": [2.64, 2.72, 2.80, 2.83, 2.87, 2.92, 2.96, 2.99],
        "mid": [3.75, 3.78, 3.92, 3.97, 4.06, 4.16, 4.30, 4.32],
        "over": [4.31, 4.34, 4.47, 4.53, 4.62, 4.73, 4.85, 4.88],
    },
    "peak2026": {
        "under": [2.62, 2.68, 2.76, 2.86, 2.98, 3.03, 3.14, 3.17],
        "mid": [3.51, 3.61, 3.65, 3.74, 3.89, 3.99, 4.13, 4.18],
        "over": [3.77, 3.87, 3.91, 4.00, 4.15, 4.25, 4.39, 4.44],
    },
}
LARGE = {
    "upper": [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48],
    "y2027": {
        "under": [2.91, 3.13, 3.38, 3.78, 4.22, 4.60, 4.75, 5.00, 5.10, 5.28, 5.44, 5.85],
        "mid": [3.79, 4.01, 4.26, 4.67, 5.19, 5.57, 5.72, 5.98, 6.08, 6.26, 6.42, 6.85],
        "over": [4.35, 4.57, 4.83, 5.23, 5.75, 6.14, 6.29, 6.54, 6.64, 6.83, 6.99, 7.41],
    },
    "peak2026": {
        "under": [3.15, 3.39, 3.66, 4.07, 4.52, 4.91, 5.07, 5.33, 5.47, 5.67, 5.84, 6.26],
        "mid": [3.97, 4.21, 4.48, 4.89, 5.34, 5.73, 5.89, 6.15, 6.29, 6.49, 6.66, 7.08],
        "over": [4.23, 4.47, 4.74, 5.15, 5.60, 5.99, 6.15, 6.41, 6.55, 6.75, 6.92, 7.34],
    },
    "base3": {
        "y2027": {"under": 6.15, "mid": 7.16, "over": 7.73},
        "peak2026": {"under": 6.69, "mid": 7.51, "over": 7.77},
    },
}
STORAGE_RATES = [0.78, 2.78, 6.68, 7.68, 8.68]
PEAK_ADD = 1.62


def ref_referral(cat, price, custom=None):
    if cat == "custom":
        return r2(price * (custom if custom is not None else 15) / 100)
    if cat in CATS:
        return max(r2(price * CATS[cat][1] / 100), 0.30)
    if cat in BAND_CATS:
        for mx, rate in BAND_CATS[cat]:
            if price <= mx:
                return max(r2(price * rate / 100), 0.30)
    if cat in MARGINAL_CATS:
        total = 0.0; prev = 0
        for mx, rate in MARGINAL_CATS[cat]:
            portion = max(0.0, min(price, mx) - prev)
            total += portion * rate / 100
            prev = mx
        return max(r2(total), 0.30)
    raise KeyError(cat)


def ref_fulfillment(period, size, weight, price, cat):
    pb = "under" if price < 10 else ("mid" if price <= 50 else "over")
    used = "mid" if (period == "y2027" and pb == "under" and cat in LOW_PRICE_EXCLUDED) else pb
    tbl = SMALL if size == "small" else LARGE
    lim = 16 if size == "small" else 320
    w = min(weight, lim)
    if size == "small" or w <= 48:
        idx = len(tbl["upper"]) - 1
        for i, up in enumerate(tbl["upper"]):
            if w <= up:
                idx = i
                break
        rate = tbl[period][used][idx]
    else:
        extra = math.ceil((w - 48) / 4 - 1e-9)
        rate = r2(tbl["base3"][period][used] + extra * 0.08)
    sur = r2(rate * 0.035)
    return {"rate": rate, "surcharge": sur, "total": r2(rate + sur), "used": used, "price_band": pb}


def ref_storage(age_idx, season, cu_ft, months):
    rate = r2(STORAGE_RATES[age_idx] + (PEAK_ADD if season == "peak" else 0))
    return r2(cu_ft * rate * months)


def ref_all(price, cogs, inbound, cat, size, weight, period, dims, months, season, age_idx, fbm, acos, custom=15):
    ref_fee = ref_referral(cat, price, custom)
    ful = ref_fulfillment(period, size, weight, price, cat)
    cu = dims[0] * dims[1] * dims[2] / 1728.0
    st = ref_storage(age_idx, season, cu, months)
    cogs_total = r2(cogs + inbound)
    fees = r2(ref_fee + ful["total"] + st)
    pre = r2(price - fees - cogs_total)
    ad = r2(price * acos / 100)
    net = r2(pre - ad)
    fbm_pre = r2(price - ref_fee - fbm - cogs_total)
    fbm_net = r2(fbm_pre - ad)
    return {"referral": ref_fee, "ful_rate": ful["rate"], "surcharge": ful["surcharge"], "ful_total": ful["total"],
            "storage": st, "cogs_total": cogs_total, "pre": pre, "ad": ad, "net": net,
            "fbm_pre": fbm_pre, "fbm_net": fbm_net,
            "margin": net / price * 100 if price else 0, "roi": net / cogs_total * 100 if cogs_total else 0,
            "be_acos": pre / price * 100 if price else 0, "be_roas": price / pre if pre > 0 else 0,
            "fbm_margin": fbm_net / price * 100 if price else 0}


def main():
    os.makedirs(PREVIEWS, exist_ok=True)
    proc, base = start_server()
    origin = base
    try:
        html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        cfg_src = open(os.path.join(ROOT, "config.js"), encoding="utf-8").read()
        app_src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
        robots = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
        sitemap = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()

        # ---------- static & SEO ----------
        check("static.files", "핵심 파일 존재 (index/styles/app/config/robots/sitemap/.nojekyll/a2hs/manifest/icons/og)",
              all(os.path.exists(os.path.join(ROOT, f)) for f in
                  ["index.html", "styles.css", "app.js", "config.js", "robots.txt", "sitemap.xml", ".nojekyll",
                   "a2hs.js", "manifest.webmanifest", "favicon.svg", "icons/icon-192.png", "icons/icon-512.png",
                   "icons/apple-touch-icon.png", "previews/og.png"]))
        check("seo.lang_en", "html lang=en · title/blog 브랜드 FBALedger", 'lang="en"' in html and "FBALedger" in html and "<title>" in html)
        check("seo.title", "title: Amazon FBA Fee & Profit Calculator (2027) | FBALedger",
              "Amazon FBA Fee" in html and "Profit Calculator" in html and "2027" in html)
        check("seo.description", "meta description: 2027 rate card·referral·fulfillment·storage·FBA vs FBM·break-even ACoS",
              all(x in html for x in ['name="description"', "2027 rate card", "referral fee", "fulfillment fee",
                                      "storage", "FBA vs FBM", "break-even ACoS"]))
        check("seo.keywords", "meta keywords (amazon fba fee calculator·profit·referral·storage·bep acos)",
              all(x in html for x in ['name="keywords"', "amazon fba fee calculator", "amazon fba profit calculator",
                                      "fba storage fee calculator", "break even acos calculator"]))
        check("seo.canonical", "canonical = 배포 URL", f'rel="canonical" href="{DEPLOY_URL}"' in html)
        check("seo.og", "OG title/description/url/image/type/locale en_US", all(x in html for x in [
            'property="og:type" content="website"', f'property="og:url" content="{DEPLOY_URL}"',
            f'property="og:image" content="{DEPLOY_URL}previews/og.png"', 'property="og:locale" content="en_US"',
            'property="og:title"', 'property="og:description"']))
        check("seo.twitter", "twitter summary_large_image + image", 'name="twitter:card" content="summary_large_image"' in html
              and f'name="twitter:image" content="{DEPLOY_URL}previews/og.png"' in html)
        check("seo.verify_meta", "google-site-verification meta tag", '<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />' in html)
        check("seo.robots_meta", "meta robots index,follow", 'name="robots" content="index, follow"' in html)
        check("seo.robots_txt", "robots.txt Allow + Sitemap", "Allow: /" in robots and "amazon-fba-fee-calc/sitemap.xml" in robots)
        check("seo.sitemap", "sitemap.xml loc + lastmod 2026-12-25", f"<loc>{DEPLOY_URL}</loc>" in sitemap and f"<lastmod>{TODAY}</lastmod>" in sitemap)

        # ---------- JSON-LD ----------
        scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        faq_ld = None; app_ld = None; ld_ok = True
        for s in scripts:
            try:
                obj = json.loads(s)
            except Exception:
                ld_ok = False
                continue
            if obj.get("@type") == "FAQPage":
                faq_ld = obj
            if obj.get("@type") == "WebApplication":
                app_ld = obj
        check("jsonld.valid", "JSON-LD 2블록 모두 유효", ld_ok and len(scripts) == 2)
        check("jsonld.faq_count", "JSON-LD FAQPage 10문항", faq_ld is not None and len(faq_ld["mainEntity"]) == 10,
              len(faq_ld["mainEntity"]) if faq_ld else 0)
        check("jsonld.webapp", "JSON-LD WebApplication (url·FinanceApplication·USD·무료)",
              app_ld is not None and app_ld.get("url") == DEPLOY_URL
              and app_ld.get("applicationCategory") == "FinanceApplication"
              and app_ld.get("offers", {}).get("priceCurrency") == "USD")

        # ---------- policy sanity ----------
        check("config.links", "config.js: ListingPull Pro·EverBee 링크 + rel sponsored noopener + disclosure",
              LISTINGPULL_URL in cfg_src and EVERBEE_URL in cfg_src and "sponsored noopener" in cfg_src and DISCLOSURE in cfg_src)
        check("config.no_coupang", "영문 웹툴: 쿠팡·vidIQ 문자열 0건 (index/config/app)",
              all(x not in (html + cfg_src + app_src).lower() for x in ["coupang", "vidiq"]))
        check("policy.rates", "app.js POLICY: surcharge 0.035·min 0.30·lowPriceExcluded 5카테고리·storage 0.78/2.78/6.68/7.68/8.68·peak +1.62",
              all(x in app_src for x in ["surchargeRate: 0.035", "minReferral: 0.30",
                                          "'automotive', 'compact-appliances', 'computers', 'musical-instruments', 'media'",
                                          "standardOffPeak: [0.78, 2.78, 6.68, 7.68, 8.68]", "peakAddStandard: 1.62"]))
        check("policy.tables", "2027/2026 peak fulfillment tables (small 8밴드·large 12밴드 + 3lb base)",
              all(x in app_src for x in ["3.75, 3.78, 3.92, 3.97, 4.06, 4.16, 4.30, 4.32",
                                          "3.79, 4.01, 4.26, 4.67, 5.19, 5.57, 5.72, 5.98, 6.08, 6.26, 6.42, 6.85",
                                          "base3lb", "extraPer4oz: 0.08"]))
        check("promo.everbee_markup", "EverBee 인셋: 본문 표 아래 · rel=\"sponsored noopener\" · 11px 고지",
              'id="everbeeTip"' in html and f'href="{EVERBEE_URL}" target="_blank" rel="sponsored noopener"' in html
              and DISCLOSURE in html
              and html.index('id="everbeeTip"') > html.index('id="feeTable"'))
        check("promo.listingpull_markup", "ListingPull Pro 카드: $9.99 · Gumroad 링크",
              'id="listingPullCard"' in html and LISTINGPULL_URL in html and "$9.99" in html)
        check("sources.official_links", "출처: sell.amazon.com/pricing·sellingpartners 2027 업데이트·Seller Central 2건",
              all(x in html for x in ["sell.amazon.com/pricing",
                                      "sellingpartners.aboutamazon.com/update-to-us-referral-and-fulfillment-by-amazon-fees-for-2027",
                                      "sellercentral.amazon.com/help/hub/reference/external/GABBX6GZPA8MSZGW",
                                      "sellercentral.amazon.com/help/hub/reference/external/GFU8NTVGHP2JQLCR"]))
        check("disclaimer.text", "면책: Estimate only — not financial, tax or legal advice · Seller Central 확인",
              "Estimate only — not financial, tax or legal advice" in html and "Seller Central" in html)

        # ---------- a2hs ----------
        a2hs_local = open(os.path.join(ROOT, "a2hs.js"), "rb").read()
        a2hs_shared = open(SHARED_A2HS, "rb").read()
        check("a2hs.shared_bytes", "a2hs.js가 projects/shared/a2hs.js와 바이트 동일", a2hs_local == a2hs_shared)
        check("a2hs.slot", "a2hs 슬롯·스크립트 포함 (data-a2hs-lang=en)",
              'class="a2hs-slot" data-a2hs data-a2hs-lang="en"' in html and '<script src="a2hs.js"></script>' in html)
        check("a2hs.before_app", "a2hs.js가 app.js보다 먼저 로드", html.index('src="a2hs.js"') < html.index('src="app.js"'))

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            tracker = ConsoleTracker(origin)

            # ===================== Desktop =====================
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="en-US")
            page = ctx.new_page()
            tracker.attach(page, "desktop")
            page.goto(base + "/", wait_until="load")
            page.wait_for_timeout(300)

            page.evaluate("() => document.querySelectorAll('.faq-list details').forEach(d => d.open = true)")
            vis_faq = page.evaluate("""() => [...document.querySelectorAll('.faq-list details')].map(d => ({
                q: d.querySelector('summary').textContent.trim(), a: d.querySelector('p').textContent.trim() }))""")
            match = [m["name"] == vis_faq[i]["q"] and m["acceptedAnswer"]["text"] == vis_faq[i]["a"] for i, m in enumerate(faq_ld["mainEntity"])]
            check("jsonld.faq_match", "JSON-LD FAQ 10문항이 화면 summary/답변과 완전 일치", all(match) and len(vis_faq) == 10, match)
            page.evaluate("() => document.querySelectorAll('.faq-list details').forEach(d => d.open = false)")

            # default state (large standard 12 oz, 10x8x2 in, $29.99, $8.00 + $0.75, 5.5? no)
            rf = ref_all(29.99, 8.00, 0.75, "home-kitchen", "large", 12, "y2027", (10, 8, 2), 1, "offpeak", 0, 6.50, 10)
            check("ui.h1", "h1 표시 (Know your margin before you list.)", "margin" in page.inner_text("h1") and "list" in page.inner_text("h1"))
            check("ui.default_net", "기본값(대형 12oz·$29.99): 순이익 $9.26 · 마진 30.9% · ROI 105.8%",
                  page.inner_text("#netProfit") == "$9.26" and page.inner_text("#fbaProfitLabel") == "FBA net margin 30.9%"
                  and "105.8%" in page.inner_text("#fbaRoiLabel"),
                  (page.inner_text("#netProfit"), page.inner_text("#fbaProfitLabel"), page.inner_text("#fbaRoiLabel")))
            check("ui.default_fees", "referral $4.50 (15%) · fulfillment $4.41 ($4.26 + 구르세 0.15) · storage $0.07 · ads $3.00",
                  page.inner_text("#referralFee") == "$4.50" and page.inner_text("#referralRateLabel") == "15%"
                  and page.inner_text("#fulfillmentBase") == "$4.26" and page.inner_text("#surchargeFee") == "$0.15"
                  and page.inner_text("#fulfillmentFee") == "$4.41" and page.inner_text("#storageFee") == "$0.07"
                  and page.inner_text("#storageRateLabel") == "$0.78/cu ft · 1 mo"
                  and page.inner_text("#adSpend") == "$3.00" and page.inner_text("#cogsTotal") == "$8.75",
                  (page.inner_text("#referralFee"), page.inner_text("#fulfillmentFee"), page.inner_text("#storageFee")))
            check("ui.default_bands", "밴드 표시: Large standard · 8+ to 12 oz · $10–$50 band · cu ft 0.093",
                  page.inner_text("#weightBandLabel") == "Large standard · 8+ to 12 oz"
                  and page.inner_text("#priceBandLabel") == "$10–$50 band" and page.inner_text("#cubicFeet") == "0.093")
            check("ui.default_stats", "BEP ACoS 40.9% · BEP ROAS 2.45× · 광고 전 이익 $12.26",
                  page.inner_text("#beAcos") == f"{rf['be_acos']:.1f}%"
                  and page.inner_text("#fbaProfitPreAds") == "$12.26"
                  and page.inner_text("#beAcosNote") == "max ad spend $12.26 / unit",
                  (page.inner_text("#beAcos"), page.inner_text("#beRoas"), page.inner_text("#fbaProfitPreAds")))
            check("ui.default_fbm", "FBA vs FBM: FBA $9.26 · FBM $7.24 · FBA $2.02 더 · FBM margin 24.1% / ROI 82.7%",
                  page.inner_text("#fbaProfit") == "$9.26" and page.inner_text("#fbmProfit") == "$7.24"
                  and "FBA keeps $2.02 more" in page.inner_text("#fbaVsFbm")
                  and page.inner_text("#fbmMargin") == "24.1%" and page.inner_text("#fbmRoi") == "82.7%",
                  (page.inner_text("#fbaProfit"), page.inner_text("#fbmProfit"), page.inner_text("#fbaVsFbm")))
            check("ui.default_verdict", "ACoS 판정 문구: 10.0% ACoS → nets $9.26 · BEP ACoS 40.9% · BEP ROAS 2.45×",
                  "nets $9.26" in page.inner_text("#acosVerdict") and "40.9%" in page.inner_text("#acosVerdict")
                  and "before it breaks even" in page.inner_text("#acosVerdict"), page.inner_text("#acosVerdict"))
            check("ui.default_nowarning", "기본값(10×8×2in·12oz)은 경고 없음", page.is_hidden("#calcWarning"))

            # breakdown bars
            rows = page.locator("#breakdownBars .brow")
            check("ui.bars_count", "브레이크다운 수평 막대 6개", rows.count() == 6, rows.count())
            bkeys = [rows.nth(i).get_attribute("data-key") for i in range(rows.count())]
            check("ui.bars_keys", "막대 key = referral → fulfillment → storage → cogs → ads → profit",
                  bkeys == ["referral", "fulfillment", "storage", "cogs", "ads", "profit"], bkeys)
            bvals = [rows.nth(i).locator(".brow-val").inner_text() for i in range(rows.count())]
            check("ui.bars_vals", "막대 금액 = $4.50 · $4.41 · $0.07 · $8.75 · $3.00 · $9.26",
                  bvals == ["$4.50", "$4.41", "$0.07", "$8.75", "$3.00", "$9.26"], bvals)
            widths = [rows.nth(i).locator(".brow-fill").get_attribute("style") for i in range(rows.count())]
            check("ui.bars_widths", "막대 폭이 판매가($29.99) 대비 비율 (referral 15%→width 15%)",
                  all("width:" in w for w in widths) and "width:15%" in widths[0] and "width:15%" in widths[1]
                  and "width:29%" in widths[3] and "width:10%" in widths[4] and "width:31%" in widths[5], widths)

            # ---------- Python reference vs JS for many cases ----------
            cases = []
            for cat in ["home-kitchen", "beauty", "grocery", "clothing", "electronics-accessories", "furniture",
                        "compact-appliances", "jewelry", "watches", "automotive", "computers", "media", "tires",
                        "fullsize-appliances", "everything-else"]:
                for price in [8.99, 10.00, 15.00, 20.00, 29.99, 50.00, 50.01, 120.00, 300.00, 1600.00]:
                    cases.append((price, cat))
            mismatches = []
            for (price, cat) in cases:
                inp = {"price": price, "cogs": 5, "inbound": 0.5, "category": cat, "customRate": 15,
                       "size": "small", "weightOz": 6, "period": "y2027", "dimL": 6, "dimW": 4, "dimH": 0.5,
                       "months": 1, "season": "offpeak", "storageAge": 0, "fbmCost": 5, "acos": 10}
                js = page.evaluate("(i) => window.FBALedger.calcAll(i)", inp)
                exp = ref_referral(cat, price)
                if abs(js["ref"]["fee"] - exp) > 0.001:
                    mismatches.append((price, cat, js["ref"]["fee"], exp))
            check("calc.referral_reference", f"referral fee 독립모델 일치 {len(cases)}케이스 (밴드 경계 $10/$15/$20/$50/$100/$200/$250/$300/$1500)",
                  not mismatches, mismatches[:6])

            # fulfillment grid: sizes x periods x bands x weights x price bands
            ful_mis = []
            weights_small = [0.5, 2, 2.1, 4, 6, 8, 10, 12, 14, 15, 16]
            weights_large = [1, 4, 4.1, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 49, 52, 53, 100, 200, 320]
            for period in ["y2027", "peak2026"]:
                for price in [9.99, 10, 30, 50, 50.01]:
                    for cat in ["home-kitchen", "automotive"]:
                        for w in weights_small:
                            inp = {"price": price, "cogs": 0, "inbound": 0, "category": cat, "customRate": 15,
                                   "size": "small", "weightOz": w, "period": period, "dimL": 6, "dimW": 4, "dimH": 0.5,
                                   "months": 0, "season": "offpeak", "storageAge": 0, "fbmCost": 5, "acos": 0}
                            js = page.evaluate("(i) => window.FBALedger.calcAll(i)", inp)
                            rf2 = ref_fulfillment(period, "small", w, price, cat)
                            if abs(js["ful"]["rate"] - rf2["rate"]) > 0.001 or abs(js["ful"]["total"] - rf2["total"]) > 0.001:
                                ful_mis.append(("small", period, price, cat, w, js["ful"]["rate"], rf2["rate"]))
                        for w in weights_large:
                            inp = {"price": price, "cogs": 0, "inbound": 0, "category": cat, "customRate": 15,
                                   "size": "large", "weightOz": w, "period": period, "dimL": 10, "dimW": 8, "dimH": 2,
                                   "months": 0, "season": "offpeak", "storageAge": 0, "fbmCost": 5, "acos": 0}
                            js = page.evaluate("(i) => window.FBALedger.calcAll(i)", inp)
                            rf2 = ref_fulfillment(period, "large", w, price, cat)
                            if abs(js["ful"]["rate"] - rf2["rate"]) > 0.001 or abs(js["ful"]["total"] - rf2["total"]) > 0.001:
                                ful_mis.append(("large", period, price, cat, w, js["ful"]["rate"], rf2["rate"]))
            check("calc.fulfillment_reference", "fulfillment rate 독립모델 일치 (small/large × 2 rate cards × 5 price bands × 15·20 weights)",
                  not ful_mis, ful_mis[:6])

            # storage grid
            st_mis = []
            for age in range(5):
                for season in ["offpeak", "peak"]:
                    for months in [0, 1, 2.5, 12]:
                        inp = {"price": 30, "cogs": 0, "inbound": 0, "category": "home-kitchen", "customRate": 15,
                               "size": "large", "weightOz": 12, "period": "y2027", "dimL": 10, "dimW": 8, "dimH": 2,
                               "months": months, "season": season, "storageAge": age, "fbmCost": 5, "acos": 0}
                        js = page.evaluate("(i) => window.FBALedger.calcAll(i)", inp)
                        exp = ref_storage(age, season, 160 / 1728.0, months)
                        if abs(js["stor"]["fee"] - exp) > 0.001:
                            st_mis.append((age, season, months, js["stor"]["fee"], exp))
            check("calc.storage_reference", "storage fee 독립모델 일치 (5 age bands × 2 seasons × 4 months, +$1.62 peak)", not st_mis, st_mis[:5])

            # full pipeline reference for several scenarios
            full_mis = []
            scenarios = [
                (29.99, 8.0, 0.75, "home-kitchen", "large", 12, "y2027", (10, 8, 2), 1, "offpeak", 0, 6.5, 10),
                (9.99, 2.0, 0.3, "beauty", "small", 3, "y2027", (6, 4, 0.5), 2, "peak", 0, 4.0, 25),
                (9.99, 2.0, 0.3, "automotive", "small", 3, "y2027", (6, 4, 0.5), 2, "peak", 0, 4.0, 25),
                (49.99, 12.0, 1.0, "electronics-accessories", "large", 25, "peak2026", (12, 9, 3), 1.5, "peak", 1, 8.0, 12),
                (120.0, 40.0, 2.0, "furniture", "large", 100, "y2027", (20, 15, 10), 3, "offpeak", 2, 25.0, 8),
                (15.0, 3.0, 0.4, "clothing", "small", 1, "y2027", (8, 5, 0.5), 0.5, "offpeak", 0, 4.5, 30),
            ]
            for sc in scenarios:
                (price, cogs, inbound, cat, size, weight, period, dims, months, season, age, fbm, acos) = sc
                inp = {"price": price, "cogs": cogs, "inbound": inbound, "category": cat, "customRate": 15,
                       "size": size, "weightOz": weight, "period": period, "dimL": dims[0], "dimW": dims[1], "dimH": dims[2],
                       "months": months, "season": season, "storageAge": age, "fbmCost": fbm, "acos": acos}
                js = page.evaluate("(i) => window.FBALedger.calcAll(i)", inp)
                rf2 = ref_all(price, cogs, inbound, cat, size, weight, period, dims, months, season, age, fbm, acos)
                for jk, rk in [("referral", None)]:
                    pass
                pairs = [(js["ref"]["fee"], rf2["referral"]), (js["ful"]["total"], rf2["ful_total"]),
                         (js["stor"]["fee"], rf2["storage"]), (js["net"], rf2["net"]), (js["fbaProfitPre"], rf2["pre"]),
                         (js["adSpend"], rf2["ad"]), (js["fbmNet"], rf2["fbm_net"])]
                for (a, b) in pairs:
                    if abs(a - b) > 0.001:
                        full_mis.append((sc[:5], a, b))
            check("calc.full_reference", "전체 파이프라인 독립모델 일치 6시나리오 (referral·fulfillment·storage·ads·net·FBM)",
                  not full_mis, full_mis[:6])

            # ---------- UI scenarios ----------
            def set_inputs(**kw):
                ids = {"price": "salePrice", "cogs": "productCost", "inbound": "inboundCost", "category": "category",
                       "size": "sizeTier", "weight": "weightOz", "period": "ratePeriod", "dimL": "dimL", "dimW": "dimW",
                       "dimH": "dimH", "months": "storageMonths", "season": "storageSeason", "age": "storageAge",
                       "fbm": "fbmCost", "acos": "acos", "custom": "customRate"}
                for k, v in kw.items():
                    el = "#" + ids[k]
                    if k in ("category", "size", "period", "season", "age"):
                        page.select_option(el, str(v))
                    else:
                        page.fill(el, str(v))
                page.wait_for_timeout(180)

            # under $10 Low-Price FBA shift (2027, automotive)
            set_inputs(price=9.99, cogs=2, inbound=0.3, category="automotive", size="small", weight=3, period="y2027",
                       dimL=6, dimW=4, dimH=0.5, months=0, season="offpeak", age=0, fbm=4, acos=0)
            check("ui.lowprice_shift", "2027: Automotive $9.99 → under-$10 할인 배제 → $10–$50 밴드 $3.78 + 경고 표시",
                  page.inner_text("#fulfillmentBase") == "$3.78" and page.is_visible("#calcWarning")
                  and "Low-Price FBA" in page.inner_text("#calcWarning"),
                  (page.inner_text("#fulfillmentBase"), page.inner_text("#calcWarning")))

            set_inputs(price=9.99, cogs=2, inbound=0.3, category="home-kitchen", size="small", weight=3, period="y2027",
                       dimL=6, dimW=4, dimH=0.5, months=0, season="offpeak", age=0, fbm=4, acos=0)
            check("ui.under10_kept", "2027: Home & Kitchen $9.99 → under-$10 밴드 $2.72 그대로",
                  page.inner_text("#fulfillmentBase") == "$2.72" and page.is_hidden("#calcWarning"),
                  (page.inner_text("#fulfillmentBase"), page.inner_text("#calcWarning")))

            set_inputs(price=9.99, cogs=2, inbound=0.3, category="automotive", size="small", weight=3, period="peak2026",
                       dimL=6, dimW=4, dimH=0.5, months=0, season="offpeak", age=0, fbm=4, acos=0)
            check("ui.peak_keeps_under10", "2026 holiday peak: Automotive $9.99 → under-$10 밴드 $2.68 (축소는 2027부터)",
                  page.inner_text("#fulfillmentBase") == "$2.68" and not page.is_visible("#calcWarning"),
                  (page.inner_text("#fulfillmentBase"),))

            set_inputs(price=30, cogs=5, inbound=0.5, category="home-kitchen", size="large", weight=12, period="y2027",
                       dimL=10, dimW=8, dimH=2, months=0, season="offpeak", age=0, fbm=6.5, acos=10)
            check("ui.peak_switch", "rate period 전환 시 peak2026: large 8+12 oz mid $4.48 + 0.16 = $4.64",
                  (set_inputs(period="peak2026") or True) and page.inner_text("#fulfillmentBase") == "$4.48"
                  and page.inner_text("#fulfillmentFee") == "$4.64", page.inner_text("#fulfillmentFee"))

            set_inputs(period="y2027", price=60, cogs=10, inbound=1, category="furniture", size="large", weight=4,
                       dimL=12, dimW=9, dimH=3, months=2, season="peak", age=0, fbm=12, acos=15)
            check("ui.over50_band", "Over $50 밴드: Furniture $60 → 15% $9.00 · large ≤4oz $4.35+0.15=$4.50 · 성수기 보관 0.1875cuft×2.40×2=$0.90",
                  page.inner_text("#priceBandLabel") == "Over $50 band" and page.inner_text("#referralFee") == "$9.00"
                  and page.inner_text("#fulfillmentFee") == "$4.50" and page.inner_text("#storageFee") == "$0.90",
                  (page.inner_text("#referralFee"), page.inner_text("#fulfillmentFee"), page.inner_text("#storageFee")))

            set_inputs(price=29.99, cogs=8, inbound=0.75, category="home-kitchen", size="small", weight=18,
                       period="y2027", dimL=6, dimW=4, dimH=0.5, months=0, season="offpeak", age=0, fbm=6.5, acos=10)
            check("ui.weight_limit", "Small standard 18oz → 16oz 한도 경고 + top band(`$4.32`) 사용",
                  page.is_visible("#calcWarning") and "16 oz" in page.inner_text("#calcWarning")
                  and page.inner_text("#fulfillmentBase") == "$4.32",
                  (page.inner_text("#calcWarning"), page.inner_text("#fulfillmentBase")))

            set_inputs(price=29.99, cogs=8, inbound=0.75, category="home-kitchen", size="large", weight=100,
                       period="y2027", dimL=10, dimW=8, dimH=2, months=0, season="offpeak", age=0, fbm=6.5, acos=10)
            check("ui.extra_4oz", "Large 100oz → 3lb 초과분 52oz = 13×4oz → $7.16 + $1.04 = $8.20",
                  page.inner_text("#fulfillmentBase") == "$8.20", page.inner_text("#fulfillmentBase"))

            set_inputs(price=29.99, cogs=8, inbound=0.75, category="home-kitchen", size="large", weight=12,
                       period="y2027", dimL=20, dimW=15, dimH=10, months=1, season="offpeak", age=0, fbm=6.5, acos=10)
            check("ui.dim_warning", "Large standard 치수 초과(20×15×10) → 경고 표시",
                  page.is_visible("#calcWarning") and "dimensions" in page.inner_text("#calcWarning").lower(),
                  page.inner_text("#calcWarning"))

            # ACoS scenarios
            set_inputs(price=29.99, cogs=8, inbound=0.75, category="home-kitchen", size="large", weight=12,
                       period="y2027", dimL=10, dimW=8, dimH=2, months=1, season="offpeak", age=0, fbm=6.5, acos=50)
            check("ui.acos_loss", "ACoS 50% > BEP 40.9% → 손실 문구 + is-loss 스타일",
                  "loses" in page.inner_text("#acosVerdict") and "-$" in page.inner_text("#netProfit")
                  and "is-loss" in page.get_attribute("#acosVerdict", "class"),
                  (page.inner_text("#netProfit"), page.inner_text("#acosVerdict")))
            check("ui.loss_bar", "손실 시 profit 막대 is-loss(빨강) 클래스",
                  "is-loss" in page.locator(".brow[data-key='profit']").get_attribute("class"))

            set_inputs(acos=10)
            # slider sync
            page.fill("#acos", "20"); page.wait_for_timeout(120)
            check("ui.slider_sync", "ACoS 입력 → 슬라이더 동기화 · Ad spend $6.00",
                  page.input_value("#acosRange") == "20" and page.inner_text("#adSpend") == "$6.00",
                  (page.input_value("#acosRange"), page.inner_text("#adSpend")))
            page.evaluate("() => { const r = document.getElementById('acosRange'); r.value = 5; r.dispatchEvent(new Event('input', {bubbles:true})); }")
            page.wait_for_timeout(120)
            check("ui.slider_drive", "슬라이더 → ACoS 입력 반영 · ads $1.50",
                  page.input_value("#acos") == "5" and page.inner_text("#adSpend") == "$1.50",
                  (page.input_value("#acos"), page.inner_text("#adSpend")))

            # custom rate
            page.select_option("#category", "custom"); page.wait_for_timeout(120)
            page.fill("#customRate", "7"); page.wait_for_timeout(150)
            check("ui.custom_rate", "Custom 7% → referral fee 표시 + $2.10 (7% of $29.99 → $2.10)",
                  page.is_visible("#customRateField") and page.inner_text("#referralRateLabel") == "7% custom"
                  and page.inner_text("#referralFee") == "$2.10",
                  (page.inner_text("#referralRateLabel"), page.inner_text("#referralFee")))

            # query sync & copy
            page.select_option("#category", "home-kitchen"); page.wait_for_timeout(150)
            check("ui.query_sync", "입력 변경 시 URL 쿼리 동기화 (price·cat·size·oz·period)",
                  "price=29.99" in page.url and "cat=home-kitchen" in page.url and "size=large" in page.url
                  and "oz=12" in page.url and "period=y2027" in page.url, page.url)
            page.click("#copyBtn"); page.wait_for_timeout(200)
            check("ui.copy", "Copy results 버튼 → 상태 문구", page.inner_text("#copyStatus").strip() != "")
            page.reload(wait_until="load"); page.wait_for_timeout(300)
            check("ui.query_restore", "새로고침 후에도 쿼리 값 복원(대형·12oz)",
                  page.input_value("#sizeTier") == "large" and page.input_value("#weightOz") == "12"
                  and page.input_value("#acos") == "5")

            # screenshots
            page.fill("#acos", "10"); page.wait_for_timeout(180)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"), full_page=False)
            page.locator("#resultCard").screenshot(path=os.path.join(PREVIEWS, "result.png"))
            page.locator("#compareCard").screenshot(path=os.path.join(PREVIEWS, "compare.png"))
            page.locator("#breakdownCard").screenshot(path=os.path.join(PREVIEWS, "breakdown.png"))
            page.screenshot(path=os.path.join(PREVIEWS, "desktop_full.png"), full_page=True)
            page.locator("#everbeeTip").screenshot(path=os.path.join(PREVIEWS, "everbee_inset.png"))
            page.locator("#listingPullCard").screenshot(path=os.path.join(PREVIEWS, "listingpull_card.png"))

            # ---------- promo links (markup in page, external requests blocked? links not clicked) ----------
            check("promo.everbee_link", "EverBee 링크: href·target _blank·rel sponsored noopener",
                  page.get_attribute("#everbeeLink", "href") == EVERBEE_URL
                  and page.get_attribute("#everbeeLink", "target") == "_blank"
                  and page.get_attribute("#everbeeLink", "rel") == "sponsored noopener")
            check("promo.everbee_disclosure", "제휴 고지 11px 회색 캡션 + 문구 일치",
                  page.inner_text("#affiliateDisclosure") == DISCLOSURE
                  and page.evaluate("() => getComputedStyle(document.querySelector('#affiliateDisclosure')).fontSize") == "11px")
            check("promo.listingpull", "ListingPull Pro 링크 $9.99 · Gumroad",
                  page.get_attribute("#listingPullLink", "href") == LISTINGPULL_URL
                  and "$9.99" in page.inner_text("#listingPullCard"))

            check("a2hs.api", "window.A2HS 로드 + 버튼 1개 표시 (영문 'Add to Home Screen')",
                  page.evaluate("() => !!window.A2HS && typeof window.A2HS.open === 'function'")
                  and page.locator(".a2hs-btn").count() == 1 and page.is_visible(".a2hs-btn")
                  and "Add to Home Screen" in page.inner_text(".a2hs-btn"))

            check("desktop.console", "데스크톱 콘솔 에러 0", not tracker.console_errors, tracker.console_errors[:4])
            check("desktop.pageerror", "데스크톱 페이지 예외 0", not tracker.page_errors, tracker.page_errors[:4])
            check("desktop.external", "외부 요청 0 (로컬 서버만)", not tracker.external_requests, tracker.external_requests[:4])
            check("desktop.failed", "실패 요청 0", not tracker.failed_requests, tracker.failed_requests[:4])
            ctx.close()

            # ===================== Mobile 390 =====================
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="en-US")
            mp = mctx.new_page()
            mtracker = ConsoleTracker(origin); mtracker.attach(mp, "mobile")
            mp.goto(base + "/", wait_until="load")
            mp.wait_for_timeout(300)
            no_overflow(mp, "desktop_390")
            mp.screenshot(path=os.path.join(PREVIEWS, "mobile_landing.png"))
            mp.locator("#resultCard").screenshot(path=os.path.join(PREVIEWS, "mobile_result.png"))
            mp.locator("#breakdownCard").screenshot(path=os.path.join(PREVIEWS, "mobile_breakdown.png"))
            heights = mp.evaluate("""() => [...document.querySelectorAll('.btn, input[type=number], select')].filter(e => e.offsetParent !== null).map(e => Math.round(e.getBoundingClientRect().height))""")
            check("mobile.touch_targets", "입력·버튼 터치 고려 높이 44px 이상", all(h >= 44 for h in heights) and len(heights) >= 8,
                  (min(heights) if heights else None, len(heights)))
            check("mobile.table_scroll", "요금 표는 내부 가로 스크롤(페이지 가로 넘침 없음)",
                  mp.evaluate("() => { const t = document.querySelector('.table-scroll'); return t.scrollWidth > t.clientWidth && t.clientWidth <= 390; }"))
            check("mobile.console", "모바일 콘솔 에러 0", not mtracker.console_errors, mtracker.console_errors[:4])
            check("mobile.pageerror", "모바일 페이지 예외 0", not mtracker.page_errors, mtracker.page_errors[:4])
            mctx.close()

            # ===================== Mobile 320 =====================
            tctx = browser.new_context(viewport={"width": 320, "height": 700}, device_scale_factor=2, locale="en-US")
            tp = tctx.new_page()
            tt = ConsoleTracker(origin); tt.attach(tp, "mobile320")
            tp.goto(base + "/", wait_until="load")
            tp.wait_for_timeout(300)
            no_overflow(tp, "320")
            tp.screenshot(path=os.path.join(PREVIEWS, "mobile_320.png"))
            check("mobile320.console", "320px 콘솔 에러 0", not tt.console_errors and not tt.page_errors, (tt.console_errors + tt.page_errors)[:3])
            tctx.close()

            # ---------- previews ----------
            from PIL import Image
            og_path = os.path.join(PREVIEWS, "og.png")
            im = Image.open(og_path)
            check("preview.og", "OG 이미지 previews/og.png (1200×630)", im.size == (1200, 630) and os.path.getsize(og_path) > 8000, f"{im.size} {os.path.getsize(og_path)}b")
            for f in ["landing.png", "result.png", "compare.png", "breakdown.png", "desktop_full.png",
                      "everbee_inset.png", "listingpull_card.png", "mobile_landing.png", "mobile_result.png",
                      "mobile_breakdown.png", "mobile_320.png"]:
                check("preview." + f.replace(".", "_"), f"스크린샷 previews/{f}",
                      os.path.exists(os.path.join(PREVIEWS, f)) and os.path.getsize(os.path.join(PREVIEWS, f)) > 3000)

            browser.close()
    finally:
        try:
            proc.terminate()
        except Exception:
            pass

    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    metrics["passed"] = passed; metrics["total"] = total
    report = {"tool": "amazon-fba-fee-calc", "date": TODAY, "passed": passed, "total": total,
              "failed": [r for r in results if not r["ok"]], "results": results, "metrics": metrics}
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(f"\n== {passed}/{total} passed ==")
    for r in results:
        if not r["ok"]:
            print("FAILED:", r["id"], r["name"], "::", r["detail"])
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
