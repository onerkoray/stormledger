"""Generate Note 02 with the local analytical tables."""

from source import root
from playwright.sync_api import sync_playwright
import csv, os


def rows(file):
    with (root / "data" / file).open() as f:
        return list(csv.DictReader(f))


series = [
    r
    for r in rows("wind_ranks.csv")
    if (r["sample"], r["basin"], r["left"], r["right"])
    == ("d100", "WP", "jtwc_wp", "TOKYO")
]
table = rows("wind_estimates.csv")
draw = []
for b, r in [("WP", "TOKYO"), ("SP", "NADI")]:
    for s in ["d100", "d200"]:
        for mode in ["legacy88", "sea93"]:
            draw.append(
                next(
                    t
                    for t in table
                    if t["sample"] == s
                    and t["basin"] == b
                    and t["right"] == r
                    and t["scenario"] == mode
                    and t["left"].startswith("jtwc_")
                )
            )
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/wind.html").as_uri())
    page.emulate_media(media="print")
    page.evaluate(
        """([series,rows])=>{
 let svg='<svg viewBox="0 0 640 224" font-family="Inter" font-size="10" fill="#405575">';
 for(const [left,n] of [[44,series.length],[375,100]]){
 const x=i=>left+246*(i-1)/(n-1),y=i=>18+160*(i-1)/(n-1);
 for(const k of [1,Math.round(n/2),n]){
 svg+='<path d="M'+x(k)+' 18V178M'+left+' '+y(k)+'h246" stroke="#dce3f2"/><text x="'+(left-6)+'" y="'+(y(k)+3)+'" text-anchor="end">'+k+'</text><text y="194" text-anchor="middle" x="'+x(k)+'">'+k+'</text>';
 }
 svg+='<path d="M'+left+' 18l246 160" stroke="#596a83" stroke-dasharray="4 4"/><text transform="translate('+(left-32)+' 99)rotate(-90)" text-anchor="middle">Tokyo</text><text y="212" x="'+(left+123)+'" text-anchor="middle">JTWC</text>';
 for(const t of series){
 if(t.rank_a<=n&&t.rank_b<=n)svg+='<circle cx="'+x(+t.rank_a)+'" cy="'+y(+t.rank_b)+'" r="'+(n===100?2.8:1.65)+'" fill="#305bcb" opacity=".44"/>';
 }
 const h=series.find(r=>r.sid==='2013306N07162');
 svg+='<circle cx="'+x(+h.rank_a)+'" cy="'+y(+h.rank_b)+'" r="4.3" fill="#ffb441" stroke="#202d3e"/>';
 }
 document.querySelector('#graph').innerHTML=svg+'</svg>';
 document.querySelector('#gaps').innerHTML='<tr>'+['Basin / km','N','Factor','Mean kt','95% interval','Only JTWC','Only other'].map(x=>'<th>'+x+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+[r.basin+' / '+r.sample.slice(1),r.storms,r.scenario==='sea93'?'0.93':'0.88',(+r.mean_gap_kt).toFixed(2),(+r.boot_low).toFixed(2)+' to '+(+r.boot_high).toFixed(2),r.left_only_64,r.right_only_64].map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')
 }""",
        [series, draw],
    )
    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Footer clearance", gaps)
    if min(gaps) < 10:
        raise ValueError("Layout overflow")
    page.pdf(
        path=root / "public/wind.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
