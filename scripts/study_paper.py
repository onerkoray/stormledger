"""Render the four-page research draft using local published tables."""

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
    parts = [
        '<svg viewBox="0 0 630 285" font-family="Inter" font-size="11" fill="#192c42" role="img" aria-label="All ten pairs show smaller separation">'
    ]

    def x(n):
        return 196 + (70 + float(n)) * 5.15

    for tick in range(-70, 1, 10):
        c = x(tick)
        parts.append(
            f'<path d="M{c},21V277" stroke="#d4deed"/><text text-anchor="middle" y="14" x="{c}">{tick}</text>'
        )
    parts.append(
        '<text x="4" y="14">Basin and pair</text><text x="624" y="14" text-anchor="end">Δ km</text>'
    )
    for i, row in enumerate(
        sorted(rows("pair_sensitivity"), key=lambda r: float(r["delta"]))
    ):
        y = i * 25 + 36
        group = (
            row["basin"]
            + " · "
            + row["pair"].replace("~", " / ").replace("_", " ").upper()
        )
        parts.append(f"""<text x="4" y="{y + 4}">{group}</text>
        <line x1="{x(row["low3"])}" x2="{x(row["high3"])}" y1="{y}" y2="{y}" stroke="#2446a0" stroke-width="1.8"/>
        <circle cx="{x(row["delta"])}" cy="{y}" r="4" fill="#2446a0"/>
        <circle cx="{x(row["capped"])}" cy="{y}" r="3.5" fill="white" stroke="#b76318" stroke-width="1.8"/>
        <text x="624" y="{y + 4}" text-anchor="end">{fmt(row["delta"])}</text>""")
    return "".join(parts) + "</svg>"


native = []
for scope, label in zip(
    ["all_tracks", "main", "case"],
    ["All track roles", "Main track only", "WP case with HKO"],
    strict=True,
):
    rr = [r for r in rows("source_agreement") if r["scope"] == scope]
    native.append(
        [
            label,
            *[
                f"{sum(int(r[k]) for r in rr):,}"
                for k in ["archive", "utc", "position", "full_match"]
            ],
        ]
    )
values = {
    "plot": chart(),
    "native": table(
        ["NOAA subset", "Rows", "UTC", "UTC + position", "All fields"], native
    ),
    "cases": table(
        ["WP Tokyo / HKO", "1980–1994", "1995–2009", "2010–2024", "Change"],
        [
            [title, *[fmt(r[k]) for k in ["early", "middle", "late", "delta"]]]
            for title, r in zip(
                ["As archived", "100 km cap", "Six-hourly times", "Exact Tokyo match"],
                rows("case_sensitivity")[:4],
                strict=True,
            )
        ],
    ),
    "mix": table(
        ["Grouping", "Strata", "Within", "Mix", "Total"],
        [
            [label, r["strata"], *[fmt(r[k]) for k in ["within", "mix", "delta"]]]
            for label, r in zip(
                ["Grade", "Grade × latitude"], rows("composition"), strict=True
            )
        ],
    ),
}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/study.html").as_uri())
    page.emulate_media(media="print")
    page.add_style_tag(
        content="body{font-size:11.3pt;line-height:1.4} h2{font-size:23.5pt} header{padding-bottom:20px}h3{margin-top:13px} figure{margin-top:11px} table{margin:10px 0} td,th{padding:5px 7px}"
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
        path=root / "public/study.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
