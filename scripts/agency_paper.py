"""Render the agency supplement using local published tables."""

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


def chart():
    s = [
        '<svg viewBox="0 0 630 168" role="img" aria-label="La Réunion exact and rounded agreement by year" font-family="Inter" font-size="11" fill="#3f5266">'
    ]
    for n in range(0, 101, 25):
        y = 140 - 1.28 * n
        s.append(
            f'<text text-anchor="end" x="35" y="{y + 4}">{n}%</text><path d="M40 {y}H626" stroke="#dae2ed"/>'
        )
    for i, r in enumerate(a for a in rows("agency_annual") if a["feed"] == "REU"):
        x = 43 + i * 15.3
        for k, c in [("tenth_exact", "#95c9ed"), ("exact", "#253f85")]:
            h = 128 * int(r[k]) / int(r["shared"])
            s.append(
                f'<rect x="{x}" y="{140 - h:.4f}" width="12" height="{h:.4f}" fill="{c}"/>'
            )
        if i % 5 == 0 or i == 37:
            s.append(
                f'<text text-anchor="middle" x="{x + 6}" y="158">{r["year"]}</text>'
            )
    return "".join(s) + "</svg>"


values = {
    "plot": chart(),
    "main": table(
        ["Agency and years", "Agency rows", "IBTrACS", "Shared", "Exact", "At 0.1°"],
        [
            [
                title,
                *[
                    f"{int(r[k]):,}"
                    for k in ("native", "archive", "shared", "exact", "tenth_exact")
                ],
            ]
            for title, r in zip(
                [
                    "HKO · 1985–2024",
                    "La Réunion · 1987–2024",
                    "Atlantic · 1980–2024",
                    "Pacific · 1980–2024",
                ],
                rows("agency_totals"),
                strict=True,
            )
        ],
    ),
    "case": table(
        ["Seasons", "Times", "Both match", "Storms kept", "All · km", "Screened · km"],
        [
            [
                r["start"] + "–" + r["end"],
                f"{int(r['clocks']):,}",
                f"{int(r['both']):,}",
                r["kept_storms"] + " / " + r["storms"],
                fmt(r["raw_km"]),
                fmt(r["kept_km"]),
            ]
            for r in rows("dual_windows")
        ],
    ),
}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/sources.html").as_uri())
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
        path=root / "public/sources.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
