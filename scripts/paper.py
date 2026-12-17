"""Rebuild the two-page research note from the release tables."""

from source import root
import csv, os
from playwright.sync_api import sync_playwright

with (root / "data/pairs.csv").open() as f:
    series = [
        (r["utc"], int(r["delta_hpa"]))
        for r in csv.DictReader(f)
        if r["sid"] == "2013306N07162" and r["left"] == "TOKYO" and r["right"] == "HKO"
    ]
with (root / "data/overlap.csv").open() as f:
    rows = list(csv.DictReader(f))
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    page = b.new_page()
    page.goto((root / "docs/note.html").as_uri())
    page.emulate_media(media="print")
    page.evaluate(
        """([series,rows])=>{
 const x=i=>42+578*i/(series.length-1),y=p=>144-4*p;
 let svg='<svg viewBox="0 0 640 174" font-family="Inter" font-size="11" fill="#465871">';
 for(const v of [0,10,20,30])svg+='<text x="25" text-anchor="end" y="'+(y(v)+4)+'">'+v+'</text><path d="M38 '+y(v)+' H626" stroke="#c8d3e3"/>';
 svg+='<polyline stroke="#254eb3" fill="none" stroke-width="2.5" points="'+series.map(([t,p],i)=>[x(i),y(p)].join(",")).join(" ")+'"/>';
 series.forEach(([t,p],i)=>{
 let v=t==='2013-11-07 18:00:00';
 if(v)svg+='<path d="M'+x(i)+' 12 V144" stroke="#b56f16" stroke-dasharray="4 3"/>';
 svg+='<circle cx="'+x(i)+'" cy="'+y(p)+'" r="'+(v?5:3)+'" fill="'+(v?'#f9a62b':'#254eb3')+'"/>';
 if(i%4===0)svg+='<text x="'+x(i)+'" text-anchor="middle" y="163">'+t.slice(8,10)+' Nov</text>';
 });
 document.querySelector('#graph').innerHTML=svg+'</svg>';
 const vals=r=>'<td>'+Number(r.estimate_hpa).toFixed(3)+'</td><td>'+Number(r.boot_low).toFixed(3)+' – '+Number(r.boot_high).toFixed(3)+'</td>';
 document.querySelector('#triples').innerHTML='<tr><th>Measure</th><th>All</th><th>95% interval</th><th>Strict</th><th>95% interval</th></tr>'+['Tokyo / CMA','Tokyo / HKO','CMA / HKO','Paired contrast'].map((n,i)=>'<tr><td>'+n+'</td>'+vals(rows[i])+vals(rows[i+4])+'</tr>').join('');
 }""",
        [series, rows],
    )
    gaps = page.evaluate(
        "async()=>{await document.fonts.ready;return [...document.querySelectorAll('footer')].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)}"
    )
    print("Page clearance", gaps)
    if min(gaps) < 10:
        raise RuntimeError("Check footer spacing")
    page.pdf(
        path=root / "public/note.pdf",
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
    )
    b.close()
