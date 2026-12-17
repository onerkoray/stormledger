"""Draw public/social.png, the 1200 x 630 card shown when a StormLedger link is shared.

It plots the Tokyo minus Hong Kong pressure difference for Haiyan (2013) from
data/pairs.csv, the explorer's opening example, and states the release coverage counted
from the same file. Needs Playwright with Chromium: python scripts/social.py
"""

import base64
import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
rows, sids, haiyan = 0, set(), []
with (ROOT / "data/pairs.csv").open(encoding="utf8") as f:
    for r in csv.DictReader(f):
        rows += 1
        sids.add(r["sid"])
        if r["sid"] == "2013306N07162" and (r["left"], r["right"]) == ("TOKYO", "HKO"):
            haiyan.append((r["utc"], int(r["delta_hpa"])))
haiyan.sort()
peak = max(abs(d) for _, d in haiyan)
W, H, X0, Y0 = 1056, 230, 0, 115
xs = [X0 + i * W / (len(haiyan) - 1) for i in range(len(haiyan))]
ys = [Y0 - d * (H / 2 - 10) / peak for _, d in haiyan]
path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4"/>' for x, y in zip(xs, ys))
font = lambda n: base64.b64encode((ROOT / "public/assets/fonts" / n).read_bytes()).decode()
mark = (ROOT / "public/assets/mark.svg").read_text(encoding="utf8").replace("<svg", '<svg width="36" height="36"', 1)

html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Inter;src:url(data:font/woff2;base64,{font("inter-latin-wght-normal.woff2")}) format("woff2");font-weight:100 900}}
@font-face{{font-family:Mono;src:url(data:font/woff2;base64,{font("jetbrains-mono-latin-wght-normal.woff2")}) format("woff2")}}
*{{margin:0;box-sizing:border-box}}
body{{width:1200px;height:630px;padding:56px 72px;font-family:Inter;color:#111318;background:#fff;display:flex;flex-direction:column}}
.brand{{display:flex;align-items:center;gap:12px;font-size:24px;font-weight:650;letter-spacing:-.02em}}
.brand small{{font-size:18px;font-weight:450;color:#5e6470}}
h1{{font-size:46px;line-height:1.1;letter-spacing:-.035em;font-weight:650;margin-top:30px;max-width:1000px}}
.chart{{margin-top:auto}}
.cap{{display:flex;justify-content:space-between;font-size:19px;color:#5e6470;margin-bottom:8px}}
.cap b{{font-family:Mono;font-weight:500;color:#111318}}
svg.c path{{fill:none;stroke:#2b47b5;stroke-width:3}}svg.c circle{{fill:#2b47b5}}svg.c line{{stroke:#c4c8d0;stroke-width:1.5}}
.foot{{display:flex;justify-content:space-between;margin-top:14px;font-size:18px;color:#5e6470}}
</style></head><body>
<div class="brand">{mark}StormLedger <small>by Koray Öner</small></div>
<h1>How much do estimates of the same cyclone differ at the same time?</h1>
<div class="chart"><div class="cap"><span>Haiyan 2013 · Tokyo minus Hong Kong central pressure at {len(haiyan)} shared times</span><b>up to {peak} hPa</b></div>
<svg class="c" width="{W}" height="{H}" viewBox="-6 0 {W + 12} {H}"><line x1="0" x2="{W}" y1="{Y0}" y2="{Y0}"/><path d="{path}"/>{dots}</svg></div>
<div class="foot"><span>{len(sids):,} matched storms · {rows:,} same-time comparisons · 1980–2024</span><span>stormledger.korayoner.dev</span></div>
</body></html>"""

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.set_content(html)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(200)
    page.screenshot(path=str(ROOT / "public/social.png"))
    browser.close()
print("Wrote public/social.png", len(sids), rows, len(haiyan), peak)
