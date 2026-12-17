"""Render the historical regime study using local published tables."""

import csv
import json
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


events = {
    e["series"]: e for e in json.loads((root / "data/regime_events.json").read_text())
}
radii = rows("regime_radii")
history = {r["series"]: r for r in rows("regime_history")}


def chart():
    s = [
        '<svg viewBox="0 0 630 156" role="img" aria-label="Positive Atlantic maximum wind radius" font-family="Inter" font-size="11" fill="#3f5266">'
    ]
    for v in (0, 25, 50, 75, 100):
        y = 128 - v * 1.16
        s.append(
            f'<text text-anchor="end" x="34" y="{y + 4}">{v}%</text><path d="M39 {y}H625" stroke="#dce2eb"/>'
        )
    path = []
    for i, r in enumerate(r for r in radii if r["series"] == "atlrmw"):
        x = 47 + 12.9 * i
        a, b = [
            116 * (int(r["both"]) + int(r[k])) / int(r["paired"])
            for k in ("archive_only", "native_only")
        ]
        path.append(f"{x},{128 - b}")
        s.append(
            f'<rect x="{x - 5}" y="{128 - a}" width="10" height="{a}" fill="#4973c6"/>'
        )
        if i % 5 == 0 or i == 44:
            s.append(f'<text x="{x}" y="147" text-anchor="middle">{r["year"]}</text>')
    return (
        "".join(s)
        + '<path d="M569 5V132" stroke="#171c32" stroke-dasharray="3 2"/><polyline points="'
        + " ".join(path)
        + '" stroke="#c96500" stroke-width="2.2" fill="none"/></svg>'
    )


cross = []
for k, name in zip(
    ("atl34", "pac34", "atlrmw", "pacrmw"),
    ("Atlantic R34", "Pacific R34", "Atlantic RMW", "Pacific RMW"),
    strict=True,
):
    vals = [
        sum(
            int(r[f])
            for r in radii
            if r["series"] == k and int(r["year"]) < events[k]["start"]
        )
        for f in ("paired", "both", "archive_only", "native_only", "neither")
    ]
    cross.append([name, events[k]["start"], *[f"{v:,}" for v in vals]])
labels = []
for k, label in [
    ("hko", "Hong Kong · ST / SuperT"),
    ("cma", "China · Grades 5 and 6"),
    ("imd", "India · ESCS"),
]:
    r = history[k]
    labels.append(
        [
            label,
            events[k]["start"],
            r["first_positive"],
            f"{int(r['prior_positive']):,}",
            f"{int(r['prior_reports']):,}",
        ]
    )
estimates = []
for k, label in [
    ("tokyo", "Tokyo · hPa"),
    ("reu", "La Réunion · kt"),
    ("bom", "Australia · %"),
]:
    r = next(
        a
        for a in rows("regime_windows")
        if a["series"] == k and a["width"] == "5" and a["weight"] == "storm"
    )
    estimates.append(
        [
            label,
            events[k]["start"] if k != "reu" else "1999–2000",
            *[fmt(r[f]) for f in ("before", "after", "delta")],
            fmt(r["omit_min"]) + " to " + fmt(r["omit_max"]),
        ]
    )
values = {
    "graph": chart(),
    "cross": table(
        ["Measure", "Start", "Paired", "Both", "IBTrACS only", "NHC only", "Neither"],
        cross,
    ),
    "labels": table(
        [
            "Classification",
            "Start",
            "First positive",
            "Earlier positives",
            "Earlier reports",
        ],
        labels,
    ),
    "estimates": table(
        ["Measure", "Transition", "Before", "After", "Change", "Omit one year"],
        estimates,
    ),
}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/regimes.html").as_uri())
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
        path=root / "public/regimes.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
