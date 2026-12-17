"use strict";
// A Content-Security-Policy that forbids inline style attributes protects the hosted copy.
// Views write computed sizes and colours to data-css ("width:40%;background:var(--blue)");
// this applies them through the CSSOM, which such a policy allows.
function applyCss(el) {
    const css = el.getAttribute("data-css");
    if (css === null || !(el instanceof HTMLElement || el instanceof SVGElement))
        return;
    for (const rule of css.split(";")) {
        const i = rule.indexOf(":");
        if (i > 0)
            el.style.setProperty(rule.slice(0, i).trim(), rule.slice(i + 1).trim());
    }
    el.removeAttribute("data-css");
}
function scanCss(root) {
    if (!(root instanceof Element))
        return;
    applyCss(root);
    root.querySelectorAll("[data-css]").forEach(applyCss);
}
new MutationObserver((records) => {
    for (const r of records) {
        if (r.type === "attributes")
            scanCss(r.target);
        else
            r.addedNodes.forEach(scanCss);
    }
}).observe(document.documentElement, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ["data-css"],
});
const $ = (key) => document.getElementById(key);
const field = (key) => $(key);
const btn = (key) => $(key);
const textAt = (k, v) => ($(k).textContent = v);
const fmt = (x) => x.toLocaleString("en-US");
const plus = (v) => (v > 0 ? "+" + v : String(v));
const html = (v) => v.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const names = {
    WP: "Western North Pacific",
    NI: "North Indian",
    SI: "South Indian",
    SP: "South Pacific",
    EP: "Eastern North Pacific",
    NA: "North Atlantic",
    SA: "South Atlantic",
};
const options = Object.keys(names)
    .map((k) => `<option value="${k}">${names[k]}</option>`)
    .join("");
