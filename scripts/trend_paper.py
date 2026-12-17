"""Print the trend note from local tables. No network access needed."""

from source import root
from trend import rows
from statistics import fmean
from playwright.sync_api import sync_playwright
import os


def main(r):
    return r["clock"] == "pair" and r["sample"] == "d100" and r["scale"] == "sea93"


def select(stem):
    return [
        r
        for r in rows(root / "data" / ("trend_" + stem + ".csv"))
        if r["basin"] == "WP" and r["left"] == "jtwc_wp" and r["right"] == "TOKYO"
    ]


annual = [r for r in select("annual") if main(r)]
fits = select("fits") + select("starts")
series = sorted([r for r in fits if main(r)], key=lambda s: s["start"])
assert len(fits) == 168 and len(series) == 21
blue = "#234fb4"
gold = "#ab501b"


def graph(scan):
    lo, hi, step, last = (-6, 2, 2, 2000) if scan else (0, 20, 5, 2024)

    def x(t):
        return 36 + 578 * (int(t) - 1980) / (last - 1980)

    def y(v):
        return 26 + 132 * (hi - float(v)) / (hi - lo)

    def coords(values):
        return " ".join(f"{x(t)},{y(v)}" for t, v in values)

    svg = '<svg viewBox="0 0 640 188" font-family="Inter" font-size="10.5" fill="#344768">'
    for v in range(lo, hi + 1, step):
        svg += f'<path d="M36 {y(v)}h578" stroke="{"#708399" if v == 0 else "#dfe6ef"}"/><text x="27" y="{y(v) + 3}" text-anchor="end">{v}</text>'
    for t in range(1980, last + 1, 4):
        svg += f'<text x="{x(t)}" y="177" text-anchor="middle">{t}</text>'
    if scan:
        for mode, fill in [("ci", "#e1e6ef"), ("range", "#789de4")]:
            points = []
            for r in series:
                t = r["start"]
                slopes = [float(q["gap_slope"]) for q in fits if q["start"] == t]
                points.append(
                    (t, r["gap_lo"], r["gap_hi"])
                    if mode == "ci"
                    else (t, min(slopes), max(slopes))
                )
            vs = [(t, l) for t, l, h in points] + [
                (t, h) for t, l, h in reversed(points)
            ]
            svg += f'<polygon points="{coords(vs)}" fill="{fill}"/>'
        svg += f'<path d="M36 {y(0)}h578" stroke="#647890" stroke-dasharray="3 3"/><text x="36" y="13">Gap trend (kt per decade)</text><text x="614" y="13" text-anchor="end">First season of each window</text>'
        pts = [(r["start"], r["gap_slope"]) for r in series]
    else:
        pts = [(r["season"], r["gap_kt"]) for r in annual]
        svg += '<text x="36" y="13">Seasonal gap (kt)</text>'
        for i, col in [(0, blue), (10, gold)]:
            t = 1980 + i
            m = fmean(float(v) for _, v in pts[i:])
            delta = float(series[i]["gap_slope"]) * (2024 - t) / 20
            svg += f'<path d="M{x(t)} {y(m - delta)} L614 {y(m + delta)}" stroke="{col}" stroke-width="2.3" stroke-dasharray="6 3"/><text x="{396 + i * 12}" y="13" fill="{col}">■  {t}–2024 fit</text>'
    col = blue if scan else "#263b56"
    svg += f'<polyline points="{coords(pts)}" stroke="{col}" stroke-width="1.4" fill="none"/>'
    return (
        svg
        + "".join(
            f'<circle cx="{x(t)}" cy="{y(v)}" r="2.45" fill="{col}"/>' for t, v in pts
        )
        + "</svg>"
    )


def fmt(v):
    return f"{float(v):+.2f}".replace("-", "−")


table = (
    "<tr>"
    + "".join(
        "<th>" + k + "</th>"
        for k in ["Seasons", "Storms", "JTWC", "Tokyo", "Gap", "95% interval"]
    )
    + "</tr>"
)
for r in series[::10]:
    table += (
        "<tr>"
        + "".join(
            "<td>" + v + "</td>"
            for v in [
                r["start"] + "–2024",
                f"{int(r['storms']):,}",
                fmt(r["a_slope"]),
                fmt(r["b_slope"]),
                fmt(r["gap_slope"]),
                fmt(r["gap_lo"]) + " to " + fmt(r["gap_hi"]),
            ]
        )
        + "</tr>"
    )
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/trend.html").as_uri())
    page.emulate_media(media="print")
    for name, body in [
        ("gap", graph(False)),
        ("scan", graph(True)),
        ("baseline", table),
    ]:
        page.locator("#" + name).evaluate("(el,v)=>el.innerHTML=v", body)

    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Footer clearance", gaps)
    if min(gaps) < 10:
        raise ValueError("Layout overflow")
    page.pdf(
        path=root / "public/trend.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
