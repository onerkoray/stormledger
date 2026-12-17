"""Print Note 06 using the bundled map and basin data."""

import csv
import os

from playwright.sync_api import sync_playwright
from source import root

with (root / "data/atlas.csv").open() as f:
    selected = [
        r
        for r in csv.DictReader(f)
        if r["metric"] == "position"
        and r["pair"] == "TOKYO~HKO"
        and r["area"] == "WP"
        and r["period"] != "all"
    ]
table = "<table><tr><th>Seasons</th><th>Storms</th><th>Times</th><th>Storm mean · km</th><th>Time mean · km</th></tr>"
for r in selected:
    table += f"""<tr><td>{r["period"].replace("-", "–")}</td><td>{r["storms"]}</td><td>{int(r["times"]):,}</td><td>{float(r["mean_abs"]):.2f}</td><td>{float(r["mean_pooled"]):.2f}</td></tr>"""
table += "</table>"
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page(color_scheme="light")
    page.goto((root / "public/index.html").as_uri() + "#atlas")
    page.wait_for_selector(".aTile")
    assert page.locator(".aTile").count() == 151
    # Print short hatch segments directly to keep the vector PDF compact.
    page.evaluate("""() => {
      for(const r of document.querySelectorAll('.aTile')){
        if(r.getAttribute('fill')!=='url(#sparse)')continue;
        const h=document.createElementNS('http://www.w3.org/2000/svg','path');
        h.setAttribute('d','M0 2.5L2.5 0 M0 5L5 0 M0 7.5L7.5 0 M0 10L10 0 M2.5 10L10 2.5 M5 10L10 5 M7.5 10L10 7.5');
        h.setAttribute('transform','translate('+r.getAttribute('x')+' '+r.getAttribute('y')+')');
        h.setAttribute('stroke','#8894a2');
        h.setAttribute('stroke-width','.6');
        r.replaceWith(h);
      }
    }""")
    svg = (
        page.locator("#aMap")
        .inner_html()
        .replace('opacity=".45"', 'opacity="1"')
        .replace('stroke="var(--ink)"', 'stroke="#7b8997"')
    )
    legend = page.locator("#aLegend").inner_html()
    page.goto((root / "docs/atlas.html").as_uri())
    page.emulate_media(media="print")
    page.add_style_tag(
        content="""figure{--bg:white;--ink:#131924;--line:#dce2eb;--pale:#f7f9fc;--sub:#5f6979}
    .aLines path{stroke:#788394;stroke-width:.15;opacity:.6}.aLines text{font-size:4.5px;fill:#475872;text-anchor:middle}
    .aTile{stroke:white;stroke-width:.25}#aFocus{display:none}#legend{display:flex;font:8pt Inter;justify-content:space-between;margin:2px 0 9px}
    #legend i{width:11px;height:10px;display:inline-block;vertical-align:middle;margin-right:4px}
    .aStripe{background:repeating-linear-gradient(135deg,#eee 0 3px,#777 3px 4px)}"""
    )
    for name, body in [
        ("graph", svg + '<div id="legend">' + legend + "</div>"),
        ("scenarios", table),
    ]:
        page.locator("#" + name).evaluate("(el,v)=>el.innerHTML=v", body)
    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Footer clearance", gaps)
    if min(gaps) < 10:
        raise ValueError("Layout overflow")
    page.pdf(
        path=root / "public/atlas.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