const label = (s) => ({
    TOKYO: "Tokyo",
    REUNION: "La Réunion",
    WELLINGTON: "Wellington",
    NEWDELHI: "New Delhi",
    NADI: "Nadi",
    BOM: "BoM",
})[s] || s.toUpperCase().replaceAll("_", " ");
const cases = [
    "2013306N07162",
    "2023036S12117",
    "2020136N10088",
    "2016041S14170",
    "1992318N06182",
    "1983334N09142",
];
const storms = new Map();
let all = [], shown = [], current, series = [], page = 0, point = 0, kmMode = false, rawCSV = "", headerLine = "";
const pageSize = 8;
function ingest(csv) {
    const lines = csv.trimEnd().split("\n");
    headerLine = lines.shift();
    for (const line of lines) {
        const [sid, season, basin, name, utc, left, b, pressure, km, flags, source, split] = line.split(",");
        if (!storms.has(sid))
            storms.set(sid, {
                sid,
                season,
                name: (name || "Unnamed").toLowerCase().replace(/(^|[ :.-])\w/g, (x) => x.toUpperCase()),
                basins: new Set(),
                rows: [],
                peak: 0,
            });
        const s = storms.get(sid);
        s.basins.add(basin);
        s.peak = Math.max(s.peak, Math.abs(+pressure));
        s.rows.push({
            utc,
            basin,
            a: source || left,
            b,
            v: +pressure,
            km: +km,
            flags,
            split: split === "1",
            line,
            ms: Date.parse(utc.replace(" ", "T") + "Z"),
        });
    }
    all = Array.from(storms.values());
}
function list() {
    const size = Math.ceil(shown.length / pageSize);
    page = Math.max(0, Math.min(page, size - 1));
    textAt("count", fmt(shown.length) + " storms");
    btn("prev").disabled = !page;
    btn("next").disabled = page + 1 >= size;
    textAt("pages", size ? `${page + 1} / ${size}` : "0 results");
    const box = $("list");
    box.replaceChildren();
    box.scrollTop = 0;
    for (const s of shown.slice(page * pageSize, (page + 1) * pageSize)) {
        const el = document.createElement("button");
        el.className = "storm";
        if (s === current)
            el.setAttribute("aria-current", "true");
        el.innerHTML = `<span><b>${html(s.name === "Unnamed" ? s.sid : s.name)}</b><small>${s.season} · ${[...s.basins].join(" / ")}</small></span><em>${s.peak} hPa</em>`;
        el.onclick = () => {
            choose(s);
            if (innerWidth <= 800)
                $("card").scrollIntoView({ block: "start" });
        };
        box.append(el);
    }
}
function filter(prefer, requested = "", when = "") {
    const q = field("find").value.trim().toLowerCase().split(/\s+/), b = field("basin").value;
    const rank = (s) => (cases.includes(s.sid) ? cases.indexOf(s.sid) : 100);
    shown = all.filter((s) => (!b || s.basins.has(b)) &&
        q.every((w) => (s.name + " " + s.season + " " + s.sid).toLowerCase().includes(w)));
    shown.sort((a, b) => {
        const order = field("order").value;
        return ((order === "cases"
            ? rank(a) - rank(b)
            : order === "big"
                ? b.peak - a.peak
                : order === "most"
                    ? b.rows.length - a.rows.length
                    : 0) || b.sid.localeCompare(a.sid));
    });
    const next = prefer && shown.includes(prefer) ? prefer : shown[0];
    page = next ? Math.floor(shown.indexOf(next) / pageSize) : 0;
    $("card").hidden = !next;
    $("empty").hidden = !!next;
    if (next)
        choose(next, requested, when);
    else
        list();
}
function choose(storm, requested = "", when = "") {
    $("notice").hidden = true;
    current = storm;
    list();
    textAt("name", storm.name + " · " + storm.season);
    textAt("info", [...storm.basins].map((b) => names[b]).join(" / ") + "  ·  " + storm.sid);
    const pairKeys = Array.from(new Set(storm.rows.map((r) => r.a + "~" + r.b)));
    const select = $("pair");
    select.replaceChildren(...pairKeys.map((k) => new Option(k.split("~").map(label).join(" − "), k)));
    if (pairKeys.includes(requested))
        select.value = requested;
    else if (pairKeys.includes("TOKYO~HKO"))
        select.value = "TOKYO~HKO";
    if (!when && storm.sid === cases[0] && select.value === "TOKYO~HKO")
        when = "2013-11-07 18:00:00";
    render(when);
}
function render(when = "") {
    series = current.rows
        .filter((r) => r.a + "~" + r.b === field("pair").value)
        .sort((x, y) => x.ms - y.ms);
    const n = series.length, distances = series.map((r) => r.km).sort((x, y) => x - y);
    const max = Math.max(...series.map((r) => Math.abs(r.v)));
    const metric = (key, value, unit) => ($(key).innerHTML = value + " <small>" + unit + "</small>");
    metric("avg", (series.reduce((sum, r) => sum + Math.abs(r.v), 0) / n).toFixed(1), "hPa");
    metric("peak", String(max), "hPa");
    metric("median", ((distances[Math.floor(n / 2)] + distances[Math.floor((n - 1) / 2)]) / 2).toFixed(1), "km");
    metric("splits", String(series.filter((r) => r.split).length), "of " + n);
    textAt("matches", n + " matched " + (n === 1 ? "time" : "times") + " · UTC");
    field("time").max = String(n - 1);
    field("time").disabled = n === 1;
    $("obs").innerHTML = series
        .map((r, i) => `<tr><td><button data-i="${i}">${r.utc.slice(0, 16)}</button></td><td>${r.basin}</td><td>${plus(r.v)}</td><td>${r.km.toFixed(3)}</td><td>${r.flags}</td><td>${r.split ? "Yes" : "No"}</td></tr>`)
        .join("");
    const j = series.findIndex((r) => r.utc === when);
    selectPoint(j >= 0 ? j : series.findIndex((r) => Math.abs(r.v) === max));
}
function selectPoint(i) {
    point = i;
    field("time").value = String(i);
    btn("earlier").disabled = i === 0;
    btn("later").disabled = i + 1 === series.length;
    const r = series[i];
    field("time").setAttribute("aria-valuetext", r.utc + " UTC");
    $("point").innerHTML =
        `<b>${r.utc.slice(0, 16)} UTC</b><span>Δp ${plus(r.v)} hPa</span><span>${r.km.toFixed(3)} km</span><span>${r.split ? "950 hPa split" : "Same side of 950"}</span>`;
    const a = label(r.a), b = label(r.b);
    const words = r.v === 0
        ? a + " and " + b + " report equal central pressures."
        : a +
            " reports a central pressure " +
            Math.abs(r.v) +
            " hPa " +
            (r.v > 0 ? "higher" : "lower") +
            " than " +
            b +
            ".";
    textAt("explain", words +
        (r.km > 100
            ? " The reported centres are more than 100 km apart. Review the match before interpreting this difference."
            : r.km === 0
                ? " The two reported positions coincide at archive precision."
                : ""));
    textAt("stamp", r.basin + " · " + r.flags + " · " + (i + 1) + " of " + series.length);
    draw();
}
function draw() {
    if (!series.length || $("explore").hidden || $("card").hidden)
        return;
    const W = Math.max(240, $("plot").clientWidth), H = W < 460 ? 178 : 208, L = 40, R = W - 23, top = 15, bot = H - 28;
    const fieldVal = (r) => (kmMode ? r.km : r.v);
    const first = series[0].ms, last = series.at(-1).ms;
    const x = (r) => (first === last ? (L + R) / 2 : L + ((R - L) * (r.ms - first)) / (last - first));
    const lim = Math.max(2, Math.ceil(Math.max(...series.map((r) => Math.abs(fieldVal(r)))) / 2) * 2);
    const y = (v) => bot - (kmMode ? v / lim : (v + lim) / (2 * lim)) * (bot - top);
    const fmtDate = (r) => new Date(r.ms).toLocaleDateString("en-GB", { timeZone: "UTC", month: "short", day: "numeric" });
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${kmMode ? "Separation in kilometres" : "Signed pressure difference in hectopascals"} over time. Values in the table below.">`;
    for (const v of kmMode ? [0, lim / 2, lim] : [-lim, -lim / 2, 0, lim / 2, lim]) {
        svg += `<path d="M${L} ${y(v)} H${R}" stroke="var(--${v ? "line" : "sub"})" stroke-dasharray="${v ? "3 4" : "none"}"/><text x="${L - 9}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
    }
    let cursor = -100, day = "";
    for (const r of series) {
        const d = fmtDate(r);
        if (d !== day && x(r) - cursor > 58) {
            svg += `<text text-anchor="middle" x="${x(r)}" y="${H - 6}">${d}</text>`;
            cursor = x(r);
            day = d;
        }
    }
    const sy = (r) => y(fieldVal(r));
    const path = series
        .map((r, i) => (i && r.ms - series[i - 1].ms <= 21600000 ? "L" : "M") + x(r) + " " + sy(r))
        .join("");
    const r = series[point];
    svg += `<path d="M${x(r)} ${top}V${bot}" stroke="var(--gold)" stroke-dasharray="4 3"/><path d="${path}" stroke-linecap="round" stroke-linejoin="round" stroke-width="2.4" fill="none" stroke="var(--accent)"/>`;
    for (const z of series)
        svg += `<circle cx="${x(z)}" cy="${sy(z)}" r="${series.length > 90 ? 1.6 : 3}" fill="var(--accent)" stroke="var(--bg)" stroke-width="1"/>`;
    $("plot").innerHTML =
        svg +
            `<circle cx="${x(r)}" cy="${sy(r)}" r="5.4" fill="#ffac3d" stroke="var(--ink)" stroke-width="1.4"/></svg>`;
    $("plot").onclick = (e) => {
        const px = e.clientX - $("plot").getBoundingClientRect().left;
        selectPoint(series.reduce((best, r, i) => (Math.abs(x(r) - px) < Math.abs(x(series[best]) - px) ? i : best), 0));
    };
}
function mode(km) {
    kmMode = km;
    textAt("charttitle", km ? "Centre separation" : "Pressure difference");
    $("pressure").setAttribute("aria-pressed", String(!km));
    $("distance").setAttribute("aria-pressed", String(km));
    draw();
}
function bars() {
    const year = field("year").value;
    $("bars").innerHTML = Object.keys(names)
        .map((b) => {
        const rows = window.STORM.coverage.filter((r) => r.basin === b && (!year || r.season === year));
        const total = rows.reduce((s, r) => s + Number(r.times), 0), n = rows.reduce((s, r) => s + Number(r.paired_times), 0), p = total ? (n * 100) / total : 0;
        return `<div class="bar">${names[b]}<div class="track"><i data-css="width:${p}%"></i></div><span>${fmt(n)} / ${fmt(total)}</span><b>${total ? p.toFixed(1) + "%" : "—"}</b></div>`;
    })
        .join("");
}
function estimates() {
    const rows = window.STORM.estimates
        .filter((r) => r.basin === field("region").value && r.mode === field("sample").value)
        .sort((a, b) => +b.n_pairs - +a.n_pairs);
    $("estbody").innerHTML =
        rows
            .map((r) => `<tr><td>${label(r.left_source)} − ${label(r.right)}</td><td>${fmt(+r.n_storms)}</td><td>${fmt(+r.n_pairs)}</td><td>${(+r.mae_hpa).toFixed(2)}</td><td>${(+r.storm_mae_hpa).toFixed(2)}</td><td>${r.boot_low ? (+r.boot_low).toFixed(2) + " – " + (+r.boot_high).toFixed(2) : "—"}</td><td>${(+r.median_km).toFixed(2)}</td><td>${fmt(+r.n_split_950)}</td></tr>`)
            .join("") || '<tr><td colspan="8">No eligible comparisons in this basin.</td></tr>';
}
function download(name, content) {
    const a = document.createElement("a");
    a.download = name + ".csv";
    a.href = URL.createObjectURL(new Blob([content], { type: "text/csv" }));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function reset(s, pair = "", t = "") {
    field("find").value = field("basin").value = "";
    field("order").value = "cases";
    filter(s, pair, t);
}
function route() {
    $("notice").hidden = true;
    const [path, q] = location.hash.substring(1).split("?");
    const tab = ["coverage", "wind", "trends", "revisions", "identity", "atlas", "validation", "sources", "reunion", "regimes", "breaks", "reliability", "methods"].includes(path) ? path : "explore";
    for (const k of ["explore", "wind", "trends", "revisions", "identity", "atlas", "validation", "sources", "reunion", "regimes", "breaks", "reliability", "methods", "coverage"])
        $(k).hidden = tab !== k;
    document.querySelectorAll("nav a").forEach((el) => {
        if (el.getAttribute("href") === "#" + (tab === "sources" || tab === "reunion" ? "validation" : tab === "regimes" || tab === "breaks" || tab === "reliability" ? "atlas" : tab))
            el.setAttribute("aria-current", "page");
        else
            el.removeAttribute("aria-current");
    });
    if (tab === "wind")
        windRoute(new URLSearchParams(q));
    if (tab === "identity")
        identityRoute(new URLSearchParams(q));
    if (tab === "atlas")
        atlasRoute(new URLSearchParams(q));
    if (tab === "validation")
        validationRoute(new URLSearchParams(q));
    if (tab === "sources")
        sourcesRoute(new URLSearchParams(q));
    if (tab === "reunion")
        reunionRoute(new URLSearchParams(q));
    if (tab === "regimes")
        regimesRoute(new URLSearchParams(q));
    if (tab === "breaks")
        breaksRoute(new URLSearchParams(q));
    if (tab === "reliability")
        reliabilityRoute(new URLSearchParams(q));
    if (tab === "revisions")
        revisionRoute(new URLSearchParams(q));
    if (tab === "trends")
        trendsRoute(new URLSearchParams(q));
    if (tab === "explore") {
        if (q) {
            const p = new URLSearchParams(q), s = storms.get(p.get("sid") || "");
            const pair = p.get("pair") || "", t = p.get("utc") || "";
            if (!s || !s.rows.some((r) => r.a + "~" + r.b === pair && r.utc === t)) {
                reset();
                $("notice").hidden = false;
                textAt("notice", "Unknown record. Showing the opening example.");
            }
            else {
                reset(s, pair, t);
                mode(p.get("view") === "km");
            }
        }
        else if (!current)
            reset();
        else
            draw();
    }
    window.scrollTo(0, 0);
}
async function main() {
    // Follow the system theme until the reader picks one with the switch.
    const stored = () => {
        try {
            return localStorage.getItem("sl-theme") || "";
        }
        catch {
            return "";
        }
    };
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    document.documentElement.classList.toggle("dark", stored() ? stored() === "dark" : system.matches);
    system.addEventListener("change", (e) => {
        if (!stored())
            document.documentElement.classList.toggle("dark", e.matches);
    });
    $("theme").onclick = () => {
        const dark = document.documentElement.classList.toggle("dark");
        try {
            localStorage.setItem("sl-theme", dark ? "dark" : "light");
        }
        catch { }
    };
    const encoded = atob(window.STORM.csv);
    const bytes = Uint8Array.from(encoded, (c) => c.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    rawCSV = await new Response(stream).text();
    ingest(rawCSV);
    if (all.length !== 2041)
        throw Error("Unexpected edition");
    $("notice").hidden = true;
    $("basin").insertAdjacentHTML("beforeend", options);
    $("region").innerHTML = options;
    for (let n = 2024; n >= 1980; n--)
        $("year").add(new Option(String(n), String(n)));
    $("find").oninput = () => filter();
    for (const id of ["basin", "order"])
        $(id).onchange = () => filter();
    $("reset").onclick = () => reset();
    $("prev").onclick = () => {
        page--;
        choose(shown[page * pageSize]);
    };
    $("next").onclick = () => {
        page++;
        choose(shown[page * pageSize]);
    };
    $("pair").onchange = () => render(series[point].utc);
    $("pressure").onclick = () => mode(false);
    $("distance").onclick = () => mode(true);
    $("time").oninput = () => selectPoint(+field("time").value);
    $("earlier").onclick = () => selectPoint(point - 1);
    $("later").onclick = () => selectPoint(point + 1);
    $("obs").onclick = (e) => {
        const n = e.target.dataset.i;
        if (n != null)
            selectPoint(+n);
    };
    $("year").onchange = bars;
    $("region").onchange = $("sample").onchange = estimates;
    $("export").onclick = () => download(current.sid, [headerLine, ...current.rows.map((r) => r.line)].join("\n") + "\n");
    $("full").onclick = () => download("stormledger-0.12.0", rawCSV);
    $("est").onclick = () => {
        const r = window.STORM.estimates;
        download("stormledger-estimates", [Object.keys(r[0]).join(","), ...r.map((x) => Object.values(x).join(","))].join("\n") + "\n");
    };
    $("share").onclick = async () => {
        const link = location.href.split("#")[0] +
            "#explore?" +
            new URLSearchParams({
                sid: current.sid,
                pair: field("pair").value,
                utc: series[point].utc,
                view: kmMode ? "km" : "hPa",
            });
        try {
            await navigator.clipboard.writeText(link);
            textAt("share", "Copied");
            setTimeout(() => textAt("share", "Copy link"), 1800);
        }
        catch {
            window.prompt("Copy this link. File links require the same local path.", link);
        }
    };
    await setupWind();
    await setupRevisions();
    await setupIdentity();
    await setupAtlas();
    bars();
    estimates();
    route();
    window.addEventListener("hashchange", route);
    new ResizeObserver(draw).observe($("plot"));
}
main().catch((e) => {
    $("notice").hidden = false;
    textAt("notice", "Could not open the snapshot. Use a current browser with gzip stream support and keep the assets folder beside index.html.");
    console.error(e);
});
const windKey = (r) => r.left + "~" + r.right;
const windSize = 12;
let scopes = [], estimatesWind = [], windData = [], selectedWind = [], windPage = 0;
let windSelected;
let rowsHeader = "";
function readTable(t) {
    const lines = t.trim().split("\n"), keys = lines.shift().split(",");
    return lines.map((line) => {
        const cols = line.split(",");
        return Object.fromEntries(keys.map((k, i) => [k, cols[i]]));
    });
}
function windRoute(p) {
    const b = p.get("basin") || "WP", s = p.get("sample") || "d100";
    field("windBasin").value = Object.hasOwn(names, b) ? b : "WP";
    field("windSample").value = ["all", "d100", "d200"].includes(s) ? s : "d100";
    changeWind(p.get("pair") || "jtwc_wp~TOKYO", p.get("sid") || "2013306N07162");
}
function changeWind(pref, sid = "") {
    const rows = scopes.filter((r) => r.sample === field("windSample").value && r.basin === field("windBasin").value);
    const choices = rows.filter((r) => +r.included).sort((a, b) => +b.storms - +a.storms);
    const sel = $("windPair");
    sel.replaceChildren(...choices.map((r) => new Option(`${label(r.left)} (${r.left_min}m) / ${label(r.right)} (${r.right_min}m)`, windKey(r))));
    sel.disabled = choices.length === 0;
    $("windMain").hidden = sel.disabled;
    btn("windExport").disabled = sel.disabled;
    btn("windLink").disabled = sel.disabled;
    if (sel.disabled) {
        sel.add(new Option("No eligible pairs", ""));
        textAt("windInfo", rows.length
            ? "No pair reaches 30 storms. Largest available group: " +
                Math.max(...rows.map((r) => +r.storms)) +
                " storms."
            : "No matched wind reports under this filter.");
        return;
    }
    if (choices.some((r) => windKey(r) === pref))
        sel.value = pref;
    const test = (r) => r.sample === field("windSample").value &&
        r.basin === field("windBasin").value &&
        windKey(r) === sel.value;
    const series = estimatesWind.filter(test), first = series[0];
    selectedWind = windData
        .filter(test)
        .sort((a, b) => +a.rank_a - +b.rank_a || a.sid.localeCompare(b.sid));
    const a = label(first.left), b = label(first.right);
    textAt("windInfo", fmt(+first.matches) +
        " shared times · Peaks use only the selected distance sample. Averaging periods are in minutes.");
    textAt("windTotal", fmt(selectedWind.length) + " storms");
    textAt("axes", "Horizontal axis · " + a + "     /     Vertical axis · " + b);
    textAt("leftName", a + " rank");
    textAt("rightName", b + " rank");
    textAt("tau", (+first.tau_b).toFixed(3));
    textAt("rho", (+first.spearman).toFixed(3));
    textAt("topTen", (+first.top10_overlap * 100).toFixed(1) + "%");
    textAt("middle", (+first.median_rank_gap).toFixed(1));
    textAt("tieRange", first.min_shared10 === first.max_shared10
        ? "All ways of breaking ties give " + first.min_shared10 + " shared storms in the top ten."
        : "Breaking ties to make two lists of ten gives between " +
            first.min_shared10 +
            " and " +
            first.max_shared10 +
            " shared storms.");
    const converted = series.length === 2;
    textAt("scenarioTitle", converted
        ? "Conversion sensitivity"
        : first.scenario === "ranks"
            ? "Different averaging periods"
            : "Ten-minute peaks");
    if (first.scenario === "ranks") {
        $("scenarios").replaceChildren();
        textAt("windNote", first.left.startsWith("jtwc") && first.right !== "NEWDELHI" && first.right !== "CMA"
            ? "Rank comparison only. Select a distance screen to test two at-sea assumptions for this pair."
            : "Rank comparison only. This edition does not impose a common wind scale on these records.");
    }
    else {
        $("scenarios").innerHTML =
            `<p class="windSub">Mean peak gap in knots · ${a} minus ${b}</p>` +
                series
                    .map((r) => `<div class="factor"><div class="row"><b>${r.scenario === "sea93" ? "At sea × 0.93" : r.scenario === "legacy88" ? "Historical × 0.88" : "Reported scale"}</b><strong>${+r.mean_gap_kt > 0 ? "+" : ""}${(+r.mean_gap_kt).toFixed(2)} kt</strong></div><p>95% interval ${(+r.boot_low).toFixed(2)} to ${(+r.boot_high).toFixed(2)} kt</p><p>Only ${a} ≥64 kt <b>${r.left_only_64}</b> · Only ${b} ≥64 kt <b>${r.right_only_64}</b></p></div>`)
                    .join("");
        textAt("windNote", converted
            ? "Changing the factor changes the 64 kt classification for " +
                (+first.left_only_64 -
                    +series[1].left_only_64 +
                    (+series[1].right_only_64 - +first.right_only_64)) +
                " storms. Ranks stay fixed. Distance is a proxy for exposure."
            : "Both sources report ten-minute winds. The 64 kt screen is illustrative.");
    }
    windSelected = selectedWind.find((r) => r.sid === sid) || selectedWind[0];
    field("windFind").value = "";
    field("windSort").value = "rank_a";
    windPage = 0;
    windTable();
    scatter();
}
function scatter() {
    if (!windSelected || $("windMain").hidden || $("wind").hidden)
        return;
    const w = Math.max(210, $("scatter").clientWidth), h = Math.min(400, w * 0.86), n = selectedWind.length;
    const x = (r) => 36 + ((w - 55) * (r - 1)) / (n - 1), y = (r) => 14 + ((h - 43) * (r - 1)) / (n - 1);
    let svg = `<svg role="img" aria-label="Paired storm ranks, rank one at upper left. Values in Storm ledger." viewBox="0 0 ${w} ${h}">`;
    for (let i = 0; i <= 4; i++) {
        const t = Math.max(1, Math.round((i * n) / 4)), u = x(t), v = y(t);
        svg += `<path d="M36 ${v}H${w - 19}M${u} 14V${h - 29}" stroke="var(--line)"/><text x="30" y="${v + 4}" text-anchor="end">${t}</text><text x="${u}" y="${h - 8}" text-anchor="middle">${t}</text>`;
    }
    svg += `<path d="M36 14L${w - 19} ${h - 29}" stroke="var(--sub)" stroke-dasharray="4 4"/><g fill="var(--accent)" fill-opacity=".43">`;
    for (const r of selectedWind)
        svg += `<circle cx="${x(+r.rank_a)}" cy="${y(+r.rank_b)}" r="${n > 400 ? 2.6 : 3.6}"/>`;
    const r = windSelected;
    $("scatter").innerHTML =
        svg +
            `</g><circle cx="${x(+r.rank_a)}" cy="${y(+r.rank_b)}" r="5.7" fill="#ffb441" stroke="var(--ink)" stroke-width="1.5"/></svg>`;
    $("scatter").onclick = (e) => {
        const rect = $("scatter").getBoundingClientRect();
        const dist = (z) => Math.hypot(x(+z.rank_a) - e.clientX + rect.left, y(+z.rank_b) - e.clientY + rect.top);
        windSelected = selectedWind.reduce((a, b) => (dist(a) <= dist(b) ? a : b));
        scatter();
    };
    textAt("picked", r.name +
        " · " +
        r.season +
        " · " +
        r.sid +
        "  /  " +
        label(r.left) +
        " #" +
        +r.rank_a +
        "  ·  " +
        label(r.right) +
        " #" +
        +r.rank_b);
}
function windTable() {
    const q = field("windFind").value.trim().toLowerCase().split(/\s+/);
    const sort = field("windSort").value;
    const val = (r) => (sort === "gap" ? -Math.abs(+r.rank_a - +r.rank_b) : +r[sort]);
    const rows = selectedWind
        .filter((r) => q.every((v) => (r.name + " " + r.sid + " " + r.season).toLowerCase().includes(v)))
        .sort((a, b) => val(a) - val(b));
    const n = Math.ceil(rows.length / windSize);
    windPage = Math.max(0, Math.min(windPage, n - 1));
    $("windRows").innerHTML =
        rows
            .slice(windPage * windSize, (windPage + 1) * windSize)
            .map((r) => `<tr><td><button data-sid="${r.sid}">${html(r.name || "Unnamed")} · ${r.sid}</button></td><td>${r.season}</td><td>${r.n}</td><td>${+r.rank_a}</td><td>${+r.rank_b}</td><td>${Math.abs(+r.rank_a - +r.rank_b)}</td><td>${plus(+r.lag_hours)}</td></tr>`)
            .join("") || '<tr><td colspan="7">No storm matches this search.</td></tr>';
    textAt("windPages", n ? `${windPage + 1} / ${n}` : "0 results");
    btn("windPrev").disabled = !windPage;
    btn("windNext").disabled = windPage + 1 >= n;
}
async function setupWind() {
    const bytes = Uint8Array.from(atob(window.WIND), (c) => c.charCodeAt(0));
    const csv = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    const [overview, stats, rows] = csv.split("\n\n");
    scopes = readTable(overview);
    estimatesWind = readTable(stats);
    windData = readTable(rows);
    rowsHeader = rows.split("\n", 1)[0];
    $("windBasin").innerHTML = options;
    for (const id of ["windBasin", "windSample", "windPair"])
        $(id).onchange = () => changeWind(field("windPair").value, windSelected?.sid);
    $("windFind").oninput = $("windSort").onchange = () => {
        windPage = 0;
        windTable();
    };
    $("windPrev").onclick = () => {
        windPage--;
        windTable();
    };
    $("windNext").onclick = () => {
        windPage++;
        windTable();
    };
    $("windRows").onclick = (e) => {
        const id = e.target.dataset.sid;
        if (!id)
            return;
        windSelected = selectedWind.find((r) => r.sid === id);
        scatter();
        $("picked").scrollIntoView({ block: "center" });
    };
    $("windExport").onclick = () => download(["wind", field("windBasin").value, field("windSample").value, field("windPair").value].join("-"), [rowsHeader, ...selectedWind.map((r) => Object.values(r).join(","))].join("\n") + "\n");
    $("windStats").onclick = () => download("wind-estimates", stats + "\n");
    $("windScopes").onclick = () => download("wind-scope", overview + "\n");
    $("windLink").onclick = async () => {
        const link = location.href.split("#")[0] +
            "#wind?" +
            new URLSearchParams({
                basin: field("windBasin").value,
                sample: field("windSample").value,
                pair: field("windPair").value,
                sid: windSelected.sid,
            });
        try {
            await navigator.clipboard.writeText(link);
            textAt("windLink", "Copied");
            setTimeout(() => textAt("windLink", "Copy study link"), 1600);
        }
        catch {
            window.prompt("Copy study link", link);
        }
    };
    new ResizeObserver(scatter).observe($("scatter"));
}
const trendPair = (r) => r.left + "~" + r.right;
const trendFmt = (v) => (v === "" ? "—" : (+v).toFixed(2).replace("-", "−"));
const trendRange = (r, a, b) => trendFmt(r[a]) + " to " + trendFmt(r[b]);
function trendCSV(name, rows) {
    download("stormledger-" + name, [Object.keys(rows[0]).join(","), ...rows.map((r) => Object.values(r).join(","))].join("\n") + "\n");
}
function trendsRoute(params) {
    let pool = window.TRENDS.fits;
    const valid = new URLSearchParams();
    const labels = {
        pair: "Two archives",
        triple: "Three archives",
        d100: "≥ 100 km",
        d200: "≥ 200 km",
        sea93: "1 min × 0.93",
        legacy88: "1 min × 0.88",
        native10: "Both 10 min",
    };
    function choose(id, key, preferred, choices, format) {
        const sel = $(id);
        sel.replaceChildren(...choices.map((k) => new Option(format(k), k)));
        const choice = params.get(key) || preferred;
        sel.value = choices.includes(choice) ? choice : choices.includes(preferred) ? preferred : choices[0];
        sel.disabled = choices.length === 1;
        valid.set(key, sel.value);
        sel.onchange = () => {
            valid.set(key, sel.value);
            trendsRoute(valid);
            history.replaceState(null, "", "#trends?" + valid.toString());
        };
        return sel.value;
    }
    function filter(id, key, preferred, format = (k) => labels[k], read = (r) => r[key]) {
        const choice = choose(id, key, preferred, [...new Set(pool.map(read))], format);
        pool = pool.filter((r) => read(r) === choice);
    }
    filter("tBasin", "basin", "WP", (v) => names[v]);
    filter("tPair", "pair", { WP: "jtwc_wp~TOKYO", SI: "jtwc_sh~REUNION", SP: "jtwc_sh~WELLINGTON" }[pool[0].basin], (v) => v.split("~").map(label).join(" / "), trendPair);
    filter("tClock", "clock", "pair");
    filter("tSample", "sample", "d100");
    filter("tScale", "scale", "sea93");
    pool.sort((a, b) => +a.start - +b.start);
    const windows = pool.filter((w) => +w.start % 10 === 0);
    textAt("tScan", pool.length > 3 ? "Use Seasons above to try every starting year from 1980 to 2000." : "");
    filter("tStart", "start", "1980", (v) => v + "–2024");
    const r = pool[0], a = label(r.left), b = label(r.right);
    const rows = window.TRENDS.annual.filter((s) => ["clock", "sample", "basin", "left", "right", "scale"].every((k) => s[k] === r[k]) &&
        s.season >= r.start);
    const ok = r.status === "ok";
    $("tResult").hidden = $("tDetails").hidden = !ok;
    $("tFail").hidden = ok;
    textAt("tN", fmt(+r.storms) +
        " storms in " +
        r.seasons +
        " of " +
        (2025 - +r.start) +
        " seasons meeting the minimum · " +
        (r.clock === "triple" ? "Joint JTWC, Tokyo and HKO times" : "Shared times for this pair"));
    textAt("tA", a + " · kt");
    textAt("tB", b + " · kt");
    $("tRows").innerHTML = rows
        .map((s) => `<tr><td>${s.season}</td><td>${s.storms}</td><td>${s.times}</td><td>${trendFmt(s.a_kt)}</td><td>${trendFmt(s.b_kt)}</td><td>${trendFmt(s.gap_kt)}</td></tr>`)
        .join("");
    $("tAll").onclick = () => trendCSV("fits", window.TRENDS.fits);
    $("tCsv").onclick = () => trendCSV([r.basin, r.left, r.right, r.clock, r.sample, r.scale, r.start].join("-"), rows);
    const view = field("tView");
    view.value = params.get("view") === "levels" ? "levels" : "gap";
    valid.set("view", view.value);
    view.onchange = () => {
        valid.set("view", view.value);
        trendsRoute(valid);
        history.replaceState(null, "", "#trends?" + valid.toString());
    };
    textAt("tCopy", "Copy link");
    $("tCopy").onclick = async () => {
        const url = location.href.split("#")[0] + "#trends?" + valid.toString();
        history.replaceState(null, "", url);
        try {
            await navigator.clipboard.writeText(url);
            textAt("tCopy", "Link copied");
        }
        catch {
            textAt("tCopy", "Copy address bar");
        }
    };
    if (!ok) {
        textAt("tReason", (r.status === "edge"
            ? "One end of the series has no usable season within three years."
            : "Fewer than 80% of seasons have three or more storms.") +
            " Omitted seasons include all years with fewer than three matched storms. See the counts below or change the reporting pair or window.");
        return;
    }
    const series = [
        ["a", a],
        ["b", b],
        ["gap", "Paired gap"],
    ];
    $("tCards").innerHTML = series
        .map(([k, name]) => `<div><span>${name}</span><b>${trendFmt(r[k + "_slope"])}</b><small>${trendRange(r, k + "_lo", k + "_hi")}</small></div>`)
        .join("");
    textAt("tSummary", `Slopes in kt per decade with approximate 95% intervals. The interval for ${a} minus ${b} ${+r.gap_lo <= 0 && +r.gap_hi >= 0 ? "includes zero" : "lies " + (+r.gap_lo > 0 ? "above" : "below") + " zero"}.`);
    $("tWindows").innerHTML = windows
        .map((w) => `<button data-start="${w.start}" aria-pressed="${r === w}">${w.start}–2024 <b>${trendFmt(w.gap_slope)}</b>${w.status === "ok" ? "gap" : "omitted"}</button>`)
        .join("");
    $("tWindows")
        .querySelectorAll("button")
        .forEach((el) => (el.onclick = () => {
        field("tStart").value = el.dataset.start;
        $("tStart").dispatchEvent(new Event("change"));
    }));
    $("tStats").innerHTML = series
        .map(([k, name]) => `<tr><td>${name}</td><td>${trendFmt(r[k + "_slope"])}</td><td>${trendRange(r, k + "_lo", k + "_hi")}</td><td>${trendFmt(r[k + "_sen"])}</td><td>${trendRange(r, k + "_omit_min", k + "_omit_max")}</td></tr>`)
        .join("");
    textAt("tLag", `Gap intervals in kt per decade range from ${trendRange(r, "lag0_lo", "lag0_hi")} at lag 0 and ${trendRange(r, "lag4_lo", "lag4_hi")} at lag 4. Omitting each season in turn measures leverage.`);
    textAt("tKnot", r.knot
        ? `The closest two-segment fit to the gap bends in ${r.knot}. Its slopes are ${trendFmt(r.before)} and ${trendFmt(r.after)} kt per decade. Searching across years reduces in-sample squared error by ${(100 * +r.gain).toFixed(1)}%. The selected date is exploratory and cannot identify a cause.`
        : "No bend was estimated.");
    textAt("tHistory", r.basin === "WP"
        ? "Routine aircraft reconnaissance ended in 1987 in this basin. Satellite techniques evolved over subsequent years. Compare the 1980, 1990 and 2000 starts to assess sensitivity to the period covered."
        : "Monitoring practices and reporting coverage can change through time. Compare the seasonal counts before interpreting shifts.");
    const year = field("tYear");
    year.min = r.start;
    year.value = r.end;
    const gap = view.value === "gap";
    $("tLegend").innerHTML =
        (gap ? `<b>● &nbsp;${a} − ${b}</b>` : `<b>● &nbsp;${a}</b><strong>■ &nbsp;${b}</strong>`) +
            "<span>knots</span>";
    function render() {
        if ($("trends").hidden || !ok)
            return;
        const pick = +year.value;
        const v = rows[pick - +r.start];
        textAt("tRead", v.season +
            " · " +
            v.storms +
            " storms · " +
            (v.a_kt
                ? `${a} ${trendFmt(v.a_kt)} · ${b} ${trendFmt(v.b_kt)} · Gap ${trendFmt(v.gap_kt)} kt`
                : "Below coverage floor"));
        drawTrend(rows, r, gap, pick);
    }
    year.oninput = render;
    $("tChart").onpointerdown = (e) => {
        const box = $("tChart").getBoundingClientRect();
        year.value = String(Math.round(+r.start + ((+r.end - +r.start) * (e.clientX - box.left - 36)) / (box.width - 58)));
        render();
    };
    window.onresize = render;
    render();
}
function drawTrend(rows, r, gap, year) {
    const width = Math.max(210, $("tChart").clientWidth);
    const h = 244;
    const keys = gap ? ["gap"] : ["a", "b"];
    const used = rows.filter((s) => s.a_kt);
    const avg = (k) => used.reduce((sum, s) => sum + +s[k], 0) / used.length;
    const prediction = (k, t) => avg(k + "_kt") + ((t - avg("season")) * +r[k + "_slope"]) / 10;
    const vals = keys.flatMap((k) => [
        prediction(k, +r.start),
        prediction(k, +r.end),
        ...used.map((s) => +s[k + "_kt"]),
    ]);
    if (gap)
        vals.push(0);
    const step = Math.max(2, Math.ceil((Math.max(...vals) - Math.min(...vals)) / 20) * 5);
    const lo = step * Math.floor(Math.min(...vals) / step), hi = step * Math.ceil(Math.max(...vals) / step);
    const x = (t) => 36 + ((width - 58) * (t - +r.start)) / (+r.end - +r.start), y = (v) => 12 + ((h - 48) * (hi - v)) / (hi - lo || 1);
    let svg = `<svg width="100%" height="${h}" viewBox="0 0 ${width} ${h}" role="img" aria-label="Seasonal ${gap ? "gap" : "winds"} and linear trends. Values available in the seasonal table." font-size="11" fill="var(--sub)">`;
    for (let i = lo; i <= hi; i += step)
        svg += `<path d="M36 ${y(i)}H${width - 22}" stroke="var(--${i ? "line" : "sub"})"/><text x="28" y="${y(i) + 4}" text-anchor="end">${i}</text>`;
    for (let i = +r.start; i <= 2024; i++) {
        if (i !== +r.start && i !== 2024 && (i % 10 !== 0 || x(2024) - x(i) < 40 || x(i) - 36 < 40))
            continue;
        svg += `<text x="${x(i)}" y="${h - 10}" text-anchor="middle">${i}</text>`;
    }
    svg += `<path d="M${x(year)} 10 V${h - 34}" stroke="var(--sub)" stroke-dasharray="2 3"/>`;
    for (const k of keys) {
        const col = k === "b" ? "var(--gold)" : "var(--blue)";
        let path = "", pts = "";
        for (const s of used) {
            const i = +s.season, u = x(i), v = y(+s[k + "_kt"]), size = i === year ? 4.3 : 2.4;
            path += (rows[i - +r.start - 1]?.a_kt ? "L" : "M") + u + " " + v;
            pts +=
                k === "b"
                    ? `<rect x="${u - size}" y="${v - size}" width="${2 * size}" height="${2 * size}"/>`
                    : `<circle cx="${u}" cy="${v}" r="${size}"/>`;
        }
        svg += `<g fill="${col}"><path d="${path}" stroke="${col}" stroke-width="1.5" fill="none" opacity=".75"/>${pts}<path d="M36 ${y(prediction(k, +r.start))}L${x(2024)} ${y(prediction(k, 2024))}" stroke="${col}" stroke-width="2" stroke-dasharray="6 4"/></g>`;
    }
    $("tChart").innerHTML = svg + "</svg>";
}
const revControls = ["rVersion", "rMetric", "rBasin", "rProvider", "rEra", "rMode"];
let revData = [], revEvents = [], revList = [], revPos = 0;
const revID = (r) => [r.sid, r.season, r.basin, r.provider].join("~");
const revSum = (rs, k) => rs.reduce((s, r) => s + +r[k], 0);
const revName = (r) => r.name || "UNNAMED";
function revRate(rs) {
    const n = revSum(rs, "matched");
    return n ? ((100 * revSum(rs, "changed")) / n).toFixed(2) + "%" : "—";
}
function revDownload(stem, rs) {
    if (rs.length)
        download(stem, [Object.keys(rs[0]).join(","), ...rs.map((r) => Object.values(r).join(","))].join("\n") + "\n");
}
async function setupRevisions() {
    const b = Uint8Array.from(atob(window.REVISIONS), (c) => c.charCodeAt(0));
    const [panel, events] = (await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).text()).split("\n\n");
    revData = readTable(panel);
    revEvents = readTable(events);
    if (revData.length !== 65986 || revEvents.length !== 13862)
        throw Error("Wrong revision release");
    $("rBasin").innerHTML = '<option value="">All basins</option>' + options;
    $("rEra").innerHTML =
        '<option value="">All seasons</option>' +
            [
                2020, 2010, 2000, 1990, 1980, 1970, 1960, 1950, 1940, 1930, 1920, 1910, 1900, 1890, 1880, 1870,
                1860, 1850,
            ]
                .map((y) => `<option value="${y}">${y}s</option>`)
                .join("");
    for (const id of revControls)
        $(id).onchange = () => {
            field("rFind").value = "";
            refreshRevisions("");
        };
    $("rFind").oninput = () => pickRevision("");
    $("rReset").onclick = () => revisionRoute(new URLSearchParams());
    $("rExamples")
        .querySelectorAll("button[data-case]")
        .forEach((el, i) => {
        el.onclick = () => revisionRoute(new URLSearchParams({
            rMetric: i === 2 ? "pressure" : "wind",
            record: [
                "2018348S08093~2019~SI~BOM",
                "1971249N26289~1971~NA~hurdat_atl",
                "2003034S12117~2003~SI~BOM",
            ][i],
        }));
    });
}
function setRev(k, v) {
    const sel = $(k);
    sel.value = v;
    if (sel.selectedIndex < 0)
        sel.selectedIndex = 0;
}
function revisionRoute(p) {
    for (const k of revControls)
        setRev(k, p.get(k) || "");
    field("rFind").value = "";
    refreshRevisions(p.get("record") ?? "2018348S08093~2019~SI~BOM", p.get("rProvider") || "");
}
let revPool = [];
function refreshRevisions(id, preferred = field("rProvider").value) {
    const [version, metric, basin] = revControls.map((k) => field(k).value), modern = version === "modern";
    const e = $("rEra");
    e.options[1].disabled = !modern;
    if (!modern && e.value === "2020")
        e.value = "";
    const base = revData.filter((r) => r.transition === version &&
        r.metric === metric &&
        (!basin || r.basin === basin) &&
        (!e.value || Math.floor(+r.season / 10) * 10 === +e.value));
    $("rProvider").replaceChildren(new Option("All sources", ""), ...[...new Set(base.map((r) => r.provider))].sort().map((v) => new Option(label(v), v)));
    setRev("rProvider", preferred);
    const source = field("rProvider").value;
    revPool = base.filter((r) => !source || r.provider === source);
    const rows = revPool;
    textAt("rContext", modern
        ? "28 May 2024 → 13 December 2026 · Original intensity reports through the 2022 season."
        : "30 September 2016 → 28 May 2024 · Legacy comparison through 2015. Source layouts and precision differ. " +
            fmt(revSum(rows, "grid_equal")) +
            " differences disappear on a whole-unit grid.");
    const sum = (k) => fmt(revSum(rows, k));
    $("rTotals").innerHTML = [
        ["Matched values", sum("matched")],
        ["Changed", sum("changed")],
        ["Changed share", revRate(rows)],
        ["Earlier only", sum("old_only")],
        ["Later only", sum("new_only")],
    ]
        .map(([k, v]) => `<div>${k}<b>${v}</b></div>`)
        .join("");
    $("rRegions").innerHTML = Object.keys(names)
        .filter((k) => !basin || basin === k)
        .map((k) => {
        const rs = rows.filter((x) => x.basin === k);
        return ("<tr>" +
            [
                names[k],
                fmt(revSum(rs, "matched")),
                fmt(revSum(rs, "changed")),
                revRate(rs),
                ...["old_only", "new_only", "entered", "exited"].map((n) => fmt(revSum(rs, n))),
            ]
                .map((v) => "<td>" + v + "</td>")
                .join("") +
            "</tr>");
    })
        .join("");
    textAt("rThreshold", "Entered and exited count individual reports crossing " +
        (metric === "wind" ? "wind ≥ 64 kt." : "pressure ≤ 950 hPa.") +
        " These are illustrative cutoffs. Providers use different wind averaging periods.");
    btn("rCSV").disabled = !rows.length;
    $("rCSV").onclick = () => revDownload("stormledger-" + version + "-" + metric, rows);
    pickRevision(id);
}
function pickRevision(id) {
    const q = field("rFind").value.trim().toUpperCase(), mode = field("rMode").value;
    revList = revPool.filter((r) => (r.sid + " " + revName(r)).includes(q) &&
        (mode === "all" ||
            (mode === "changes" && +r.changed > 0) ||
            (mode === "coverage" && +r.old_only + +r.new_only > 0) ||
            (mode === "cross" && +r.entered + +r.exited > 0) ||
            (mode === "extremes" && +r.total_extreme !== 0)));
    revList.sort((a, b) => +b.changed - +a.changed || +b.matched - +a.matched || +b.season - +a.season);
    revPos = Math.max(0, revList.findIndex((r) => revID(r) === id));
    drawRevision();
}
function drawRevision() {
    const page = Math.floor(revPos / 6) * 6, r = revList[revPos];
    $("rList").replaceChildren(...revList.slice(page, page + 6).map((t, i) => {
        const button = document.createElement("button");
        button.innerHTML = `<span>${html(revName(t))} · ${t.season} <b>${t.changed} / ${t.matched}</b></span><small>${t.basin} · ${html(label(t.provider))} · ${t.sid}</small>`;
        button.setAttribute("aria-pressed", String(r === t));
        button.onclick = () => {
            revPos = page + i;
            drawRevision();
        };
        return button;
    }));
    const selected = $("rList").querySelector("button[aria-pressed=true]");
    if (selected) {
        const list = $("rList");
        const top = selected.getBoundingClientRect().top - list.getBoundingClientRect().top;
        if (top < 0 || top + selected.offsetHeight > list.clientHeight)
            list.scrollTop += top;
    }
    textAt("rPages", r ? `${page + 1}–${Math.min(page + 6, revList.length)} of ${fmt(revList.length)}` : "0 records");
    btn("rPrev").disabled = !page;
    btn("rNext").disabled = page + 6 >= revList.length;
    $("rPrev").onclick = () => {
        revPos = page - 6;
        drawRevision();
    };
    $("rNext").onclick = () => {
        revPos = page + 6;
        drawRevision();
    };
    $("rZero").hidden = !!r;
    $("rStory").hidden = !r;
    if (!r)
        return;
    const wind = r.metric === "wind", unit = wind ? "kt" : "hPa", extreme = wind ? "peak wind" : "minimum pressure";
    textAt("rMeta", names[r.basin] + " · " + label(r.provider) + " · " + r.sid);
    textAt("rTitle", revName(r) + " · " + r.season);
    textAt("rCaption", `${r.changed} of ${r.matched} matched reports changed. ${r.old_only} reports appear only in the earlier selection and ${r.new_only} only in the later one.`);
    textAt("rExtreme", "Change in " + extreme + " · " + unit);
    $("rDecomp").innerHTML = [
        ["Common times", r.common_extreme],
        ["Coverage effect", r.support],
        ["All times", r.total_extreme],
    ]
        .map(([k, v]) => `<div>${k}<b>${v === "" ? "—" : plus(+v)}</b></div>`)
        .join("");
    textAt("rMeaning", !+r.matched
        ? "No shared report times. The change cannot be separated into components."
        : +r.total_extreme * +r.common_extreme < 0
            ? "The direction reverses when each edition uses its full set of times. Compare the matched reports below."
            : "Common-time change plus the coverage effect equals the full change. Positive numbers mean higher values in the later edition.");
    const events = revEvents.filter((e) => e.transition === r.transition && e.metric === r.metric && revID(e) === revID(r));
    btn("rEvents").disabled = !events.length;
    $("rEvents").onclick = () => revDownload(r.sid + "-" + r.metric + "-changes", events);
    textAt("rLink", "Copy link");
    $("rLink").onclick = async () => {
        const params = new URLSearchParams(revControls.map((k) => [k, field(k).value]));
        params.set("record", revID(r));
        const url = location.href.split("#")[0] + "#revisions?" + params;
        history.replaceState(null, "", url);
        try {
            await navigator.clipboard.writeText(url);
            textAt("rLink", "Link copied");
        }
        catch {
            textAt("rLink", "Copy address bar");
        }
    };
    $("rDetail").hidden = !events.length;
    $("rBody").innerHTML = events
        .map((e) => `<tr><td>${e.utc}</td><td>${plus(+e.delta)} ${unit}</td><td>${+e.crossing === 0 ? "—" : +e.crossing > 0 ? "Entered" : "Exited"}</td></tr>`)
        .join("");
    $("rChart").replaceChildren();
    textAt("rRead", events.length
        ? "Select a bar to inspect its time and signed change."
        : "No changed matched reports in this selection.");
    if (!events.length)
        return;
    const max = Math.max(...events.map((e) => Math.abs(+e.delta)));
    const chart = document.createElement("div");
    chart.className = "rBars";
    const title = document.createElement("h3");
    title.textContent = "Changed reports in time order · " + unit;
    const axis = document.createElement("div");
    axis.className = "rAxis";
    axis.innerHTML = `<span>+${max}</span><span>0</span><span>−${max}</span>`;
    for (const e of events) {
        const el = document.createElement("button"), v = +e.delta;
        const msg = e.utc + " UTC · " + plus(v) + " " + unit + (+e.crossing ? " · Threshold crossed" : "");
        el.title = msg;
        el.setAttribute("aria-label", msg);
        el.innerHTML = `<i data-css="${v > 0 ? "bottom" : "top"}:50%;background:var(--${v > 0 ? "blue" : "gold"});height:${(Math.abs(v) * 47) / max}%"></i>`;
        el.onfocus = el.onpointerenter = el.onclick = () => textAt("rRead", msg);
        chart.appendChild(el);
    }
    $("rChart").append(title, axis, chart);
}
const idLabels = {
    corroborated: "Track + ATCF code",
    geometry: "Track only",
    split: "Possible split",
    merge: "Possible merge",
    eligibility: "Eligibility changed",
    role_only: "Alternate track only",
    wide_only: "Wide screen only",
    reserved: "Retained ID",
    no_reports: "No eligible reports",
    unresolved: "Unresolved",
};
const idNotes = {
    corroborated: "The tracks overlap in time and space and share a single ATCF code. This is a candidate link.",
    geometry: "The tracks meet the position rule. At least one lacks a usable ATCF code.",
    split: "One earlier track overlaps multiple later tracks. Review the individual time spans before interpreting changes.",
    merge: "Multiple earlier tracks overlap one later track. These records are excluded from the one-to-one replay.",
    role_only: "This ID occurs in a secondary track in the other edition. No qualifying main-track link was found.",
    eligibility: "Both editions have this main-track ID. Only one contributes eligible wind or pressure values.",
    unresolved: "No main-track candidate meets even the wide screen. The record may still have a counterpart.",
    wide_only: "This link requires the wider distance or overlap limits. It is excluded from the replay.",
    reserved: "An identifier is already present in both main-track inventories. This case requires review.",
    no_reports: "A nearby track has no eligible wind or pressure report in the comparison.",
};
let idCases = [], idEdges = [], idReplay = [], idVisible = [], idPos = 0;
const idHome = "2018141N08059";
async function setupIdentity() {
    const bytes = Uint8Array.from(atob(window.IDENTITIES), (c) => c.charCodeAt(0));
    const text = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
    let nature;
    [idEdges, idCases, idReplay, nature] = text.split("\n\n").map(readTable);
    const renderMatrix = () => {
        const rs = nature.filter((r) => r.cohort === field("iGroup").value);
        const labels = {
            DS: "Disturbance",
            TS: "Tropical",
            ET: "Extratropical",
            SS: "Subtropical",
            NR: "Not reported",
            MX: "Mixed",
        };
        textAt("iTypes", fmt(revSum(rs.filter((x) => x.old_label !== x.new_label), "clocks")) +
            " of " +
            fmt(revSum(rs, "clocks")) +
            " shared times have a different storm type code.");
        $("iMatrix").innerHTML = Object.keys(labels)
            .map((a) => "<tr><td>" +
            labels[a] +
            " · " +
            a +
            "</td>" +
            Object.keys(labels)
                .map((b) => {
                const n = revSum(rs.filter((t) => t.old_label === a && t.new_label === b), "clocks");
                return ('<td data-css="background:var(' +
                    (a === b ? "--pale" : n ? "--soft" : "--bg") +
                    ')">' +
                    fmt(n) +
                    "</td>");
            })
                .join("") +
            "</tr>")
            .join("");
    };
    $("iGroup").onchange = renderMatrix;
    renderMatrix();
    $("iClass").replaceChildren(new Option("All evidence categories", ""), ...Object.entries(idLabels).map(([v, k]) => new Option(k + " (" + idCases.filter((r) => r.status === v).length + ")", v)));
    $("iBasin").innerHTML = '<option value="">All basins</option>' + options;
    for (const k of ["iClass", "iBasin"])
        $(k).onchange = () => filterCases("");
    $("iFind").oninput = () => filterCases("");
    for (const [k, v] of Object.entries({
        iSplit: idHome,
        iMerge: "2021029S14144",
        iMatch: "2018079S09162",
        iUnknown: "2022247N26147",
        iReset: idHome,
    })) {
        $(k).onclick = () => identityRoute(new URLSearchParams({ sid: v }));
    }
    $("iExport").onclick = () => revDownload("stormledger-identity-cases", idVisible);
    $("iSave").onclick = () => revDownload("stormledger-identity-replay", idReplay);
    const roles = new Set(idCases.filter((r) => r.other_role).map((r) => r.sid));
    const coded = idReplay.filter((r) => r.status === "corroborated");
    const conservative = coded.filter((r) => r.grade === "strict" && !roles.has(r.old_sid) && !roles.has(r.new_sid));
    const groups = [
        ["Original IDs", []],
        ["Conservative", conservative],
        ["Track + ATCF code", coded],
        ["All one-to-one candidates", idReplay],
    ];
    $("iScenarios").innerHTML = groups
        .map(([title, rs]) => {
        const matches = revSum(rs, "matched"), changes = revSum(rs, "changed");
        return `<tr><td>${title}</td><td>${new Set(rs.map((r) => r.old_sid)).size}</td><td>${fmt(matches)}</td><td>${fmt(changes)}</td><td>${((100 * (1474 + changes)) / (665148 + matches)).toFixed(3)}%</td></tr>`;
    })
        .join("");
}
function identityRoute(p) {
    for (const k of ["iClass", "iFind", "iBasin"])
        field(k).value = "";
    filterCases(p.get("sid") || idHome);
}
function filterCases(id) {
    const q = field("iFind").value.trim().toUpperCase(), group = field("iClass").value, basin = field("iBasin").value;
    idVisible = idCases.filter((r) => (!basin || r.basins.split("|").includes(basin)) &&
        (!group || r.status === group) &&
        (!q ||
            (r.name + " " + r.sid).includes(q) ||
            idEdges.some((e) => (e.old_sid === r.sid || e.new_sid === r.sid) &&
                [e.old_sid, e.new_sid, e.old_name, e.new_name].join(" ").includes(q))));
    idVisible.sort((a, b) => +b.season - +a.season || a.sid.localeCompare(b.sid));
    idPos = Math.max(0, idVisible.findIndex((r) => r.sid === id));
    drawIdentity();
}
function drawIdentity() {
    const c = idVisible[idPos], page = Math.floor(idPos / 6) * 6;
    $("iEmpty").hidden = !!c;
    $("iCase").hidden = !c;
    $("iList").replaceChildren(...idVisible.slice(page, page + 6).map((r, j) => {
        const b = document.createElement("button");
        b.setAttribute("aria-pressed", String(r === c));
        b.innerHTML = `<b>${html(r.name || "UNNAMED")} · ${r.season}</b><small>${r.basins} · ${idLabels[r.status]} · ${r.side}</small>`;
        b.onclick = () => {
            idPos = page + j;
            drawIdentity();
        };
        return b;
    }));
    textAt("iPages", c ? `${page + 1}–${Math.min(page + 6, idVisible.length)} of ${idVisible.length}` : "0 cases");
    btn("iPrev").disabled = !page;
    btn("iNext").disabled = page + 6 >= idVisible.length;
    btn("iExport").disabled = !c;
    $("iPrev").onclick = () => {
        idPos = page - 6;
        drawIdentity();
    };
    $("iNext").onclick = () => {
        idPos = page + 6;
        drawIdentity();
    };
    if (!c)
        return;
    textAt("iMeta", idLabels[c.status] + " · " + c.basins + " · " + c.season);
    textAt("iTitle", (c.name || "UNNAMED") + " · " + c.sid);
    textAt("iWhy", idNotes[c.status] +
        (c.other_role ? " The other edition lists this ID as " + c.other_role + "." : ""));
    textAt("iCopy", "Copy link");
    $("iCopy").onclick = async () => {
        const u = location.href.split("#")[0] + "#identity?sid=" + c.sid;
        history.replaceState(null, "", u);
        try {
            await navigator.clipboard.writeText(u);
            textAt("iCopy", "Link copied");
        }
        catch {
            textAt("iCopy", "Copy address bar");
        }
    };
    const first = idEdges.filter((r) => r.old_sid === c.sid || r.new_sid === c.sid);
    const linked = idEdges
        .filter((r) => first.some((e) => r.old_sid === e.old_sid || r.new_sid === e.new_sid))
        .sort((a, b) => a.first.localeCompare(b.first));
    $("iDiagram").hidden = $("iDetails").hidden = !linked.length;
    $("iDiagram").innerHTML =
        `<div class="iPair"><small>May 2024 · v04r00</small><small>December 2026 · v04r01</small></div>` +
            linked
                .map((r) => `<div class="iPair"><span>${html(r.old_name || "UNNAMED")}<small>${r.old_sid}</small></span><span>${html(r.new_name || "UNNAMED")}<small>${r.new_sid}</small></span></div>`)
                .join("");
    $("iRows").innerHTML = linked
        .map((r) => `<tr><td>${r.old_sid}</td><td>${r.new_sid}</td><td>${r.common}</td><td>${(+r.median_km).toFixed(2)}</td><td>${(+r.p90_km).toFixed(2)}</td><td>${r.atcf}</td><td>${r.nature_changes}</td></tr>`)
        .join("");
    const ts = (s) => Date.parse(s.replace(" ", "T") + "Z"), start = Math.min(...linked.map((r) => ts(r.first))), end = Math.max(...linked.map((r) => ts(r.last)));
    const pos = (v) => (100 * (ts(v) - start)) / Math.max(1, end - start);
    $("iClock").innerHTML = linked
        .map((r) => `<div class="iTime"><div class="row"><b>${r.common} shared times · ${(+r.median_km).toFixed(1)} km median</b><span>${r.first.slice(0, 10)} – ${r.last.slice(0, 10)}</span></div><div><i data-css="left:${pos(r.first)}%;width:${pos(r.last) - pos(r.first)}%;background:var(--${r.old_sid === r.new_sid ? "gold" : "blue"})"></i></div></div>`)
        .join("");
    textAt("iHint", linked.length
        ? "Bars follow the rows above from first to last shared UTC, including any gaps. Blue marks different IDs and amber marks retained IDs."
        : "");
    $("iNumbers").innerHTML =
        `<div>${c.side === "earlier" ? "Earlier" : "Later"} ID · wind values<b>${c.wind}</b></div><div>Pressure values<b>${c.pressure}</b></div>`;
    const pairs = idReplay.filter((r) => r.old_sid === c.sid || r.new_sid === c.sid);
    textAt("iReplay", pairs.length
        ? `If we link these IDs, ${revSum(pairs, "matched")} additional values can be compared. Of these, ${revSum(pairs, "changed")} differ between editions. The comparison holds season, basin, UTC, reporting source and field fixed.`
        : "No additional observations from this case enter the replay.");
}
let atlasRows = [];
const aSeasons = ["1980-1994", "1995-2009", "2010-2024"];
const aControl = ["Metric", "Period", "Grid", "Min", "Pair", "Cell"];
const aConfig = {
    position: [
        "Centre separation",
        "km",
        [30, 40, 50, 60, 75],
        10,
        "Great-circle distance between two reported centres. Original positions can be used even when intensity was filled.",
    ],
    pressure: [
        "Central pressure gap",
        "hPa",
        [3, 3.75, 4.5, 5.25, 6],
        1,
        "Absolute difference between original central pressures, with no wind threshold.",
    ],
    wind: [
        "Wind speed gap",
        "kt",
        [2, 3, 4, 5, 6],
        1,
        "Only reported ten-minute winds are compared. One-, two- and three-minute winds are excluded.",
    ],
    motion: [
        "24 h displacement gap",
        "km",
        [25, 32, 40, 48, 56],
        10,
        "Absolute difference in net distances travelled between two fixes exactly 24 hours apart. Cells refer to the end point. This measure ignores direction and path curvature.",
    ],
};
const aValue = (k) => field("a" + k).value;
const aPairName = (p) => (p === "all" ? "All eligible pairs" : p.split("~").map(label).join(" / "));
const aKey = (r) => r.west + "_" + r.south;
const aLon = (x) => (x === 0 || x === 180 ? x + "°" : x > 180 ? 360 - x + "°W" : x + "°E");
const aLat = (y) => Math.abs(y) + "°" + (y < 0 ? "S" : y > 0 ? "N" : "");
function aLabel(r) {
    const x = +r.west, y = +r.south, s = +r.area;
    return `${aLat(y)}–${aLat(y + s)} · ${aLon(x)}–${aLon(x + s)}`;
}
async function setupAtlas() {
    const bytes = Uint8Array.from(atob(window.ATLAS), (c) => c.charCodeAt(0));
    atlasRows = readTable(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text());
    for (const k of aControl.slice(0, 5))
        $("a" + k).onchange = () => renderAtlas(aValue("Pair"), aValue("Cell"));
    $("aZoom").onclick = () => {
        const large = $("aMap").classList.toggle("large");
        $("aZoom").setAttribute("aria-pressed", String(large));
        textAt("aZoom", large ? "Fit map" : "Enlarge");
        if (large)
            $("aFocus").scrollIntoView({ block: "nearest", inline: "center" });
    };
    $("aReset").onclick = () => atlasRoute(new URLSearchParams());
    $("aLink").onclick = async () => {
        const params = new URLSearchParams(aControl.map((k) => [k.toLowerCase(), aValue(k)]));
        const link = location.href.split("#")[0] + "#atlas?" + params;
        history.replaceState(null, "", link);
        try {
            await navigator.clipboard.writeText(link);
            textAt("aLink", "Link copied");
        }
        catch {
            textAt("aLink", "Copy address bar");
        }
    };
}
function atlasRoute(p) {
    $("aMap").classList.remove("large");
    $("aZoom").setAttribute("aria-pressed", "false");
    textAt("aZoom", "Enlarge");
    for (const k of aControl.slice(0, 4)) {
        const node = $("a" + k);
        node.value = p.get(k.toLowerCase()) || "";
        if (node.selectedIndex < 0)
            node.selectedIndex = 0;
    }
    renderAtlas(p.get("pair") || "all", p.get("cell") || "");
}
function renderAtlas(prefer, cell) {
    textAt("aLink", "Copy link");
    const metric = aValue("Metric"), period = aValue("Period"), grid = aValue("Grid"), min = +aValue("Min"), change = period === "change", s = +grid;
    const [title, unit, breaks, step, method] = aConfig[metric];
    const rows = atlasRows.filter((r) => r.metric === metric);
    const sources = rows
        .filter((r) => r.area === "world" && r.period === "all")
        .sort((a, b) => +b.storms - +a.storms);
    $("aPair").replaceChildren(...sources.map((r) => new Option(aPairName(r.pair), r.pair)));
    field("aPair").value = sources.some((r) => r.pair === prefer) ? prefer : "all";
    const pair = aValue("Pair");
    const own = rows.filter((r) => r.pair === pair && (r.area === grid || !r.west));
    const byKey = new Map(own.map((r) => [[r.area, aKey(r), r.period].join(":"), r]));
    const get = (r, p) => byKey.get([r.area, aKey(r), p].join(":"));
    const ok = (r) => !!r?.mean_abs && +r.storms >= min;
    const show = (v) => v.toFixed(2);
    const value = (r) => {
        if (!change)
            return ok(r) ? +r.mean_abs : null;
        const [a, m, b] = aSeasons.map((p) => get(r, p));
        return ok(a) && ok(m) && ok(b) ? +b.mean_abs - +a.mean_abs : null;
    };
    const display = (r) => !r || value(r) === null ? "—" : (change && value(r) > 0 ? "+" : "") + show(value(r));
    const active = own.filter((r) => r.period === (change ? "all" : period));
    const world = active.find((r) => r.area === "world");
    const cells = active
        .filter((r) => r.area === grid)
        .sort((a, b) => Number(value(b) !== null) - Number(value(a) !== null) || +b.storms - +a.storms);
    const supported = cells.filter((r) => value(r) !== null);
    const summary = change
        ? `<span><b>${supported.filter((r) => value(r) < 0).length}</b> cells with smaller gaps</span><span><b>${supported.filter((r) => value(r) > 0).length}</b> with larger gaps</span><span>2010–24 minus 1980–94</span>`
        : `<span><b>${fmt(+(world?.storms || 0))}</b> storms</span><span><b>${fmt(+(world?.comparisons || 0))}</b> comparisons</span><span>Storm mean <b>${display(world)} ${unit}</b></span><span>Pair-time mean <b>${ok(world) ? show(+world.mean_pooled) : "—"} ${unit}</b></span>`;
    $("aScope").innerHTML = summary + `<a href="#methods">Atlas protocol →</a>`;
    textAt("aTitle", title + (change ? " change" : "") + " · " + unit);
    const bins = change ? [-2 * step, -step, 0, step, 2 * step] : breaks;
    const colors = change
        ? ["#173c88", "#457fbe", "#a4d6f4", "#ffde9b", "#db8138", "#9b321e"]
        : ["#b8ede1", "#79d3d2", "#3caaca", "#2a7db4", "#374e99", "#3e226b"];
    const colour = (v) => v === null ? "url(#sparse)" : change && v === 0 ? "#ccc" : colors[bins.filter((n) => v >= n).length];
    const legends = colors.map((c, i) => `<span><i data-css="background:${c}"></i>${i === 0 ? "&lt; " + bins[0] : i === 5 ? "≥ " + bins[4] : bins[i - 1] + " to &lt; " + bins[i]}</span>`);
    $("aLegend").innerHTML =
        legends.join("") +
            (change ? '<span><i data-css="background:#ccc"></i>Zero</span>' : "") +
            '<span><i class="aStripe"></i>Below support</span>';
    const lines = Array.from({ length: 11 }, (_, i) => (i + 1) * 30)
        .map((x) => `<path d="M${x} -60V60"/><text x="${x}" y="68">${aLon(x)}</text>`)
        .join("") +
        [-30, 0, 30].map((y) => `<path d="M0 ${-y}H360"/><text x="10" y="${2 - y}">${aLat(y)}</text>`).join("");
    $("aMap").innerHTML =
        `<svg role="img" aria-label="${title}, select a grid cell below for exact values" viewBox="0 -60 360 131"><defs>
<path id="aCoast" d="${window.COAST}"/><clipPath id="aClip"><rect width="360" height="120" y="-60"/></clipPath>
<pattern id="sparse" width="2.5" height="2.5" patternUnits="userSpaceOnUse"><path d="M0 2.5L2.5 0" stroke="#8894a2" stroke-width=".6"/></pattern></defs>
<g clip-path="url(#aClip)"><rect width="360" height="120" y="-60" fill="var(--pale)"/>
<g fill="var(--line)" fill-rule="evenodd"><use href="#aCoast"/><use href="#aCoast" x="360"/></g></g>
<g class="aLines">${lines}</g>
${cells.map((r) => `<rect class="aTile" data-cell="${aKey(r)}" x="${r.west}" y="${-r.south - s}" width="${s}" height="${s}" fill="${colour(value(r))}"><title>${aLabel(r)} · ${display(r)} ${unit}</title></rect>`).join("")}
<g clip-path="url(#aClip)" stroke="var(--ink)" fill="none" stroke-width=".29" opacity=".45" pointer-events="none"><use href="#aCoast"/><use href="#aCoast" x="360"/></g>
<rect id="aFocus" width="${s}" height="${s}" stroke="#ffbb21" stroke-width="1.3" fill="none" pointer-events="none"/></svg>`;
    textAt("aRead", `${supported.length} of ${cells.length} occupied cells meet the minimum of ${min} storms and 5 seasons${change ? " in each of the three periods" : ""}. Unmarked areas have no matched records. ${change ? "Blue means smaller gaps. Orange means larger gaps." : "Darker shades indicate larger mean absolute differences."}`);
    const select = $("aCell");
    select.replaceChildren(...cells.map((r) => new Option(aLabel(r), aKey(r))));
    select.disabled = !cells.length;
    const inspect = (id) => {
        textAt("aLink", "Copy link");
        const r = cells.find((r) => aKey(r) === id) || cells[0];
        $("aFocus").style.display = r ? "" : "none";
        if (!r) {
            textAt("aDetails", "No comparisons for this period. Choose another period or reporting pair.");
            return;
        }
        select.value = aKey(r);
        $("aFocus").setAttribute("x", r.west);
        $("aFocus").setAttribute("y", String(-r.south - s));
        if ($("aMap").classList.contains("large"))
            $("aFocus").scrollIntoView({ block: "nearest", inline: "nearest" });
        const n = `<p>${fmt(+r.storms)} storms · ${r.seasons} seasons<br>${fmt(+r.times)} times · ${fmt(+r.comparisons)} comparisons</p>`;
        $("aDetails").innerHTML =
            `<strong>${display(r)} ${unit}</strong><small>${value(r) === null ? "Insufficient support" : change ? "Late minus early" : "Storm-weighted mean"}</small>` +
                (change
                    ? ""
                    : n +
                        (ok(r)
                            ? `<p>Across-storm SD <b>${show(+r.sd_storm)}</b><br>Pair-time mean <b>${show(+r.mean_pooled)}</b>${r.mean_signed ? "<br>Left − right <b>" + show(+r.mean_signed) + "</b>" : ""}</p>`
                            : "")) +
                "<table><thead><tr><th>Seasons</th><th>Storms</th><th>Mean</th></tr></thead><tbody>" +
                aSeasons
                    .map((p) => {
                    const q = get(r, p);
                    return `<tr><td>${p.replace("-", "–")}</td><td>${q?.storms || 0}</td><td>${ok(q) ? show(+q.mean_abs) : "—"}</td></tr>`;
                })
                    .join("") +
                "</tbody></table><small>Means use the same metric and pair.</small>";
    };
    select.onchange = () => inspect(select.value);
    $("aMap")
        .querySelectorAll(".aTile")
        .forEach((el) => (el.onclick = () => inspect(el.dataset.cell)));
    inspect(cell);
    const regions = ["world", ...Object.keys(names)].map((k) => active.find((r) => r.area === k));
    const heads = change
        ? ["Basin", ...aSeasons, "Change"]
        : ["Basin", "Storms", "Seasons", "Comparisons", "Storm mean", "Pair-time mean"];
    $("aHeaders").innerHTML = "<tr>" + heads.map((k) => "<th>" + k + "</th>").join("") + "</tr>";
    $("aRows").innerHTML = regions
        .map((r, i) => {
        const cols = change
            ? [
                ...aSeasons.map((p) => {
                    const q = r && get(r, p);
                    return ok(q) ? show(+q.mean_abs) : "—";
                }),
                display(r),
            ]
            : [
                fmt(+(r?.storms || 0)),
                r?.seasons || 0,
                fmt(+(r?.comparisons || 0)),
                display(r),
                ok(r) ? show(+r.mean_pooled) : "—",
            ];
        return ("<tr><td>" +
            (i ? Object.values(names)[i - 1] : "All matched storms") +
            "</td>" +
            cols.map((v) => "<td>" + v + "</td>").join("") +
            "</tr>");
    })
        .join("");
    textAt("aHelp", method +
        " Values in " +
        unit +
        ". A dash indicates insufficient support. " +
        (change
            ? "Basin changes use all matched storms within the basin, independently of cell support. Period differences can reflect reporting changes."
            : "Differences measure agreement, not error against a known track."));
    for (const [id, set, kind] of [
        ["aCSV", cells, "grid"],
        ["aRegionCSV", regions.filter(Boolean), "regions"],
    ]) {
        btn(id).disabled = !set.length;
        $(id).onclick = () => revDownload("stormledger-" + metric + "-" + kind + "-" + period, set.map((r) => {
            const extra = {
                min_storms: min.toString(),
                view: period,
                displayed: value(r) === null ? "" : value(r).toFixed(4),
            };
            if (change)
                for (const p of aSeasons) {
                    const q = get(r, p);
                    extra["mean_" + p] = ok(q) ? q.mean_abs : "";
                    extra["storms_" + p] = q?.storms || "0";
                    extra["seasons_" + p] = q?.seasons || "0";
                }
            return { ...r, ...extra };
        }));
    }
}
const evidence = window.RESEARCH;
const vID = (r) => r.basin + "_" + r.pair;
const vLabel = (r) => r.basin + " · " + aPairName(r.pair);
const vFmt = (n) => (+n).toFixed(2).replace("-", "−");
function validationRoute(p) {
    const pick = (id, key, def) => {
        const s = $(id);
        s.value = p.get(key) || def;
        if (s.selectedIndex < 0)
            s.value = def;
    };
    pick("vBasin", "basin", "all");
    pick("vBlock", "block", "3");
    const flags = evidence.source_exceptions;
    const storms = [...new Set(flags.map((r) => r.sid))];
    $("vStorm").replaceChildren(...storms.map((s) => new Option(s, s)));
    pick("vStorm", "storm", storms[0]);
    function trace() {
        textAt("vShare", "Copy link");
        const rows = flags.filter((r) => r.sid === field("vStorm").value);
        textAt("vTrace", rows.length +
            " unmatched Tokyo records in this comparison. Offsets show where the same fields appear in the JMA file relative to the archived UTC.");
        $("vRows").innerHTML = rows
            .map((r) => {
            const q = evidence.prior_trace.find((x) => x.utc === r.utc && x.sid === r.sid);
            return `<tr><td>${r.utc}</td><td>${r.single_offset_hours ? plus(+r.single_offset_hours) + " h" : "No unique hit"}</td><td>${q?.prior_identical === "1" ? "Yes" : "Unconfirmed"}</td></tr>`;
        })
            .join("");
    }
    trace();
    $("vStorm").onchange = trace;
    $("vFlagged").onclick = () => revDownload("stormledger-source-exceptions", flags);
    $("vReview").onclick = () => revDownload("stormledger-source-agreement", evidence.source_agreement);
    $("vCases").onclick = () => revDownload("stormledger-tokyo-hko", evidence.case_sensitivity);
    $("vScreen").onclick = () => revDownload("stormledger-pair-screen", evidence.pair_screen);
    const namesCase = {
        mean_km: "All eligible times",
        synoptic_km: "00, 06, 12, 18 UTC",
        capped_km: "Cap at 100 km",
        exact_km: "Exact source matches",
        clean_storm_km: "Exclude flagged storms",
    };
    $("vChecks").innerHTML = evidence.case_sensitivity
        .map((r) => `<tr><td>${namesCase[r.measure]}</td>${["early", "middle", "late", "delta"].map((k) => "<td>" + vFmt(r[k]) + "</td>").join("")}</tr>`)
        .join("");
    const metrics = (rows) => rows.map(([n, t]) => `<div><strong>${n}</strong>${t}</div>`).join("");
    const sample = evidence.source_agreement.filter((r) => r.scope === "case");
    $("vCounts").innerHTML = metrics([
        [fmt(revSum(sample, "archive")), "Tokyo records checked"],
        [fmt(revSum(sample, "full_match")), "Exact matches"],
        [fmt(flags.length), "Unmatched"],
        [fmt(flags.filter((r) => Math.abs(+r.single_offset_hours) === 6).length), "Same fields at ±6 h"],
    ]);
    const strata = evidence.composition[1];
    $("vMix").innerHTML = metrics([
        [strata.strata, "Grade × latitude groups"],
        [vFmt(strata.delta) + " km", "Supported change"],
        [vFmt(strata.within) + " km", "Within groups"],
        ["+" + vFmt(strata.mix) + " km", "Changing shares"],
    ]);
    function plot(pref) {
        const basin = field("vBasin").value, block = field("vBlock").value;
        const rows = evidence.pair_sensitivity
            .filter((r) => basin === "all" || r.basin === basin)
            .sort((a, b) => +a.delta - +b.delta);
        $("vSave").onclick = () => revDownload("stormledger-comparisons-" + basin, rows);
        $("vPair").replaceChildren(...rows.map((r) => new Option(vLabel(r), vID(r))));
        const x = (n) => ((70 + +n) / 70) * 100;
        $("vPlot").innerHTML =
            `<div class="vAxis"><span>Pair by basin</span><div>${[-70, -50, -30, -10, 0].map((n) => `<small data-css="left:${x(String(n))}%">${n}</small>`).join("")}</div><span>km</span></div>` +
                rows
                    .map((r) => `<button type="button" class="vLine" data-group="${vID(r)}"><span>${vLabel(r)}</span><div><i data-css="left:${x(r["low" + block])}%;width:${x(r["high" + block]) - x(r["low" + block])}%"></i><b data-css="left:${x(r.delta)}%"></b><em data-css="left:${x(r.capped)}%"></em></div><span>${vFmt(r.delta)}</span></button>`)
                    .join("");
        function focusPair(id) {
            textAt("vShare", "Copy link");
            const r = rows.find((r) => vID(r) === id) || rows.find((r) => vID(r) === "WP_TOKYO~HKO") || rows[0], sid = vID(r);
            field("vPair").value = sid;
            document
                .querySelectorAll(".vLine")
                .forEach((el) => el.setAttribute("aria-pressed", String(el.dataset.group === sid)));
            const counts = evidence.pair_screen.find((q) => vID(q) === sid);
            $("vOut").innerHTML =
                `<p>${names[r.basin]}</p><strong>${vFmt(r.delta)} km</strong><p>Central 95% range · ${block} season${block === "1" ? "" : "s"}<br>${vFmt(r["low" + block])} to ${vFmt(r["high" + block])} km</p>
 <table><thead><tr><th>Seasons</th><th>Storms</th><th>km</th></tr></thead><tbody>${["early", "middle", "late"].map((k, i) => `<tr><td>${aSeasons[i]}</td><td>${counts["n_" + k]}</td><td>${vFmt(r[k])}</td></tr>`).join("")}</tbody></table>
 <p>100 km cap <b>${vFmt(r.capped)} km</b><br>Six-hourly times <b>${vFmt(r.synoptic)} km</b></p>
 <p>Omitting one endpoint season at a time gives ${vFmt(r.omit_min)} to ${vFmt(r.omit_max)} km.</p>`;
            $("vAtlas").setAttribute("href", "#atlas?metric=position&period=change&pair=" + encodeURIComponent(r.pair));
        }
        focusPair(pref);
        $("vPair").onchange = () => focusPair(field("vPair").value);
        $("vPlot")
            .querySelectorAll(".vLine")
            .forEach((el) => (el.onclick = () => focusPair(el.dataset.group)));
    }
    plot(p.get("group") || "WP_TOKYO~HKO");
    for (const key of ["vBasin", "vBlock"])
        $(key).onchange = () => plot(field("vPair").value);
    $("vShare").onclick = async () => {
        const link = location.href.split("#")[0] +
            "#validation?" +
            new URLSearchParams({
                group: field("vPair").value,
                basin: field("vBasin").value,
                block: field("vBlock").value,
                storm: field("vStorm").value,
            });
        history.replaceState(null, "", link);
        try {
            await navigator.clipboard.writeText(link);
            textAt("vShare", "Link copied");
        }
        catch {
            textAt("vShare", "Copy address bar");
        }
    };
}
const sourceNames = {
    HKO: "Hong Kong Observatory",
    REU: "La Réunion",
    ATL: "NHC · Atlantic",
    PAC: "NHC · Pacific",
};
const sourceNote = {
    HKO: "Post-analysis CSVs and the HKO channel, grouped by UTC. The annual files start in 1985. Records are assigned to their actual calendar year.",
    REU: "Météo-France and the REUNION channel, grouped by UTC. Some native coordinates have hundredths of a degree. IBTrACS stores tenths in this extract.",
    ATL: "Atlantic HURDAT2 and the hurdat_atl channel. Matching uses ATCF code and exact UTC, including fixes between standard hours. This checks two publications of one source.",
    PAC: "Northeast and North Central Pacific HURDAT2 and hurdat_epa. Matching uses ATCF code and UTC. The separate cphc channel is outside this comparison.",
};
function sourcesRoute(p) {
    const { agency_totals: totals, agency_annual: annual, dual_windows: windows } = window.AGENCIES;
    const pick = (id, key, def) => {
        const n = $(id);
        n.value = p.get(key) || def;
        if (n.selectedIndex < 0)
            n.value = def;
    };
    pick("sMode", "mode", "exact");
    pick("sWindows", "windows", "aligned");
    let feed = Object.hasOwn(sourceNames, p.get("feed") || "") ? p.get("feed") : "HKO";
    const reset = () => textAt("sLink", "Copy link");
    const percent = (a, b) => (b ? ((100 * a) / b).toFixed(2) + "%" : "—");
    const nums = (r, keys) => keys.map((k) => "<td>" + fmt(+r[k]) + "</td>").join("");
    $("sCompare").innerHTML = totals
        .map((r) => `<tr><td>${sourceNames[r.feed]}</td>${nums(r, ["native_only", "archive_only", "shared", "exact", "different", "tenth_exact"])}</tr>`)
        .join("");
    $("sAll").onclick = () => revDownload("stormledger-agency-totals", totals);
    function pane(pref) {
        reset();
        const rows = annual.filter((r) => r.feed === feed), all = totals.find((r) => r.feed === feed);
        const mode = field("sMode").value, denom = mode === "complete_exact" ? "comparable" : "shared";
        const tabBtns = totals.map((r) => {
            const b = document.createElement("button");
            b.innerHTML = `${sourceNames[r.feed]}<small>${r.start}–${r.end}</small>`;
            b.dataset.feed = r.feed;
            b.setAttribute("aria-pressed", String(feed === r.feed));
            b.onclick = () => {
                feed = r.feed;
                pane("");
                document.querySelector('#sTabs [aria-pressed="true"]')?.focus({ preventScroll: true });
            };
            return b;
        });
        $("sTabs").replaceChildren(...tabBtns);
        $("sCSV").onclick = () => revDownload("stormledger-" + feed.toLowerCase() + "-annual", rows);
        textAt("sTitle", sourceNames[feed] + " · " + all.start + "–" + all.end);
        textAt("sMethod", sourceNote[feed]);
        textAt("sHint", {
            exact: "All fields require the same position, pressure and wind codes, including shared missing codes.",
            tenth_exact: "Sensitivity only. Both locations are rounded to a tenth of a degree. Wind and pressure codes are unchanged.",
            same_position: "Only coordinates are compared within each shared slot.",
            complete_exact: "The denominator is restricted to slots with pressure and wind present in both publications.",
        }[mode]);
        $("sTotals").innerHTML = [
            [fmt(+all[mode]), "Matches"],
            [fmt(+all[denom]), "Shared slots"],
            [percent(+all[mode], +all[denom]), "Agreement"],
        ]
            .map(([v, k]) => `<div><strong>${v}</strong>${k}</div>`)
            .join("");
        const year = $("sYear");
        year.replaceChildren(...rows.map((r) => new Option(r.year, r.year)));
        $("sPlot").innerHTML = rows
            .map((r, i) => {
            const share = percent(+r[mode], +r[denom]);
            return `<button data-year="${r.year}" title="${r.year} · ${share}" aria-label="${r.year} · ${share}" class="${+r[denom] ? "" : "noData"}"><i data-css="height:${+r[denom] ? share : "0%"}"></i>${i === 0 || i === rows.length - 1 || (i % 10 === 0 && i < rows.length - 4) ? "<small>" + r.year + "</small>" : ""}</button>`;
        })
            .join("");
        function inspect(y) {
            reset();
            const r = rows.find((r) => r.year === y) || rows.at(-1);
            year.value = r.year;
            $("sPlot")
                .querySelectorAll("button")
                .forEach((el) => el.setAttribute("aria-pressed", String(el.dataset.year === r.year)));
            $("sInspect").innerHTML =
                `<strong>${percent(+r[mode], +r[denom])}</strong><p>${fmt(+r[mode])} of ${fmt(+r[denom])} slots · ${$("sMode").selectedOptions[0].text}</p><table><tbody>${[
                    ["Agency rows", "native"],
                    ["IBTrACS rows", "archive"],
                    ["Agency only", "native_only"],
                    ["IBTrACS only", "archive_only"],
                    ["All shared slots", "shared"],
                    ["All fields equal", "exact"],
                    ["At 0.1°", "tenth_exact"],
                ]
                    .map(([title, key]) => "<tr><td>" + title + "</td><td>" + fmt(+r[key]) + "</td></tr>")
                    .join("")}</tbody></table>
 <p>${fmt(+r.single)} slots have one record on each side. Of these, ${fmt(+r.single_location_diff)} differ in position.</p>`;
        }
        year.onchange = () => inspect(year.value);
        $("sPlot")
            .querySelectorAll("button")
            .forEach((el) => (el.onclick = () => inspect(el.dataset.year)));
        inspect(pref);
    }
    function dual() {
        reset();
        const equal = field("sWindows").value === "equal", rs = equal ? windows.slice(3) : windows.slice(0, 3);
        $("sWindowsBody").innerHTML = rs
            .map((r) => `<tr><td>${r.start}–${r.end}</td>${nums(r, ["clocks", "both"])}<td>${r.kept_storms} / ${r.storms}</td><td>${vFmt(r.raw_km)}</td><td>${vFmt(r.kept_km)}</td></tr>`)
            .join("");
        textAt("sDelta", "Screened change · " + vFmt(String(+rs[2].kept_km - +rs[0].kept_km)) + " km");
        textAt("sCaution", (equal
            ? "Three equal-length windows omit 1985."
            : "The first window begins in 1985 and is five seasons shorter than the others.") +
            " Changes compare the last and first storm-weighted means. They measure agreement, not accuracy.");
        $("sDual").onclick = () => revDownload("stormledger-dual-" + field("sWindows").value, rs);
    }
    pane(p.get("year") || "");
    dual();
    $("sMode").onchange = () => pane(field("sYear").value);
    $("sWindows").onchange = dual;
    $("sLink").onclick = async () => {
        const link = location.href.split("#")[0] +
            "#sources?" +
            new URLSearchParams({
                feed,
                year: field("sYear").value,
                mode: field("sMode").value,
                windows: field("sWindows").value,
            });
        history.replaceState(null, "", link);
        try {
            await navigator.clipboard.writeText(link);
            textAt("sLink", "Link copied");
        }
        catch {
            textAt("sLink", "Copy address bar");
        }
    };
}
function reunionRoute(p) {
    const { reunion_results: results, reunion_subsets: subsets, reunion_patterns: patterns } = window.REUNION;
    const years = results.slice(0, -1);
    const stages = ["All", "1987–1998", "1999–2000", "2001–2024"];
    const choices = [...stages, ...years.map((r) => r.year)];
    const orders = ["CPW", "CWP", "PCW", "PWC", "WCP", "WPC"];
    const names = ["Position", "Pressure", "Wind"];
    const pick = (id, k, fallback) => {
        const el = $(id);
        el.value = p.get(k) || fallback;
        if (el.selectedIndex < 0)
            el.value = fallback;
        return el;
    };
    $("uYear").innerHTML = choices
        .map((k) => `<option value="${k}">${k === "All" ? "All years" : k}</option>`)
        .join("");
    $("uOrder").innerHTML =
        '<option value="mean">All six orders</option>' +
            orders.map((k) => `<option value="${k}">${k.split("").join(" → ")}</option>`).join("");
    const year = pick("uYear", "year", "All"), order = pick("uOrder", "order", "mean"), sample = pick("uSample", "sample", "screen");
    const contains = (k, y) => k === "All" || (y >= k.slice(0, 4) && y <= k.slice(-4));
    const sum = (rows, key) => rows.reduce((s, r) => s + Number(r[key]), 0);
    const pct = (v, n) => (n ? ((100 * v) / n).toFixed(1) + "%" : "—");
    const label = (k) => (k === "All" ? "1987–2024" : k);
    $("uPlot").innerHTML = years
        .map((r, i) => {
        const alt = `${r.year} · ${r.exact} original, ${r.recovered} gained, ${r.residual} different`;
        return `<button type="button" data-year="${r.year}" title="${alt}" aria-label="${alt}"><i data-css="height:${(100 * +r.recovered) / +r.shared}%"></i><i data-css="height:${(100 * +r.exact) / +r.shared}%"></i>${[0, 8, 16, 24, 31, 37].includes(i) ? "<small>" + r.year + "</small>" : ""}</button>`;
    })
        .join("");
    function draw() {
        textAt("uLink", "Copy link");
        const k = year.value, inside = (r) => contains(k, r.year), filtered = years.filter(inside);
        const v = (key) => sum(filtered, key);
        const n = v("shared"), res = v("residual");
        $("uPlot")
            .querySelectorAll("button")
            .forEach((b) => b.setAttribute("aria-pressed", String(k !== "All" && contains(k, b.dataset.year))));
        $("uFacts").innerHTML = [
            ["Original", "exact"],
            ["Gain at 0.1°", "recovered"],
            ["Residual", "residual"],
        ]
            .map(([title, key]) => `<span><strong>${fmt(v(key))}</strong>${title} · ${pct(v(key), n)}</span>`)
            .join("");
        textAt("uBounds", `${label(k)} · ${fmt(n)} shared slots. Depending on how simultaneous records are paired, ${fmt(v("lower"))} to ${fmt(v("rounded"))} slots can agree at 0.1°. The bars use the maximum with half steps rounded away from zero. Rounding ties to even gives ${fmt(v("even_grid"))}.`);
        const m = Array.from({ length: 8 }, (_, i) => sum(subsets.filter((r) => inside(r) && +r.mask === i), "upper"));
        const selected = order.value === "mean" ? orders : [order.value];
        const amounts = [0, 0, 0];
        for (const seq of selected) {
            let mask = 0;
            for (const code of seq) {
                const idx = "CPW".indexOf(code), next = mask | (1 << idx);
                amounts[idx] += m[mask] - m[next];
                mask = next;
            }
        }
        textAt("uExplain", `${fmt(res)} slots remain different after rounding. ${selected.length > 1 ? "Each field receives its average loss of matches across all six orders." : "The first field to break a match receives the loss in this order."}`);
        $("uBars").innerHTML = names
            .map((s, i) => {
            const a = amounts[i] / selected.length;
            return `<div><span>${s}</span><b>${a.toLocaleString("en-US", { maximumFractionDigits: 2 })} · ${pct(a, res)}</b></div><div class="uTrack"><i data-css="width:${res ? (100 * a) / res : 0}%"></i></div>`;
        })
            .join("");
        textAt("uCaution", res
            ? "C = coordinates, P = pressure, W = wind. Shared losses can shift with order. These shares do not identify causes."
            : "All slots can match. Percentages are undefined.");
        const screen = sample.value === "screen";
        const intervals = window.REUNION.reunion_windows.filter((r) => r.sample === sample.value);
        const span = (r) => [r.drop_min, r.drop_max].map((v) => (+v).toFixed(3).replace("-", "−")).join(" to ");
        textAt("uDrop", "Omitting one year at a time gives changes of " +
            span(intervals[0]) +
            " knots in 1987–1998 and " +
            span(intervals[2]) +
            " knots in 2001–2024. These ranges describe sensitivity to individual years.");
        textAt("uSampleText", (screen
            ? "Only complete pairs with matching pressure and position at 0.1°. "
            : "All single-record times with both winds reported. ") +
            "Each gap is a mean absolute difference in knots. Multiply the IBTrACS wind by the column factor before comparing it with the native value.");
        $("uWindows").innerHTML = [...stages.slice(1), ...(stages.slice(1).includes(k) ? [] : [k])]
            .map((t) => {
            const rs = years.filter((r) => contains(t, r.year)), get = (key) => sum(rs, key);
            const count = screen ? get("wind_same") + get("wind_lower") + get("wind_higher") : get("wind_pairs");
            const gap = (id) => get((screen ? "" : "all_") + "abs_" + id) / (10 * count);
            const x = gap("100"), y = gap("110");
            return `<tr class="${t === k ? "uHighlight" : ""}"><td>${label(t)}</td><td>${fmt(count)}</td>${[x, y, y - x].map((z) => "<td>" + (count ? z.toFixed(3).replace("-", "−") : "—") + "</td>").join("")}</tr>`;
        })
            .join("");
        textAt("uWindNote", screen
            ? `${label(k)} · The native wind is higher in ${fmt(v("wind_higher"))} pairs, identical in ${fmt(v("wind_same"))} and lower in ${fmt(v("wind_lower"))}. The 1.10× scenario brings ${fmt(v("closer_110"))} pairs closer.`
            : "This broader sample also allows differences in pressure, position or pressure availability. Gaps can include unrelated storms at a shared time.");
        textAt("uPeriod", label(k));
        const mask = patterns.filter(inside);
        const cells = Array.from({ length: 16 }, (_, i) => sum(mask.filter((r) => +r.mask === i), "slots"));
        textAt("uUnique", `${fmt(v("single_grid"))} of ${fmt(v("single"))} single-record times agree on the common grid. Requiring complete records leaves ${fmt(v("complete_grid"))} matches among ${fmt(v("single_complete"))} times. Wind alone differs at ${fmt(cells[4])} times.`);
        $("uMasks").innerHTML = cells
            .map((c, i) => `<tr><td>${[...names, "Missingness"].filter((_, j) => i & (1 << j)).join(" + ") || "No differences"}</td><td>${fmt(c)}</td><td>${pct(c, v("single"))}</td></tr>`)
            .join("");
        $("uSub").onclick = () => revDownload("stormledger-field-subsets", subsets.filter(inside));
        $("uExport").onclick = () => revDownload("stormledger-patterns", mask);
    }
    $("uPlot")
        .querySelectorAll("button")
        .forEach((b) => (b.onclick = () => {
        year.value = b.dataset.year;
        draw();
    }));
    $("uCSV").onclick = () => revDownload("stormledger-reunion", years);
    $("uStability").onclick = () => revDownload("stormledger-reunion-periods", window.REUNION.reunion_windows);
    year.onchange = sample.onchange = order.onchange = draw;
    $("uLink").onclick = async () => {
        const link = location.href.split("#")[0] +
            "#reunion?" +
            new URLSearchParams({ year: year.value, order: order.value, sample: sample.value });
        history.replaceState(null, "", link);
        try {
            await navigator.clipboard.writeText(link);
            textAt("uLink", "Link copied");
        }
        catch {
            textAt("uLink", "Copy address bar");
        }
    };
    draw();
}
const regimeLabels = {
    hko: "Hong Kong · ST / SuperT",
    cma: "China · Grades 5 and 6",
    imd: "India · ESCS",
    tokyo: "Japan · Pressure at 50 kt",
    reu: "La Réunion · Wind at CI 4",
    bom: "Australia · Method 6",
    nadi: "Fiji · Category coverage",
    atl34: "Atlantic · 34 kt radii",
    pac34: "Pacific · 34 kt radii",
    atlrmw: "Atlantic · RMW",
    pacrmw: "Pacific · RMW",
};
function regimesRoute(p) {
    const { events, regime_annual: annual, regime_radii: radii, regime_hko: hk, regime_history: historyRows, regime_windows: windows, } = window.REGIMES;
    const labels = regimeLabels;
    const date = (e) => (e.start === e.end ? String(e.start) : e.start + "–" + e.end);
    $("gList").innerHTML = events
        .map((e) => `<button data-id="${e.series}"><span>${labels[e.series]}</span><small>${date(e)}</small></button>`)
        .join("");
    $("gSeries").innerHTML = events
        .map((e) => `<option value="${e.series}">${labels[e.series]} · ${date(e)}</option>`)
        .join("");
    const pick = (id, key, fallback) => {
        const el = $(id);
        el.value = p.get(key) || fallback;
        if (el.selectedIndex < 0)
            el.value = fallback;
        return el;
    };
    const sel = pick("gSeries", "series", "atlrmw"), width = pick("gWidth", "width", sel.value.endsWith("rmw") ? "3" : "5"), weight = pick("gWeight", "weight", "storm");
    const yr = $("gYear");
    yr.innerHTML = annual
        .filter((r) => r.series === "hko")
        .map((r) => `<option>${r.year}</option>`)
        .join("");
    const fixed = (v) => v.toFixed(2).replace("-", "−");
    function draw(want) {
        const k = sel.value, e = events.find((a) => a.series === k), h = historyRows.find((a) => a.series === k), w = +width.value;
        const data = annual.filter((a) => a.series === k), rows = windows.filter((a) => a.series === k);
        const active = rows.find((a) => a.width === width.value && a.weight === weight.value);
        const storm = weight.value === "storm", unit = e.unit === "%" ? "%" : " " + e.unit, change = e.unit === "%" ? " pp" : unit;
        const value = (r) => +r.reports
            ? (unit === "%" ? 100 : 1) * (storm ? +r.sum_means / +r.storm_years : +r.total / +r.reports)
            : null;
        $("gList")
            .querySelectorAll("button")
            .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === k)));
        textAt("gBadge", e.region + " · " + e.kind + " · " + date(e));
        textAt("gTitle", e.title);
        textAt("gMeasure", e.agency + " · " + e.measure);
        const valid = data.map(value).filter((v) => v !== null);
        const low = unit === "%" ? 0 : Math.floor(Math.min(...valid)) - 1, high = unit === "%" ? 100 : Math.ceil(Math.max(...valid)) + 1;
        const show = (r) => {
            const v = value(r);
            return v === null ? "No reports" : fixed(v) + unit;
        };
        $("gChart").innerHTML =
            `<div class="gAxis"><span>${high}</span><span>${(low + high) / 2}</span><span>${low}</span></div><div class="gPlot">${data
                .map((r, i) => {
                const v = value(r), y = +r.year, cls = y >= e.start && y <= e.end ? "gEvent" : y >= e.start - w && y <= e.end + w ? "gPeriod" : "";
                const caption = r.year + " · " + show(r);
                return `<button class="${cls}" data-year="${r.year}" title="${caption}" aria-label="${caption}">${v === null ? "<em></em>" : `<i data-css="height:${(100 * (v - low)) / (high - low)}%"></i>`}${[0, 10, 20, 30, 40].includes(i) ? "<small>" + r.year + "</small>" : ""}</button>`;
            })
                .join("")}</div>`;
        function inspect(s) {
            textAt("gShare", "Copy link");
            yr.value = s;
            if (yr.selectedIndex < 0)
                yr.value = String(e.start);
            const r = data.find((a) => a.year === yr.value);
            textAt("gInspect", show(r) + " · " + fmt(+r.storm_years) + " storm-years · " + fmt(+r.reports) + " reports");
            $("gChart")
                .querySelectorAll("button")
                .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.year === yr.value)));
        }
        yr.onchange = () => inspect(yr.value);
        $("gChart")
            .querySelectorAll("button")
            .forEach((b) => (b.onclick = () => inspect(b.dataset.year)));
        inspect(want);
        textAt("gHistory", "First eligible report in this extract · " +
            h.first_report +
            ". " +
            (h.prior_positive !== ""
                ? `First positive · ${h.first_positive}. Before ${e.start}, ${fmt(+h.prior_positive)} of ${fmt(+h.prior_reports)} eligible reports meet the condition.`
                : `There are ${fmt(+h.prior_reports)} eligible reports before ${e.start}.`));
        textAt("gNote", e.caution);
        const ref = $("gRef");
        ref.href = e.url;
        ref.textContent = e.citation + " →";
        $("gCheck").hidden = !h.check_type;
        if (h.check_type) {
            const paired = h.check_type === "paired", direct = paired ? radii.filter((r) => r.series === k) : hk;
            textAt("gCheckTitle", (paired ? "HURDAT2 matched records" : "Hong Kong post-analysis files") + " · before " + e.start);
            textAt("gDetail", paired
                ? `${fmt(+h.check_n)} exact storm-code and UTC matches with winds ≥34 kt on both sides. The comparison checks whether a radius is positive, irrespective of its magnitude.`
                : `${fmt(+h.native_positive)} of ${fmt(+h.check_n)} reports in the original 1985–2008 files carry ST or SuperT. These counts include all track types and use a shorter period than the chart.`);
            const both = +h.native_positive - +h.native_only;
            $("gCross").hidden = !paired;
            if (paired) {
                $("gCrossRows").innerHTML = [
                    direct.filter((r) => +r.year < e.start),
                    direct.filter((r) => +r.year >= e.start),
                ]
                    .map((rows, i) => {
                    const sum = (col) => rows.reduce((n, r) => n + +r[col], 0);
                    const n = sum("paired"), a = sum("both") + sum("archive_only"), b = sum("both") + sum("native_only");
                    return `<tr><td>${i === 0 ? "1980–" + (e.start - 1) : e.start + "–2024"}</td><td>${fmt(n)}</td><td>${fmt(a)} · ${fixed((100 * a) / n)}%</td><td>${fmt(b)} · ${fixed((100 * b) / n)}%</td><td>${fmt(sum("archive_only"))}</td></tr>`;
                })
                    .join("");
            }
            $("gDirectChart").innerHTML = (paired
                ? [
                    [both, "Both positive"],
                    [+h.archive_only, "IBTrACS only"],
                    [+h.native_only, "HURDAT2 only"],
                    [+h.check_n - both - +h.archive_only - +h.native_only, "Neither positive"],
                ]
                : [
                    [+h.native_positive, "ST or SuperT"],
                    [+h.check_n - +h.native_positive, "Other labels"],
                ])
                .map(([n, l]) => `<div><strong>${fmt(+n)}</strong>${l}</div>`)
                .join("");
            textAt("gRead", paired
                ? "A positive radius in a merged row does not establish a reanalysis. Zeros and missing values count as nonpositive."
                : "These labels are present in the current agency publication itself. Publication history cannot be recovered from the labels alone.");
            $("gDirect").onclick = () => revDownload("stormledger-" + k + "-source-check", direct);
        }
        const range = (r) => fixed(+r.omit_min) + " to " + fixed(+r.omit_max);
        const years = (a, b) => a + "–" + b;
        const first = years(e.start - w, e.start - 1), last = years(e.end + 1, e.end + w);
        textAt("gRule", `Exclude ${date(e)}. The windows contain ${active.storms_before} and ${active.storms_after} storm-years over ${active.years_before} and ${active.years_after} observed years. A grey dash on the chart marks absent reports.`);
        const ok = active.status === "ok";
        $("gSummary").innerHTML = [
            ["before", first, unit],
            ["after", last, unit],
            ["delta", "Change", change],
        ]
            .map(([key, label, u]) => `<span><strong>${ok ? fixed(+active[key]) + u : "—"}</strong>${label}</span>`)
            .join("");
        const reason = (s) => s === "outside" ? "Window outside 1980–2024" : "Insufficient observations";
        textAt("gRange", ok
            ? "Omitting one observed year at a time gives changes from " +
                range(active) +
                change +
                ". This range measures sensitivity to individual years."
            : reason(active.status) +
                ". Each complete window needs at least three observed years and ten storm-years.");
        $("gRows").innerHTML = rows
            .map((r) => `<tr><td>${r.width}</td><td>${r.weight === "storm" ? "Storm-year" : "Report"}</td>${r.status === "ok" ? ["before", "after", "delta"].map((x) => "<td>" + fixed(+r[x]) + (x === "delta" ? change : unit) + "</td>").join("") + "<td>" + range(r) + change + "</td>" : '<td colspan="4">' + reason(r.status) + "</td>"}</tr>`)
            .join("");
        $("gAnnual").onclick = () => revDownload("stormledger-" + k + "-annual", data);
        $("gReu").hidden = k !== "reu";
    }
    sel.onchange = () => {
        width.value = sel.value.endsWith("rmw") ? "3" : "5";
        draw("");
    };
    $("gList")
        .querySelectorAll("button")
        .forEach((b) => (b.onclick = () => {
        sel.value = b.dataset.id;
        sel.dispatchEvent(new Event("change"));
    }));
    weight.onchange = width.onchange = () => draw(yr.value);
    $("gWindows").onclick = () => revDownload("stormledger-regime-windows", windows);
    $("gShare").onclick = async () => {
        const url = location.href.split("#")[0] +
            "#regimes?" +
            new URLSearchParams({ series: sel.value, width: width.value, weight: weight.value, year: yr.value });
        history.replaceState(null, "", url);
        try {
            await navigator.clipboard.writeText(url);
            textAt("gShare", "Link copied");
        }
        catch {
            textAt("gShare", "Copy address bar");
        }
    };
    draw(p.get("year") || "");
}
function breaksRoute(params) {
    const { break_summary: summary, break_tests: tests, break_profile: profiles, break_annual: annual, break_native: native, } = window.BREAKS;
    const select = (id) => $(id);
    const series = select("bSeries"), plan = select("bPlan"), year = select("bYear");
    const pick = (el, s, fallback) => {
        el.value = s;
        if (el.selectedIndex === -1)
            el.value = fallback;
    };
    series.innerHTML = summary
        .map((r) => `<option value="${r.series}">${regimeLabels[r.series]}</option>`)
        .join("");
    pick(series, params.get("series") || "reu", "reu");
    pick(plan, params.get("plan") || "0", "0");
    const two = (n) => n.toFixed(2).replace("-", "−");
    const dates = (a, b) => (a === b ? a : a + "–" + b);
    const probability = (n) => (+n).toFixed(5);
    const maxima = (k, w) => profiles.filter((r) => r.series === k && r.weight === w && +r.maximum).map((r) => r.year);
    const model = [
        ["storm", "3", "head"],
        ["storm", "1", "head"],
        ["storm", "5", "head"],
        ["storm", "3", "tail"],
        ["report", "3", "head"],
    ];
    function draw(want) {
        const k = series.value, s = summary.find((r) => r.series === k), e = window.REGIMES.events.find((r) => r.series === k);
        const [weight, block, end] = model[+plan.value];
        const options = tests.filter((r) => r.weight === weight && r.block === block && r.fixed_end === end);
        const test = options.find((r) => r.series === k);
        const a = annual.filter((r) => r.series === k && +r.included), pr = profiles.filter((r) => r.series === k && r.weight === weight);
        const best = maxima(k, weight), y0 = best[0], unit = e.unit === "%" ? "%" : " " + e.unit, delta = unit === "%" ? " pp" : unit;
        textAt("bSupportTitle", regimeLabels[k] + " · minimum storm counts");
        $("bSupport").innerHTML = window.BREAKS.break_support
            .filter((r) => r.series === k)
            .map((r) => `<tr><td>${r.minimum}</td><td>${r.eligible}</td><td>${+r.years ? dates(r.first, r.last) : "—"}</td><td>${r.years}</td><td>${r.status === "ok" ? r.split + (+r.maxima > 1 ? " (tie)" : "") : r.status === "short" ? "Fewer than 18 years" : "No maximum"}</td></tr>`)
            .join("");
        $("bSupportCSV").onclick = () => revDownload("stormledger-annual-support", window.BREAKS.break_support);
        const anchor = dates(s.anchor_start, s.anchor_end);
        textAt("bMeasure", e.measure +
            " · " +
            e.unit +
            " · " +
            dates(s.first, s.last) +
            " · " +
            (weight === "report" ? "Report weights" : "Storm weights"));
        year.innerHTML = pr.map((r) => `<option value="${r.year}">Split at ${r.year}</option>`).join("");
        $("bDates").innerHTML =
            `<div><strong>${best.join(" / ")}</strong>Peak year(s)</div><div><strong>${anchor}</strong>Documented</div>`;
        textAt("bStatus", "Holm p = " +
            probability(test.holm) +
            " · " +
            (+test.pass_05 ? "Meets" : "Does not meet") +
            " the 5% threshold");
        const outside = s.anchor_status !== "inside";
        const inWindow = best.some((t) => +t >= e.start && +t <= e.end);
        textAt("bCompare", outside
            ? `The documented date lies outside the eligible splits (${s.earliest}–${s.latest}). This test cannot assess that date.`
            : (inWindow
                ? "At least one maximum falls within the documented transition."
                : "The highest score falls outside the documented transition.") +
                " Timing alone does not show causation.");
        textAt("bStability", `Primary scan · Omitting one year at a time gives first maxima in ${dates(s.omit_first, s.omit_last)}. Removing a straight-line trend gives ${s.detrended || "no maximum"}. With four years per side, the first maximum is ${s.side4}.`);
        const check = native.filter((r) => r.series === k), agency = check.find((r) => r.source === "native"), paired = check.find((r) => r.source === "paired_archive");
        textAt("bNative", agency
            ? paired
                ? `Matched reports · First maximum in ${paired.split} for IBTrACS and ${agency.split} for HURDAT2. With four years per side the HURDAT2 maximum starts in ${agency.side4}.`
                : `The Observatory’s own files (${agency.first}–${agency.last}) give a first maximum in ${agency.split}.`
            : e.caution);
        const link = $("bSource");
        link.href = e.url;
        link.textContent = e.citation + " →";
        $("bHistory").href = "#regimes?series=" + k;
        const x = (y) => 55 + ((y - +s.first) * 615) / (a.length - 1);
        const vals = a.map((r) => +r[weight]), lo = e.unit === "%" ? 0 : Math.floor(Math.min(...vals)) - 1, hi = e.unit === "%" ? 100 : Math.ceil(Math.max(...vals)) + 1;
        const pos = (v) => 151 - (124 * (v - lo)) / (hi - lo);
        const top = Math.max(...pr.map((r) => Math.abs(+r.u)));
        function inspect(w) {
            pick(year, w, y0);
            const r = pr.find((t) => t.year === year.value), b = annual.find((t) => t.series === k && t.year === r.year);
            textAt("bShare", "Copy link");
            const g = [
                `<svg viewBox="0 0 699 293" role="img" aria-label="Annual values with candidate scores underneath, ${s.first} to ${s.last}"><g fill="var(--sub)" font-size="13">`,
            ];
            for (let i = 0; i <= 2; i++) {
                const v = lo + ((hi - lo) * i) / 2, l = pos(v);
                g.push(`<path stroke="var(--line)" d="M54 ${l}H677"/><text x="46" y="${l + 5}" text-anchor="end">${v}</text>`);
            }
            const step = x(+s.first + 1) - 55;
            g.push(`<rect fill="var(--sand)" x="${x(e.start) - step / 2}" y="18" width="${step * (1 + e.end - e.start)}" height="241"/><path fill="none" stroke="var(--accent)" stroke-width="2.4" d="M${a.map((t) => x(+t.year) + " " + pos(+t[weight])).join("L")}"/>`);
            for (const t of a) {
                const cx = x(+t.year);
                g.push(`<circle cx="${cx}" cy="${pos(+t[weight])}" r="2.6" fill="var(--accent)"><title>${t.year} · ${two(+t[weight])}${unit}</title></circle>`);
                if ((+t.year % 10 === 0 && +t.year - +s.first > 2 && +s.last - +t.year > 2) ||
                    t.year === s.first ||
                    t.year === s.last)
                    g.push(`<text x="${cx}" y="282" text-anchor="middle">${t.year}</text>`);
            }
            g.push(`<text x="4" y="185">Rank score |U|</text><path stroke="var(--line)" d="M53 259H677"/>`);
            for (const t of pr) {
                const h = (64 * Math.abs(+t.u)) / top;
                g.push(`<rect x="${x(+t.year) - step * 0.36}" width="${step * 0.72}" y="${259 - h}" height="${h}" fill="${+t.maximum ? "var(--ink)" : "var(--accent)"}" opacity="${+t.maximum ? 1 : 0.42}"/>`);
            }
            const cx = x(+r.year);
            g.push(`<path stroke="var(--ink)" stroke-dasharray="4 3" d="M${cx} 15V259"/><circle cx="${cx}" cy="${pos(+b[weight])}" r="5" stroke="var(--bg)" stroke-width="1.5" fill="var(--ink)"/>`);
            for (const t of pr)
                g.push(`<rect data-y="${t.year}" x="${x(+t.year) - step / 2}" y="15" width="${step}" height="245" fill="transparent"><title>${t.year} · score ${Math.abs(+t.u)}</title></rect>`);
            $("bGraphic").innerHTML = g.join("") + "</g></svg>";
            $("bGraphic")
                .querySelectorAll("[data-y]")
                .forEach((el) => (el.onclick = () => inspect(el.dataset.y)));
            $("bSides").innerHTML = [
                [two(+r.before) + unit, dates(s.first, String(+r.year - 1))],
                [two(+r.after) + unit, dates(r.year, s.last)],
                [two(+r.delta) + delta, "Change in mean"],
            ]
                .map(([v, t]) => `<span><strong>${v}</strong>${t}</span>`)
                .join("");
            textAt("bHover", `${r.year} begins the later period. Annual value ${two(+b[weight])}${unit} from ${b.storm_years} storms. Score ${Math.abs(+r.u)} of ${top}. Select a split on the chart or use the year menu. The p-values refer to the full scan.`);
        }
        year.onchange = () => inspect(year.value);
        $("bPeak").onclick = () => inspect(y0);
        $("bCSV").onclick = () => revDownload("stormledger-scores-" + k + "-" + weight, pr);
        inspect(want);
        textAt("bPrompt", `${options.filter((t) => +t.pass_05).length} of 11 series meet the adjusted 5% threshold. Select a series to inspect it above. When years tie, the earliest maximum is used for the comparison.`);
        $("bTable").innerHTML = summary
            .map((row) => {
            const t = options.find((v) => v.series === row.series), peaks = maxima(row.series, weight);
            return `<tr class="${t.series === k ? "bNow" : ""}"><td><button data-key="${t.series}">${regimeLabels[t.series]}</button></td><td>${peaks[0]}</td><td>${peaks.join(", ")}</td><td>${probability(t.p)}</td><td>${probability(t.holm)}</td><td>${+t.pass_05 ? "Meets" : "Does not meet"}</td></tr>`;
        })
            .join("");
        $("bTable")
            .querySelectorAll("button")
            .forEach((el) => (el.onclick = () => {
            series.value = el.dataset.key;
            draw("");
            series.focus();
            $("breaks").scrollIntoView();
        }));
        textAt("bPerm", `${regimeLabels[k]} · ${test.groups} complete blocks. ${+test.remainder ? test.remainder + " remaining years held fixed at the " + (end === "head" ? "start." : "end.") : "No remainder."} ${test.exceed} of ${fmt(+test.draws)} ${test.method === "mc" ? "random draws" : "enumerated orders"} equal or exceed the observed maximum. ${test.method === "mc" ? "One is added to both counts for the Monte Carlo p-value." : ""}`);
    }
    series.onchange = () => draw("");
    plan.onchange = () => draw("");
    $("bAll").onclick = () => revDownload("stormledger-break-summary", summary);
    $("bTests").onclick = () => revDownload("stormledger-break-tests", tests);
    $("bPub").onclick = () => revDownload("stormledger-break-native", native);
    $("bShare").onclick = async () => {
        const url = location.href.split("#")[0] +
            "#breaks?" +
            new URLSearchParams({ series: series.value, plan: plan.value, year: year.value });
        history.replaceState(null, "", url);
        try {
            await navigator.clipboard.writeText(url);
            textAt("bShare", "Link copied");
        }
        catch {
            textAt("bShare", "Copy address bar");
        }
    };
    draw(params.get("year") || "");
}
function reliabilityRoute(params) {
    const { annual, periods } = window.RELIABILITY;
    const select = (id) => $(id);
    const series = select("relSeries"), period = select("relPeriod"), year = select("relYear");
    const key = (r) => r.start + "-" + r.end;
    const options = (s, values, label, requested) => {
        s.replaceChildren(...values.map((v) => new Option(label(v), v)));
        s.value = values.includes(requested) ? requested : values[0];
    };
    options(series, Object.keys(regimeLabels), (k) => regimeLabels[k], params.get("series") || "reu");
    options(period, periods.filter((r) => r.series === "reu").map(key), (v) => v.replace("-", "–"), params.get("period") || "");
    const num = (x) => (x === "" ? "—" : fmt(+x));
    const rate = (x) => (x === "" ? "—" : (+x).toFixed(2) + "%");
    const pair = (a, b) => num(a) + " / " + num(b);
    function draw(requested) {
        const k = series.value, rows = periods.filter((r) => key(r) === period.value), r = rows.find((r) => r.series === k);
        const e = window.REGIMES.events.find((item) => item.series === k);
        const years = annual.filter((t) => t.series === k && +t.year >= +r.start && +t.year <= +r.end);
        const span = period.value.replace("-", "–"), edSpan = r.start + "–" + Math.min(+r.end, 2022);
        options(year, years.map((a) => a.year), (v) => v + " UTC", requested || String(Math.min(+r.end, Math.max(e.end, +r.start))));
        textAt("relShare", "Copy link");
        textAt("relAgency", e.agency);
        textAt("relMeasure", e.measure + " · " + e.region);
        const metric = (name, v, note) => `<div><span>${name}</span><b>${v}</b><small>${note}</small></div>`;
        $("relMetrics").innerHTML =
            metric("Years observed", pair(r.observed, r.years), r.longest_observed + " consecutive at most") +
                metric("Years with ≥5 storms", pair(r.supported, r.years), r.longest_supported + " consecutive at most") +
                metric("Publication agreement", rate(r.same_pct), +r.paired
                    ? pair(r.same, r.paired) + " pairs agree"
                    : +r.direct_window
                        ? "No eligible pairs"
                        : "No direct comparison") +
                metric("Edition changes", rate(r.changed_pct), +r.shared ? pair(r.changed, r.shared) + " shared keys changed" : "No shared keys");
        const channel = { hko: "HKO", tokyo: "JMA", reu: "Météo-France" };
        textAt("relNative", !+r.direct_window
            ? "No direct publication check covers this diagnostic in the selected period. Agreement is unknown."
            : `${channel[k] || "NHC HURDAT2"} · ${r.direct_window} years in scope. ${pair(r.paired, r.direct_reports)} eligible IBTrACS reports paired (${rate(r.paired_pct)}). ${+r.paired ? num(r.same) + " agree on this diagnostic." : "Agreement is undefined."}`);
        textAt("relCheck", !+r.direct_window
            ? "Edition overlap alone cannot establish fidelity to an agency file."
            : channel[k]
                ? `One report per source at the same UTC, then the same centre rounded to 0.1°. Without the centre check, ${pair(r.same_utc, r.unique_utc)} agree (${rate(r.utc_pct)}). Time and location cannot prove storm identity.`
                : `Same ATCF identifier and UTC. Both sources must report ≥34 kt. Positive in both as a share of positive in either is ${pair(r.both, r.positive_union)} (${rate(r.positive_pct)}). Shared absences count toward overall agreement. Radius magnitudes are outside this check.`);
        textAt("relEdit", `${edSpan} · v04r00 → v04r01. ${pair(r.shared, r.union)} eligible keys occur in both ALL files (${rate(r.overlap_pct)}). Earlier only ${num(r.old_only)}, later only ${num(r.new_only)}. ${+r.shared ? num(r.changed) + " shared diagnostic values differ." : "No shared denominator for change."}`);
        textAt("relFlags", `Before filtering for original reports, ${num(r.old_candidates)} earlier and ${num(r.new_candidates)} later candidates qualify. ${k === "nadi" ? "None in the earlier edition pass the O/V flag filter. " : ""}${+r.all_only + +r.subset_only + +r.scope_changed ? "Current ALL vs since1980 file differences: " + r.all_only + " ALL only, " + r.subset_only + " subset only, " + r.scope_changed + " changed. " : ""}${+r.end > 2022 ? "2023–24 are outside the edition comparison." : ""}`);
        textAt("relEvent", `${e.start}${e.start === e.end ? "" : "–" + e.end} · ${e.title}${+r.anchor_inside ? "" : " (outside selected years)"}. ${e.caution}`);
        textAt("relTest", `Full-series scan · Earliest maximum in ${r.full_split} (${r.full_maxima} maximum year${+r.full_maxima > 1 ? "s" : ""}). Holm-adjusted p = ${(+r.full_holm_3).toFixed(5)} for 3-year blocks and ${(+r.full_holm_5).toFixed(5)} for 5-year blocks. These exploratory dates cannot identify causes.`);
        $("relHistory").setAttribute("href", "#regimes?series=" + k);
        $("relScan").setAttribute("href", "#breaks?series=" + k);
        function inspect() {
            textAt("relShare", "Copy link");
            const a = years.find((t) => t.year === year.value);
            textAt("relDetail", `${a.year}  ·  ${num(a.storm_years)} storms, ${num(a.reports)} reports  ·  ${+a.direct_window ? (+a.paired ? pair(a.same, a.paired) + " pairs agree" : "No pairs") : "No direct check"}  ·  ${+a.edition_window ? (+a.shared ? pair(a.changed, a.shared) + " shared keys changed" : "No shared keys") + "  ·  " + a.old_only + " earlier only, " + a.new_only + " later only" : "Outside edition window"}`);
            $("relPlot")
                .querySelectorAll("button")
                .forEach((el) => el.setAttribute("aria-pressed", String(el.dataset.year === year.value)));
            const plot = $("relPlot"), selected = plot.querySelector("button[aria-pressed=true]");
            if (selected && plot.scrollWidth > plot.clientWidth) {
                plot.scrollLeft +=
                    selected.getBoundingClientRect().left - plot.getBoundingClientRect().left - plot.clientWidth * 0.62;
            }
        }
        const tile = (title, n, d) => `<i title="${title}" data-css="--rel:${d ? Math.min(100, (n * 100) / d) : 0}%" class="${!d ? "relNA" : n === 0 ? "relZero" : ""}">${!d ? "–" : ""}</i>`;
        const peak = Math.max(1, ...years.map((t) => +t.storm_years));
        $("relPlot").innerHTML =
            `<div><span>Storms · max ${peak}</span><span>Paired / reports</span><span>Shared / union</span></div>` +
                years
                    .map((t, i) => `<button type="button" aria-label="Inspect ${t.year}" data-year="${t.year}">${tile(t.year + " · " + t.storm_years + " storms", +t.storm_years, peak)}${tile(t.year + " · publication coverage", +t.paired, +t.direct_window ? +t.reports : 0)}${tile(t.year + " · edition overlap", +t.shared, +t.shared + +t.old_only + +t.new_only)}<small>${i === 0 || i === years.length - 1 || (+t.year % 5 === 0 && i < years.length - 3) ? t.year : ""}</small></button>`)
                    .join("");
        $("relPlot")
            .querySelectorAll("button")
            .forEach((el) => (el.onclick = () => {
            year.value = el.dataset.year;
            inspect();
        }));
        year.onchange = inspect;
        inspect();
        textAt("relTitle", "Compare diagnostics · " + span);
        $("relTable").innerHTML = rows
            .map((t) => `<tr class="${k === t.series ? "relActive" : ""}"><td><button data-key="${t.series}">${regimeLabels[t.series]}</button></td><td>${t.observed}</td><td>${t.supported}</td><td>${num(t.paired)}</td><td>${rate(t.same_pct)}</td><td>${num(t.shared)}</td><td>${rate(t.changed_pct)}</td><td>${num(t.old_only)}</td><td>${num(t.new_only)}</td></tr>`)
            .join("");
        $("relTable")
            .querySelectorAll("button")
            .forEach((el) => (el.onclick = () => {
            series.value = el.dataset.key;
            draw("");
            series.focus();
            $("reliability").scrollIntoView();
        }));
        $("relCSV").onclick = () => revDownload("stormledger-period-" + period.value, rows);
        $("relAnnual").onclick = () => revDownload("stormledger-" + k + "-" + period.value, years);
    }
    series.onchange = period.onchange = () => draw("");
    $("relAll").onclick = () => revDownload("stormledger-reliability", periods);
    $("relShare").onclick = async () => {
        const url = location.href.split("#")[0] +
            "#reliability?" +
            new URLSearchParams({ series: series.value, period: period.value, year: year.value });
        history.replaceState(null, "", url);
        try {
            await navigator.clipboard.writeText(url);
            textAt("relShare", "Link copied");
        }
        catch {
            textAt("relShare", "Copy address bar");
        }
    };
    draw(params.get("year") || "");
}
