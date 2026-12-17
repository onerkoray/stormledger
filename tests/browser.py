"""Local browser acceptance suite. Install playwright and Chromium only for this step."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
uri = (root / "public/index.html").as_uri()
if len(sys.argv) > 1:
    uri = sys.argv[1]
assert __debug__
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-gpu", "--disable-dev-shm-usage"],
    )
    p = b.new_page(
        viewport={"width": 1360, "height": 975},
        permissions=["clipboard-read", "clipboard-write"],
    )
    errors = []
    p.set_default_timeout(9000)
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda e: errors.append(e.text) if e.type == "error" else None)
    p.on(
        "request",
        lambda req: (
            errors.append(req.url)
            if not req.url.startswith(("file:", "http://127.0.0.1:"))
            else None
        ),
    )

    def sizes():
        for w in (1360, 940, 768, 390, 320):
            p.set_viewport_size({"width": w, "height": 950})
            p.evaluate("document.fonts.ready")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                w,
                p.url,
                p.evaluate("document.documentElement.scrollWidth"),
            )
        p.set_viewport_size({"width": 1360, "height": 975})

    p.goto(uri)
    p.wait_for_selector("#plot svg")
    if os.getenv("CAPTURE"):
        p.evaluate("document.fonts.ready")
        p.screenshot(path=os.environ["CAPTURE"])
    assert "Haiyan" in p.inner_text("#name") and "+5 hPa" in p.inner_text("#point")
    sizes()
    p.click("#distance")
    assert "separation" in p.inner_text("#charttitle")
    p.click("#later")
    p.click("#earlier")
    assert "18:00" in p.inner_text("#point")
    p.click("#share")
    p.wait_for_function("() => document.querySelector('#share').innerText==='Copied'")
    link = p.evaluate("navigator.clipboard.readText()")
    p.goto(link)
    p.reload()
    p.wait_for_selector("#plot svg")
    assert "+5 hPa" in p.inner_text("#point") and "separation" in p.inner_text(
        "#charttitle"
    )
    p.select_option("#pair", "CMA~HKO")
    assert "equal" in p.inner_text("#explain")
    p.click("#theme")
    assert p.locator("html.dark").count() == 1
    for action, file in [
        ("full", "pairs.csv"),
        ("est", "estimates.csv"),
        ("export", ""),
    ]:
        if action == "est":
            p.click("nav a[href='#coverage']")
        if action == "export":
            p.click("nav a[href='#explore']")
        with p.expect_download() as dl:
            p.click("#" + action)
        value = dl.value.path().read_bytes()
        if file:
            assert value == (root / "data" / file).read_bytes()
        else:
            assert (
                all(x.startswith(b"2013306N07162,") for x in value.splitlines()[1:])
                and len(value) > 200
            )
    p.fill("#find", "gay 1992")
    assert "65" in p.inner_text("#peak")
    p.fill("#find", "no_such_storm")
    assert p.is_visible("#empty")
    p.click("#reset")
    p.click("#next")
    assert "2 /" in p.inner_text("#pages")
    p.click("#prev")
    p.select_option("#basin", "NA")
    assert p.is_visible("#empty")
    p.select_option("#basin", "NI")
    assert "Amphan" in p.inner_text("#name")
    p.select_option("#order", "big")
    p.click("nav a[href='#coverage']")
    sizes()
    assert "26,980" in p.inner_text("#estbody")
    p.select_option("#sample", "strict")
    assert "25,987" in p.inner_text("#estbody")
    p.select_option("#region", "SA")
    assert "No eligible" in p.inner_text("#estbody")
    p.select_option("#year", "1980")
    assert p.locator(".bar").count() == 7
    p.click("nav a[href='#methods']")
    sizes()
    p.click("nav a[href='#wind']")
    p.wait_for_selector("#scatter svg")
    sizes()
    assert p.inner_text("#windTotal") == "1,093 storms"
    assert "0.858" == p.inner_text("#tau")
    assert "35 storms" in p.inner_text("#windNote")
    assert "HAIYAN" in p.inner_text("#picked")
    if os.getenv("WIND_CAPTURE"):
        p.click("#theme")
        p.screenshot(path=os.getenv("WIND_CAPTURE"))
    p.fill("#windFind", "2013 haiyan")
    assert p.locator("#windRows tr").count() == 1
    p.fill("#windFind", "x-no-such-name")
    assert p.is_disabled("#windNext")
    p.fill("#windFind", "")
    p.select_option("#windSort", "gap")
    p.click("#windNext")
    p.click("#windRows button >> nth=0")
    saved = p.inner_text("#picked")
    p.click("#windLink")
    p.wait_for_function("() => document.querySelector('#windLink').innerText==='Copied'")
    url = p.evaluate("navigator.clipboard.readText()")
    p.goto(url)
    p.reload()
    p.wait_for_selector("#scatter svg")
    assert p.inner_text("#picked") == saved
    for action, file in [
        ("windStats", "wind_estimates.csv"),
        ("windScopes", "wind_scope.csv"),
        ("windExport", ""),
    ]:
        with p.expect_download() as dl:
            p.click("#" + action)
        content = dl.value.path().read_bytes()
        if file:
            assert content == (root / "data" / file).read_bytes()
        else:
            assert len(content.splitlines()) == 1094
    p.select_option("#windSample", "d200")
    assert "1,045" in p.inner_text("#windTotal")
    p.select_option("#windSample", "all")
    assert "Rank comparison only" in p.inner_text("#windNote")
    p.select_option("#windPair", "TOKYO~HKO")
    assert "Reported scale" in p.inner_text("#scenarios")
    p.select_option("#windBasin", "NI")
    assert "Rank comparison only" in p.inner_text("#windNote")
    p.select_option("#windBasin", "NA")
    assert p.is_disabled("#windExport") and p.is_hidden("#windMain")
    p.select_option("#windBasin", "EP")
    assert "No pair reaches" in p.inner_text("#windInfo")
    p.select_option("#windBasin", "SP")
    p.select_option("#windSample", "d100")
    p.select_option("#windPair", "jtwc_sh~NADI")
    assert "0.93" in p.inner_text("#scenarios")
    p.select_option("#windBasin", "SI")
    sizes()
    print(
        "PASS wind, both conversions, native and rank-only samples, ties, export, share, basin exclusions"
    )

    p.click('nav a[href="#trends"]')
    p.wait_for_selector("#tChart svg")
    assert "1,093" in p.inner_text("#tN")
    assert "0.53" in p.inner_text("#tCards")
    assert p.locator("#tRows tr").count() == 45
    sizes()
    if os.getenv("T_CAPTURE"):
        p.screenshot(path=os.getenv("T_CAPTURE"))
        p.set_viewport_size({"width": 390, "height": 900})
        p.screenshot(path=os.getenv("T_CAPTURE") + ".mobile.png", full_page=True)
        p.set_viewport_size({"width": 1360, "height": 975})
    assert p.locator("#tStart option").count() == 21
    p.select_option("#tStart", "1987")
    assert p.locator("#tRows tr").count() == 38
    p.click('#tWindows button[data-start="1990"]')
    assert "−1.52" in p.inner_text("#tCards")
    p.select_option("#tClock", "triple")
    p.select_option("#tPair", "jtwc_wp~HKO")
    assert "834 storms" in p.inner_text("#tN")
    assert "−2.89" in p.inner_text("#tCards")
    p.select_option("#tView", "levels")
    assert p.locator("#tChart rect").count() == 35
    p.focus("#tYear")
    p.keyboard.press("Home")
    assert "1990" in p.inner_text("#tRead")
    p.click("#tCopy")
    link = p.url
    assert "view=levels" in link and "clock=triple" in link
    p.goto(uri + "#methods")
    p.goto(link)
    p.wait_for_selector("#tChart rect")
    assert "834 storms" in p.inner_text("#tN")
    for sel, count in [("#tCsv", 36), ("#tAll", 313)]:
        with p.expect_download() as d:
            p.click(sel)
        assert len(d.value.path().read_text().splitlines()) == count
    p.select_option("#tScale", "legacy88")
    p.select_option("#tSample", "d200")
    p.select_option("#tPair", "TOKYO~HKO")
    assert p.is_disabled("#tScale")
    p.select_option("#tPair", "HKO~KMA")
    assert p.is_visible("#tFail") and p.is_hidden("#tDetails")
    sizes()
    for basin in ["SI", "SP"]:
        p.select_option("#tBasin", basin)
        p.select_option(
            "#tPair", "jtwc_sh~" + ("REUNION" if basin == "SI" else "WELLINGTON")
        )
        p.select_option("#tSample", "d100")
        p.wait_for_selector("#tChart svg")
        sizes()
    print(
        "PASS trends, windows, three-way clocks, downloads, sparse groups and URL replay"
    )
    p.click('nav a[href="#revisions"]')
    p.wait_for_selector("#rChart button")
    assert "363,623" in p.inner_text("#rTotals")
    assert "KENANGA" in p.inner_text("#rTitle")
    assert "-55" in p.inner_text("#rDecomp")
    sizes()
    if os.getenv("R_CAPTURE"):
        p.screenshot(path=os.getenv("R_CAPTURE"))
        p.set_viewport_size({"width": 390, "height": 900})
        p.screenshot(path=os.getenv("R_CAPTURE") + ".mobile.png", full_page=True)
        p.set_viewport_size({"width": 1360, "height": 975})
    p.click('[data-case="1"]')
    assert "GINGER" in p.inner_text("#rTitle")
    assert p.locator("#rChart button").count() == 60
    p.locator("#rChart button").first.focus()
    assert "1971" in p.inner_text("#rRead")
    with p.expect_download() as d:
        p.click("#rEvents")
    assert len(d.value.path().read_text().splitlines()) == 61
    p.click('[data-case="2"]')
    assert "FIONA" in p.inner_text("#rTitle")
    assert "301,525" in p.inner_text("#rTotals")
    p.click("#rLink")
    link = p.url
    p.goto(uri + "#methods")
    p.goto(link)
    p.wait_for_selector("#rChart button")
    assert "FIONA" in p.inner_text("#rTitle")
    p.select_option("#rBasin", "WP")
    p.select_option("#rProvider", "KMA")
    assert p.is_visible("#rZero")
    p.select_option("#rMode", "coverage")
    assert p.is_visible("#rStory") and p.is_disabled("#rEvents")
    p.click("#rReset")
    p.select_option("#rVersion", "legacy")
    assert "193,114" in p.inner_text("#rTotals")
    p.select_option("#rEra", "1990")
    p.select_option("#rBasin", "WP")
    p.select_option("#rProvider", "CMA")
    p.click("#rNext")
    p.click("#rPrev")
    p.fill("#rFind", "impossible value")
    assert p.is_visible("#rZero")
    p.fill("#rFind", "")
    with p.expect_download() as d:
        p.click("#rCSV")
    assert "legacy" in d.value.path().read_text()
    sizes()
    print(
        "PASS revision filters, one-sided records, legacy bridge, links and signed changes"
    )
    p.click('nav a[href="#identity"]')
    p.wait_for_selector("#iClock .iTime")
    assert "MEKUNU" in p.inner_text("#iTitle")
    assert p.locator("#iRows tr").count() == 2
    assert "9,015" in p.inner_text("#iScenarios")
    assert "44,162" in p.inner_text("#iTypes")
    p.select_option("#iGroup", "candidate")
    assert "739" in p.inner_text("#iTypes")
    sizes()
    if os.getenv("I_CAPTURE"):
        p.screenshot(path=os.getenv("I_CAPTURE"))
        p.set_viewport_size({"width": 390, "height": 900})
        p.screenshot(path=os.getenv("I_CAPTURE") + ".mobile.png", full_page=True)
        p.set_viewport_size({"width": 1360, "height": 975})
    p.click("#iMerge")
    assert p.locator("#iRows tr").count() == 3
    p.click("#iMatch")
    assert "218" in p.inner_text("#iReplay") and "41" in p.inner_text("#iReplay")
    p.click("#iCopy")
    link = p.url
    assert "sid=2018079S09162" in link
    p.goto(uri + "#methods")
    p.goto(link)
    p.wait_for_selector("#iClock .iTime")
    assert "IRIS" in p.inner_text("#iTitle")
    p.click("#iUnknown")
    assert p.is_hidden("#iDiagram") and "MUIFA" in p.inner_text("#iTitle")
    p.select_option("#iClass", "unresolved")
    for sel, num in [("#iExport", 148), ("#iSave", 207)]:
        with p.expect_download() as d:
            p.click(sel)
        assert len(d.value.path().read_text().splitlines()) == num
    p.click("#iNext")
    p.click("#iPrev")
    p.fill("#iFind", "missingValue")
    assert p.is_visible("#iEmpty") and p.is_disabled("#iExport")
    p.click("#iReset")
    p.select_option("#iBasin", "NI")
    p.fill("#iFind", "mekunu")
    assert "MEKUNU" in p.inner_text("#iTitle")
    sizes()
    print(
        "PASS identity candidates, split and merge review, unresolved cases, filters, URL and CSV"
    )
    p.click('nav a[href="#atlas"]')
    p.wait_for_selector("#aMap .aTile")
    assert "230,429" in p.inner_text("#aScope")
    assert "103 of 151" in p.inner_text("#aRead")
    assert "43.47" in p.inner_text("#aDetails")
    sizes()
    if os.getenv("A_CAPTURE"):
        p.screenshot(path=os.getenv("A_CAPTURE"))
        p.set_viewport_size({"width": 390, "height": 820})
        p.screenshot(path=os.getenv("A_CAPTURE") + ".mobile.png", full_page=True)
        p.set_viewport_size({"width": 1360, "height": 975})
    p.click("#aZoom")
    assert p.get_attribute("#aZoom", "aria-pressed") == "true"
    p.click("#aZoom")
    p.click('[data-cell="130_10"]')
    assert "39.39" in p.inner_text("#aDetails")
    p.select_option("#aPeriod", "change")
    assert "56 cells" in p.inner_text("#aScope")
    p.select_option("#aPair", "TOKYO~HKO")
    assert "20 cells" in p.inner_text("#aScope")
    p.select_option("#aGrid", "5")
    assert "50 cells" in p.inner_text("#aScope")
    p.click("#aLink")
    link = p.url
    assert "grid=5" in link
    p.goto(uri + "#methods")
    p.goto(link)
    p.wait_for_selector("#aMap .aTile")
    assert "50 cells" in p.inner_text("#aScope")
    with p.expect_download() as d:
        p.click("#aCSV")
    import csv

    with d.value.path().open() as f:
        assert sum(bool(r["displayed"]) for r in csv.DictReader(f)) == 58
    p.select_option("#aMin", "30")
    assert "30 storms" in p.inner_text("#aRead")
    p.click("#aReset")
    for m, n in [("wind", "37,788"), ("pressure", "167,928"), ("motion", "189,507")]:
        p.select_option("#aMetric", m)
        assert n in p.inner_text("#aScope")
    p.select_option("#aMetric", "position")
    p.select_option("#aPair", "CMA~NEWDELHI")
    p.select_option("#aPeriod", "change")
    assert "Insufficient support" in p.inner_text("#aDetails")
    p.click("#aReset")
    sizes()
    print(
        "PASS atlas grid selection, sparse cells, periods, coverage, four metrics, URL and download"
    )
    p.click('nav a[href="#validation"]')
    p.wait_for_selector(".vLine")
    assert p.locator(".vLine").count() == 10
    assert "26,901" in p.inner_text("#vCounts")
    assert "−10.03" in p.inner_text("#vOut")
    assert "−9.49" in p.inner_text("#vChecks")
    assert "−10.11" in p.inner_text("#vMix")
    for width in (320, 375, 490, 640, 720, 825, 950, 1001, 1160, 1330, 1400, 1650):
        p.set_viewport_size({"width": width, "height": 950})
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    sizes()
    if os.getenv("V_CAPTURE"):
        p.screenshot(path=os.environ["V_CAPTURE"], full_page=True)
        p.set_viewport_size({"width": 375, "height": 900})
        p.screenshot(path=os.environ["V_CAPTURE"] + ".mobile.png", full_page=True)
        p.set_viewport_size({"width": 1360, "height": 975})
    p.select_option("#vStorm", "2000332N08133")
    assert p.locator("#vRows tr").count() == 4 and "No unique hit" in p.inner_text(
        "#vRows"
    )
    p.select_option("#vBasin", "SI")
    assert p.locator(".vLine").count() == 2
    p.select_option("#vBlock", "5")
    p.click('.vLine[data-group="SI_jtwc_sh~BOM"]')
    assert "−38.58" in p.inner_text("#vOut") and "−43.73" in p.inner_text("#vOut")
    p.click("#vShare")
    link = p.url
    p.goto(uri + "#methods")
    p.goto(link)
    p.wait_for_selector(".vLine")
    assert "−43.73" in p.inner_text("#vOut") and p.locator("#vRows tr").count() == 4
    for sel, num in [
        ("#vSave", 2),
        ("#vScreen", 62),
        ("#vReview", 135),
        ("#vCases", 5),
        ("#vFlagged", 79),
    ]:
        with p.expect_download() as d:
            p.click(sel)
        assert len(d.value.path().read_text().splitlines()) == num + 1
    p.click("#vAtlas")
    p.wait_for_selector("#aMap .aTile")
    assert p.input_value("#aPair") == "jtwc_sh~BOM"
    p.goto(uri + "#validation?group=bad&basin=oops&block=99&storm=999")
    p.wait_for_selector(".vLine")
    assert "−10.03" in p.inner_text("#vOut")
    print(
        "PASS source exceptions, sensitivity, blocks, cross-view links, 12 validation widths"
    )
    p.click('#validation a.btn[href="#sources"]')
    p.wait_for_selector("#sPlot button")
    assert p.locator("#sPlot button").count() == 40
    assert "25,985" in p.inner_text("#sTotals")
    assert "−8.47" in p.inner_text("#sDelta")
    sizes()
    p.click('[data-feed="REU"]')
    assert "1,920" in p.inner_text("#sTotals")
    p.select_option("#sMode", "tenth_exact")
    assert "9,599" in p.inner_text("#sTotals")
    p.click('[data-year="2020"]')
    assert p.input_value("#sYear") == "2020"
    p.select_option("#sWindows", "equal")
    assert "−7.93" in p.inner_text("#sDelta")
    if os.getenv("SRC_CAPTURE"):
        p.screenshot(path=os.environ["SRC_CAPTURE"], full_page=True)
        p.set_viewport_size({"width": 375, "height": 960})
        p.screenshot(path=os.environ["SRC_CAPTURE"] + ".mob.png", full_page=True)
        p.set_viewport_size({"width": 1360, "height": 975})
    p.click("#sLink")
    link = p.url
    p.goto(uri + "#validation")
    p.wait_for_selector("#vPlot .vLine")
    p.goto(link)
    p.wait_for_selector("#sPlot button")
    assert (
        p.input_value("#sYear") == "2020" and p.input_value("#sMode") == "tenth_exact"
    )
    assert p.input_value("#sWindows") == "equal" and "9,599" in p.inner_text("#sTotals")
    for k, n in [("#sCSV", 38), ("#sAll", 4), ("#sDual", 3)]:
        with p.expect_download() as d:
            p.click(k)
        assert len(d.value.path().read_text().splitlines()) == n + 1
    p.click('[data-feed="ATL"]')
    p.select_option("#sMode", "complete_exact")
    assert "20,099" in p.inner_text("#sTotals")
    p.click('[data-feed="PAC"]')
    p.select_option("#sMode", "exact")
    assert "23,758" in p.inner_text("#sTotals")
    p.select_option("#sYear", "2024")
    assert "311" in p.inner_text("#sInspect")
    sizes()
    print("PASS agency panels, precision, windows, annual exports, share and replay")
    p.click('#sources a[href="#reunion"]')
    p.wait_for_selector("#uPlot button")
    sizes()
    assert p.locator("#uPlot button").count() == 38
    assert "7,679" in p.inner_text("#uFacts") and "3,760.33" in p.inner_text("#uBars")
    assert "3.421" in p.inner_text("#uWindows") and "0.343" in p.inner_text("#uWindows")
    if os.getenv("R_CAPTURE"):
        p.screenshot(path=os.environ["R_CAPTURE"], full_page=True)
    p.click('#uPlot [data-year="2020"]')
    assert "338" in p.inner_text("#uFacts") and "undefined" in p.inner_text("#uCaution")
    assert "NaN" not in p.inner_text("#reunion")
    p.select_option("#uYear", "1987–1998")
    assert "1,271" in p.inner_text("#uWindNote")
    p.select_option("#uSample", "any")
    assert "4.418" in p.inner_text("#uWindows")
    p.select_option("#uOrder", "WCP")
    assert p.locator("#uMasks tr").count() == 16
    p.click("#uLink")
    link = p.url
    p.goto(uri + "#reunion?year=blah&order=fake&sample=bad")
    p.wait_for_function("() => document.querySelector('#uYear').value==='All'")
    assert p.input_value("#uSample") == "screen" and p.input_value("#uOrder") == "mean"
    p.goto(link)
    p.wait_for_function("() => document.querySelector('#uOrder').value==='WCP'")
    assert p.input_value("#uYear") == "1987–1998" and p.input_value("#uSample") == "any"
    p.click("#reunion summary")
    sizes()
    for k, n in [("#uCSV", 38), ("#uStability", 6), ("#uExport", 192), ("#uSub", 96)]:
        with p.expect_download() as d:
            p.click(k)
        assert len(d.value.path().read_text().splitlines()) == n + 1
    print(
        "PASS Study 09 chart, order, wind samples, exports, URL replay and zero residual"
    )
    p.goto(uri + "#atlas")
    p.click('#atlas a[href="#regimes"]')
    p.wait_for_selector("#gChart button")
    assert p.locator("#gChart button").count() == 45
    assert "1,307" in p.inner_text("#gCrossRows") and "100.00%" in p.inner_text(
        "#gCrossRows"
    )
    assert "5,493" in p.inner_text("#gDirectChart") and "96" in p.inner_text(
        "#gDirectChart"
    )
    if os.getenv("G_CAPTURE"):
        p.screenshot(path=os.environ["G_CAPTURE"], full_page=True)
    sizes()
    p.select_option("#gWidth", "5")
    assert "outside" in p.inner_text("#gRange")
    for k in ("atl34", "pac34", "pacrmw", "tokyo", "cma", "imd", "bom", "hko"):
        p.click(f'#gList [data-id="{k}"]')
        assert "NaN" not in p.inner_text("#regimes")
    assert "1,965" in p.inner_text("#gDetail")
    p.click('#gList [data-id="nadi"]')
    assert "Insufficient" in p.inner_text("#gRange")
    p.select_option("#gYear", "1981")
    assert "No reports" in p.inner_text("#gInspect")
    p.click('#gList [data-id="reu"]')
    assert "4.91" in p.inner_text("#gSummary")
    p.click('#gChart [data-year="2003"]')
    p.select_option("#gWeight", "report")
    assert "5.03" in p.inner_text("#gSummary")
    p.click("#gShare")
    link = p.url
    p.goto(uri + "#regimes?series=invalid&width=4&weight=bad&year=0")
    p.wait_for_function("() => document.querySelector('#gYear').value==='2021'")
    assert p.input_value("#gSeries") == "atlrmw"
    for k, n in [("gAnnual", 45), ("gWindows", 66), ("gDirect", 45)]:
        with p.expect_download() as d:
            p.click("#" + k)
        assert len(d.value.path().read_text().splitlines()) == n + 1
    p.goto(link)
    p.wait_for_function("() => document.querySelector('#gYear').value==='2003'")
    assert p.input_value("#gWeight") == "report" and "5.03" in p.inner_text("#gSummary")
    p.click("#regimes summary")
    sizes()
    print("PASS 11 historical series, year controls, sparse windows, links and exports")
    p.goto(uri + "#regimes")
    p.click('#regimes a[href="#breaks"]')
    p.wait_for_selector("#bGraphic svg")
    assert p.input_value("#bYear") == "2000"
    assert "6 of 11" in p.inner_text("#bPrompt") and "0.00022" in p.inner_text(
        "#bStatus"
    )
    assert "2000–2010" in p.inner_text("#bSupport") and "Fewer than 18" in p.inner_text(
        "#bSupport"
    )
    assert "5.82 kt" in p.inner_text("#bSides")
    assert p.locator("#bTable tr").count() == 11
    sizes()
    p.click('#bGraphic [data-y="2007"]')
    assert p.input_value("#bYear") == "2007"
    p.click("#bPeak")
    assert p.input_value("#bYear") == "2000"
    p.select_option("#bPlan", "2")
    assert "4 of 11" in p.inner_text("#bPrompt") and "0.08929" in p.inner_text(
        "#bStatus"
    )
    p.click('#bTable [data-key="pacrmw"]')
    assert "cannot assess" in p.inner_text("#bCompare")
    assert "2021" in p.inner_text("#bNative")
    assert "2001 / 2002" in p.inner_text("#bDates")
    for k in ("hko", "cma", "nadi", "tokyo", "bom", "atl34", "pac34", "atlrmw", "imd"):
        p.select_option("#bSeries", k)
        assert "NaN" not in p.inner_text("#breaks")
    assert "1996" in p.inner_text("#bMeasure")
    for model in ("1", "3", "4"):
        p.select_option("#bPlan", model)
    p.select_option("#bYear", "2014")
    p.click("#bShare")
    url = p.url
    p.goto(uri + "#breaks?series=bad&year=199&plan=__proto__")
    p.wait_for_function("() => document.querySelector('#bYear').value==='2000'")
    assert p.input_value("#bSeries") == "reu" and p.input_value("#bPlan") == "0"
    p.goto(url)
    p.wait_for_function("() => document.querySelector('#bYear').value==='2014'")
    assert p.input_value("#bPlan") == "4"
    sizes()
    for k, n in [
        ("bAll", 11),
        ("bCSV", 18),
        ("bTests", 55),
        ("bPub", 9),
        ("bSupportCSV", 44),
    ]:
        with p.expect_download() as d:
            p.click("#" + k)
        assert len(d.value.path().read_text().splitlines()) == n + 1
    p.click("#bHistory")
    p.wait_for_function("() => document.querySelector('#gSeries').value==='imd'")
    print(
        "PASS break profiles, five permutation settings, 11 series, links, exports and edge cases"
    )
    p.goto(uri + "#reliability")
    p.wait_for_selector("#relTable button")
    assert "82.68%" in p.inner_text("#relMetrics")
    sizes()
    p.click('#relPlot button[data-year="2024"]')
    assert "Outside edition window" in p.inner_text("#relDetail")
    p.click('#relTable [data-key="nadi"]')
    assert "No shared keys" in p.inner_text("#relMetrics")
    assert "No direct" in p.inner_text("#relNative")
    for k in (
        "cma",
        "hko",
        "imd",
        "tokyo",
        "atl34",
        "pac34",
        "pacrmw",
        "atlrmw",
        "bom",
        "reu",
    ):
        p.select_option("#relSeries", k)
        for span in ("1980-1994", "1995-2009", "2010-2024", "1980-2022", "1980-2024"):
            p.select_option("#relPeriod", span)
            text = p.inner_text("#reliability")
            assert not any(
                v in text for v in ("NaN", "undefined%", "Infinity", "[object")
            )
    p.select_option("#relPeriod", "1995-2009")
    p.select_option("#relYear", "2003")
    p.click("#relShare")
    url = p.url
    p.goto(uri + "#reliability?series=__proto__&period=wrong&year=1")
    p.wait_for_function("() => document.querySelector('#relSeries').value==='hko'")
    p.goto(url)
    p.wait_for_function("() => document.querySelector('#relYear').value==='2003'")
    assert p.input_value("#relPeriod") == "1995-2009"
    for key, n in [("relAll", 55), ("relCSV", 11), ("relAnnual", 15)]:
        with p.expect_download() as d:
            p.click("#" + key)
        assert len(d.value.path().read_text().splitlines()) == n + 1
    p.click("#relScan")
    p.wait_for_function("() => document.querySelector('#bSeries').value==='reu'")
    print("PASS historical reliability, missing cells, links and exports")
    assert not errors, errors
    b.close()
    print(
        "PASS 5 widths, 14 views, selection, coverage, downloads, URL replay, no external requests or console errors."
    )
