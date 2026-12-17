"""Render Note 04 from the published revision tables."""

from source import root
from revisions import read
from playwright.sync_api import sync_playwright
import os

rows = [r for r in read(root / "data", "revision_panel") if r["transition"] == "modern"]


def table(headers, data):
    return (
        "<tr>"
        + "".join(f"<th>{k}</th>" for k in headers)
        + "</tr>"
        + "".join(
            "<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in data
        )
    )


cases = []
values = []
for sid, provider, field in [
    ("2018348S08093", "BOM", "wind"),
    ("1971249N26289", "hurdat_atl", "wind"),
    ("2003034S12117", "BOM", "pressure"),
]:
    r = next(
        r
        for r in rows
        if r["sid"] == sid and r["provider"] == provider and r["metric"] == field
    )
    diff = [int(r[k]) for k in ("common_extreme", "support", "total_extreme")]
    values.append(diff)
    cases.append(
        [
            r["name"].title() + " · " + r["season"],
            r["matched"],
            r["changed"],
            *[f"{i:+}" if i else "0" for i in diff],
        ]
    )
regions = []
for code, name in zip(
    "WP SI NA EP SP NI SA".split(),
    [
        "Western North Pacific",
        "South Indian",
        "North Atlantic",
        "Eastern North Pacific",
        "South Pacific",
        "North Indian",
        "South Atlantic",
    ],
):
    m, c, a, b = [
        sum(int(r[k]) for r in rows if r["basin"] == code)
        for k in ["matched", "changed", "old_only", "new_only"]
    ]
    regions.append([name, f"{m:,}", f"{c:,}", f"{100 * c / m:.3f}%", f"{a + b:,}"])


def figure():
    svg = '<svg viewBox="0 0 640 166" font-family="Inter" font-size="11.5" fill="#243b5a">'
    for i in range(-60, 11, 10):
        x = 523 + 6 * i
        svg += f'<path d="M{x} 11v123" stroke="{"#788799" if i == 0 else "#e2e8f2"}"/><text x="{x}" y="151" text-anchor="middle">{i}</text>'
    for j, (k, n) in enumerate(
        zip(["Common times", "Coverage contribution", "Full change in peak"], values[0])
    ):
        y = 17 + 41 * j
        svg += f'<text x="4" y="{y + 17}">{k}</text><rect x="{523 + 6 * min(n, 0)}" y="{y}" width="{6 * abs(n)}" height="25" fill="{"#284fbd" if n > 0 else "#ae5319"}" rx="2"/><text x="{523 + 6 * n + (9 if n > 0 else -9)}" y="{y + 17}" text-anchor="{"start" if n > 0 else "end"}">{n:+} kt</text>'
    return svg + "</svg>"


with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/revisions.html").as_uri())
    page.emulate_media(media="print")
    for name, body in [
        ("graph", figure()),
        (
            "cases",
            table(
                ["Storm · season", "Shared", "Changed", "Common", "Coverage", "Full"],
                cases,
            ),
        ),
        (
            "regions",
            table(["Basin", "Matched", "Changed", "Share", "One-sided"], regions),
        ),
    ]:
        page.locator("#" + name).evaluate("(el,v)=>el.innerHTML=v", body)

    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Footer clearance", gaps)
    if min(gaps) < 10:
        raise ValueError("Layout overflow")
    page.pdf(
        path=root / "public/revisions.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
