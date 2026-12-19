#!/usr/bin/env python3
"""Optional Read-Only Playwright Multi-Viewport, Safari/iOS UX, Visual Anti-AI, Console & Network Probe.

Automatically invoked by `audit_site.py` when Python `playwright` is installed.
Exits cleanly with code 2 if `playwright` is not installed so `audit_site.py` falls back gracefully
to native `Claude in Chrome` (`claude --chrome`), Playwright MCP, or Antigravity's browser subagent.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit(2)


VIEWPORTS = [
    (320, 568, "mobile-320"),
    (375, 812, "mobile-375"),
    (768, 1024, "tablet-768"),
    (1024, 768, "laptop-1024"),
    (1440, 900, "desktop-1440"),
]


def run_probe(url: str) -> dict:
    fails: list[str] = []
    anti_ai_visual: list[str] = []
    console_errors: list[str] = []
    net_errors: list[str] = []
    metrics_by_vp: dict[str, dict] = {}
    fonts_loaded = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: net_errors.append(f"{resp.status} {resp.url}")
            if resp.status >= 400 and "__nonexistent" not in resp.url and "favicon" not in resp.url
            else None,
        )

        for w, h, label in VIEWPORTS:
            page.set_viewport_size({"width": w, "height": h})
            if label == "mobile-320":
                page.goto(url, wait_until="networkidle", timeout=35000)
            else:
                page.wait_for_timeout(250)

            res = page.evaluate(
                """() => {
                const vw = window.innerWidth, vh = window.innerHeight;
                const overflowX = document.documentElement.scrollWidth - vw;
                const fonts = document.fonts ? document.fonts.size : 0;
                const brokenImgs = [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src')).slice(0, 5);
                const distortedImgs = [...document.images].filter(i => {
                  if (!i.complete || i.naturalWidth < 120 || i.naturalHeight < 120) return false;
                  const r = i.getBoundingClientRect();
                  if (r.width < 60 || r.height < 60) return false;
                  const fit = getComputedStyle(i).objectFit;
                  if (fit === 'cover' || fit === 'contain' || fit === 'scale-down') return false;
                  return Math.abs((i.naturalWidth / i.naturalHeight) - (r.width / r.height)) > 0.28;
                }).map(i => i.getAttribute('src')).slice(0, 5);
                const tinyText = [...document.querySelectorAll('body *')].filter(e => e.children.length === 0 && e.textContent.trim() && e.offsetParent !== null && parseFloat(getComputedStyle(e).fontSize) < 12).length;
                const smallInputs = [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea')]
                  .filter(e => e.offsetParent !== null && parseFloat(getComputedStyle(e).fontSize) < 16).length;
                const h1 = document.querySelector('h1');
                const h1Bottom = h1 ? Math.round(h1.getBoundingClientRect().bottom) : -1;
                const ctas = [...document.querySelectorAll('a[href*="/go/"], a[href*="/out/"], a.btn, button.btn, [class*="cta"], main a, header a, main button')]
                  .filter(e => { const r = e.getBoundingClientRect(); return r.width >= 80 && r.height >= 34 && r.top >= 0; });
                const firstCtaBottom = ctas.length ? Math.round(Math.min(...ctas.map(e => e.getBoundingClientRect().bottom))) : -1;
                const mobileBars = [...document.querySelectorAll('[class*="mobile-bar"], [class*="sticky-bar"], [class*="bottom-bar"]')]
                  .filter(e => e.offsetParent !== null && getComputedStyle(e).display !== 'none').length;
                const gradientHeadings = [...document.querySelectorAll('h1, h2, h3, h1 span, h2 span')]
                  .filter(e => {
                    const cs = getComputedStyle(e);
                    return (cs.backgroundClip === 'text' || cs.webkitBackgroundClip === 'text') && cs.backgroundImage && cs.backgroundImage.includes('gradient');
                  }).length;
                const pillBadges = [...document.querySelectorAll('span, div, a, button')]
                  .filter(e => {
                    if (e.offsetParent === null) return false;
                    const r = e.getBoundingClientRect();
                    if (r.height < 16 || r.height > 44 || r.width > 260) return false;
                    return parseFloat(getComputedStyle(e).borderTopLeftRadius) >= 999;
                  }).length;
                return { vw, vh, overflowX, fonts, brokenImgs, distortedImgs, tinyText, smallInputs, h1Bottom, firstCtaBottom, mobileBars, gradientHeadings, pillBadges, pageHeight: document.documentElement.scrollHeight };
                }"""
            )
            metrics_by_vp[label] = res
            fonts_loaded = max(fonts_loaded, res.get("fonts", 0))

            if res["overflowX"] > 1:
                fails.append(f"{w}px: horizontal overflow +{res['overflowX']}px")
            if label == "mobile-375":
                if res["h1Bottom"] > 812:
                    fails.append(f"375x812: H1 extends below first screen fold ({res['h1Bottom']}px)")
                if res["firstCtaBottom"] > 812:
                    fails.append(f"375x812: primary CTA button below first screen fold ({res['firstCtaBottom']}px)")
                if res["smallInputs"] > 0:
                    fails.append(f"375px: {res['smallInputs']} form controls have font-size < 16px (triggers iOS Safari auto-zoom)")
                if res["tinyText"] > 0:
                    fails.append(f"375px: {res['tinyText']} visible text elements have font-size < 12px")
                if res["pageHeight"] > 18000:
                    fails.append(f"375px: excessive mobile page height {res['pageHeight']}px (>18000px)")
                if res["brokenImgs"]:
                    fails.append(f"Broken images (naturalWidth=0): {res['brokenImgs']}")
            if label == "desktop-1440":
                if res["mobileBars"] > 0:
                    fails.append("1440px: mobile sticky bottom bar is still visible on desktop")
                if res["gradientHeadings"] > 0:
                    anti_ai_visual.append(f"CSS gradient text headings (background-clip: text) x{res['gradientHeadings']}")
                if res["pillBadges"] > 12:
                    anti_ai_visual.append(f"excessive rounded pill badges (border-radius: 9999px) x{res['pillBadges']}")
                if res["distortedImgs"]:
                    anti_ai_visual.append(f"stretched image aspect ratios without object-fit: {res['distortedImgs']}")

        if console_errors:
            fails.append(f"JS Console errors ({len(console_errors)}): {console_errors[:3]}")
        if net_errors:
            fails.append(f"Network HTTP >=400 errors ({len(net_errors)}): {net_errors[:3]}")

        browser.close()

    return {
        "url": url,
        "fonts_loaded": fonts_loaded,
        "console_errors": console_errors[:15],
        "network_errors": net_errors[:15],
        "viewports": metrics_by_vp,
        "fails": fails,
        "anti_ai_visual": anti_ai_visual,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    data = run_probe(args.url)
    pathlib.Path(args.out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
