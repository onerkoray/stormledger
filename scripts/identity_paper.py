"""Print Note 05 from the released identity tables."""

import os
from datetime import datetime
from playwright.sync_api import sync_playwright
from identity import read, root

edges = list(read(root / "data", "edges"))


def graph():
    svg = (
        '<svg viewBox="0 0 640 224" font-family="Inter" font-size="11" fill="#293b5b">'
    )
    for i, (key, sid, title) in enumerate(
        [
            ("old_sid", "2018136N11054", "North Indian · May 2018"),
            ("new_sid", "2021025S14138", "South Pacific · January–February 2021"),
        ]
    ):
        group = sorted((r for r in edges if r[key] == sid), key=lambda r: r["first"])
        start, end = [
            datetime.fromisoformat(l(r[f] for r in group))
            for f, l in [("first", min), ("last", max)]
        ]

        def x(t):
            return 157 + 375 * (datetime.fromisoformat(t) - start) / (end - start)

        top = 14 + 96 * i
        svg += f'<text x="0" y="{top}" fill="#284cac" font-weight="630">{title}</text>'
        for j, r in enumerate(group):
            y = top + 20 + j * 29
            color = "#ab501b" if r["old_sid"] == r["new_sid"] else "#284cac"
            name = r["new_name"] if not i else r["old_sid"]
            svg += f'<text x="0" y="{y + 5}">{name}</text><rect x="157" y="{y - 6}" width="375" height="13" rx="3" fill="#eef1f8"/><rect x="{x(r["first"])}" width="{x(r["last"]) - x(r["first"])}" y="{y - 6}" height="13" rx="3" fill="{color}"/><text x="630" y="{y + 5}" text-anchor="end">{r["common"]} positions</text>'
    return svg + "</svg>"


rows = list(read(root / "data", "replay"))
codes = [r for r in rows if r["status"] == "corroborated"]
roles = {r["sid"] for r in read(root / "data", "cases") if r["other_role"]}
strict = [
    r
    for r in codes
    if r["grade"] == "strict" and not {r["old_sid"], r["new_sid"]} & roles
]
table = (
    "<tr>"
    + "".join(
        f"<th>{v}</th>"
        for v in ("Rule", "Pairs", "Added matches", "Added changes", "Overall share")
    )
    + "</tr>"
)
for label, items in [
    ("Original IDs", []),
    ("Conservative", strict),
    ("Track + ATCF", codes),
    ("All candidates", rows),
]:
    m, c = [sum(int(r[k]) for r in items) for k in ["matched", "changed"]]
    table += (
        "<tr>"
        + "".join(
            f"<td>{v}</td>"
            for v in (
                label,
                len({r["old_sid"] for r in items}),
                f"{m:,}",
                f"{c:,}",
                f"{100 * (1474 + c) / (665148 + m):.3f}%",
            )
        )
        + "</tr>"
    )
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/identity.html").as_uri())
    page.emulate_media(media="print")
    for name, body in [("graph", graph()), ("scenarios", table)]:
        page.locator("#" + name).evaluate("(el,v)=>el.innerHTML=v", body)
    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Footer clearance", gaps)
    if min(gaps) < 10:
        raise ValueError("Layout overflow")
    page.pdf(
        path=root / "public/identity.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
