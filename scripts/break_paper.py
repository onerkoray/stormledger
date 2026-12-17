"""Render the structural break study using local published tables."""

import csv
import os

from playwright.sync_api import sync_playwright
from source import root


def rows(name):
    with (root / "data" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def fmt(x):
    return f"{float(x):.2f}".replace("-", "−")


def table(head, body):
    cells = lambda row, t: "<tr>" + "".join(f"<{t}>{c}</{t}>" for c in row) + "</tr>"
    return (
        "<table>"
        + cells(head, "th")
        + "".join(cells(row, "td") for row in body)
        + "</table>"
    )


labels = {
    "hko": "Hong Kong · classes",
    "cma": "China · grades",
    "imd": "India · ESCS",
    "tokyo": "Japan · pressure",
    "reu": "La Réunion · wind",
    "bom": "Australia · method",
    "nadi": "Fiji · coverage",
    "atl34": "Atlantic · R34",
    "pac34": "Pacific · R34",
    "atlrmw": "Atlantic · RMW",
    "pacrmw": "Pacific · RMW",
}


def main_table():
    tests = rows("break_tests")
    profiles = rows("break_profile")
    body = []
    for s in rows("break_summary"):
        k = s["series"]
        peaks = [
            r["year"]
            for r in profiles
            if r["series"] == k and r["weight"] == "storm" and r["maximum"] == "1"
        ]
        probabilities = [
            f"{float(t['holm']):.5f}"
            for t in tests
            if t["series"] == k
            and t["block"] in ("3", "5")
            and t["fixed_end"] == "head"
            and t["weight"] == "storm"
        ]
        date = (
            s["anchor_start"]
            + ("–00" if k == "reu" else "")
            + ("†" if s["anchor_status"] == "outside" else "")
        )
        body.append([labels[k], s["years"], ", ".join(peaks), date, *probabilities])
    return table(
        ["Series", "Years", "Peak years", "Event", "3-year p", "5-year p"], body
    )


def graph():
    a = [
        r for r in rows("break_annual") if r["series"] == "reu" and r["included"] == "1"
    ]
    v = [
        r
        for r in rows("break_profile")
        if r["series"] == "reu" and r["weight"] == "storm"
    ]

    def x(y):
        return 42 + (int(y) - 1981) * 13.4

    def y(w):
        return 9 + (61 - float(w)) * 4.25

    g = [
        '<svg viewBox="0 0 630 151" role="img" aria-label="La Réunion annual winds at CI 4 and rank profile" font-family="Inter" font-size="11" fill="#3f5266">',
        f'<rect x="{x(1999) - 6.7}" y="5" width="26.8" height="122" fill="#f9e4c4"/>',
    ]
    for w in (44, 52, 60):
        g.append(
            f'<text x="30" y="{y(w) + 4}" text-anchor="end">{w}</text><path d="M35 {y(w)}H624" stroke="#d9e4ef"/>'
        )
    points = " ".join(f"{x(r['year'])},{y(r['storm'])}" for r in a)
    g.append(
        f'<polyline points="{points}" fill="none" stroke="#2757af" stroke-width="2"/>'
    )
    for r in a:
        g.append(
            f'<circle cx="{x(r["year"])}" cy="{y(r["storm"])}" r="1.9" fill="#2757af"/>'
        )
    m = max(abs(int(r["u"])) for r in v)
    for r in v:
        h = 37 * abs(int(r["u"])) / m
        c = "#15243a" if r["maximum"] == "1" else "#8eade6"
        g.append(
            f'<rect x="{x(r["year"]) - 5}" y="{127 - h}" width="10" height="{h}" fill="{c}"/>'
        )
    for t in (1981, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2020, 2024):
        g.append(f'<text x="{x(t)}" y="145" text-anchor="middle">{t}</text>')
    return "".join(g) + '<text x="14" y="113">|U|</text></svg>'


cross = []
for k in ("atl34", "pac34", "atlrmw", "pacrmw"):
    a, n = [r for r in rows("break_native") if r["series"] == k]
    cross.append(
        [labels[k], f"{int(n['reports']):,}", a["split"], n["split"], n["side4"]]
    )
values = {
    "results": main_table(),
    "figure": graph(),
    "cross": table(
        ["Measure", "Pairs", "IBTrACS", "HURDAT2", "HURDAT2 · 4 years"], cross
    ),
}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/breaks.html").as_uri())
    page.emulate_media(media="print")
    page.add_style_tag(
        content="body{font-size:11.3pt;line-height:1.4} h1{font-size:26pt}h2{font-size:23.5pt} article:last-child svg{height:142px} header{padding-bottom:20px}h3{margin-top:13px} figure{margin-top:11px} table{margin:10px 0} td,th{padding:5px 7px}"
    )
    for name, body in values.items():
        page.locator("#" + name).evaluate("(el,v)=>el.innerHTML=v", body)
    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Footer clearance", gaps)
    if min(gaps) < 10:
        raise ValueError("Layout overflow")
    page.pdf(
        path=root / "public/breaks.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
