"""Render the reliability study using local published tables."""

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


def count(r, k):
    return f"{int(r[k]):,}"


def percent(r, k):
    return fmt(r[k]) + "%" if r[k] else "—"


ed = []
native = []
for r in rows("reliability_periods"):
    if r["years"] != "45":
        continue
    name = labels[r["series"]]
    ed.append(
        [
            name,
            count(r, "old_only"),
            count(r, "new_only"),
            count(r, "shared"),
            percent(r, "overlap_pct"),
            count(r, "changed") if int(r["shared"]) else "—",
            percent(r, "changed_pct"),
        ]
    )
    if r["paired"]:
        native.append(
            [
                name,
                count(r, "direct_reports"),
                count(r, "paired"),
                percent(r, "paired_pct"),
                count(r, "same"),
                percent(r, "same_pct"),
            ]
        )
values = {
    "results": table(
        [
            "Diagnostic",
            "Old only",
            "New only",
            "Shared",
            "Overlap",
            "Changed",
            "Change %",
        ],
        ed,
    ),
    "pairs": table(
        ["Diagnostic", "Eligible", "Paired", "Coverage", "Equal", "Agree"], native
    ),
}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/reliability.html").as_uri())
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
        path=root / "public/reliability.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
