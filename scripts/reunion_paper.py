"""Render the La Réunion study using local published tables."""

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


annual = rows("reunion_results")[:-1]


def chart():
    parts = [
        '<svg viewBox="0 0 630 156" role="img" aria-label="Agreement in each year" font-family="Inter" font-size="11" fill="#3f5266">'
    ]
    for i in [0, 25, 50, 75, 100]:
        y = 130 - 1.18 * i
        parts.append(
            f'<text x="34" y="{y + 4}" text-anchor="end">{i}%</text><path d="M39 {y}H627" stroke="#dae2ed"/>'
        )
    for i, r in enumerate(annual):
        x = 43 + i * 15.3
        for k, c in [
            ("shared", "#e8bd80"),
            ("rounded", "#95c9ed"),
            ("exact", "#253f85"),
        ]:
            h = int(r[k]) / int(r["shared"]) * 118
            parts.append(
                f'<rect x="{x}" y="{130 - h}" height="{h}" width="13" fill="{c}"/>'
            )
        if i in (0, 5, 10, 15, 20, 25, 30, 34, 37):
            parts.append(
                f'<text x="{x + 6}" y="147" text-anchor="middle">{r["year"]}</text>'
            )
    return "".join(parts) + "</svg>"


counts = []
for start, end in ((1987, 1998), (1999, 2000), (2001, 2024), (1987, 2024)):
    a = [r for r in annual if start <= int(r["year"]) <= end]
    v = {
        k: f"{sum(int(r[k]) for r in a):,}"
        for k in ("shared", "exact", "rounded", "lower", "residual")
    }
    counts.append(
        [
            f"{start}–{end}",
            v["shared"],
            v["exact"],
            v["rounded"],
            v["residual"],
            v["lower"] + " – " + v["rounded"],
        ]
    )


def signed(x):
    return f"{float(x):.3f}".replace("-", "−")


gaps = []
for r in rows("reunion_windows"):
    gaps.append(
        [
            r["start"] + "–" + r["end"],
            "Screened" if r["sample"] == "screen" else "All",
            f"{int(r['n']):,}",
            *[signed(r[k]) for k in ("gap_100", "gap_110", "change")],
            signed(r["drop_min"]) + " to " + signed(r["drop_max"]),
        ]
    )
values = {
    "graph": chart(),
    "counts": table(
        ["UTC years", "Shared", "Original", "At 0.1°", "Residual", "Range at 0.1°"],
        counts,
    ),
    "gaps": table(
        ["UTC years", "Pairs", "N", "1.00×", "1.10×", "Δ", "Drop one year"], gaps
    ),
}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/reunion.html").as_uri())
    page.emulate_media(media="print")
    page.add_style_tag(
        content="body{font-size:11.3pt;line-height:1.4} h1{font-size:26pt}h2{font-size:23.5pt} article:first-child svg{height:142px} header{padding-bottom:20px}h3{margin-top:13px} figure{margin-top:11px} table{margin:10px 0} td,th{padding:5px 7px}"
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
        path=root / "public/reunion.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
