// A Content-Security-Policy that forbids inline style attributes protects the hosted copy.
// Views write computed sizes and colours to data-css ("width:40%;background:var(--blue)");
// this applies them through the CSSOM, which such a policy allows.
function applyCss(el: Element): void {
  const css = el.getAttribute("data-css");
  if (css === null || !(el instanceof HTMLElement || el instanceof SVGElement)) return;
  for (const rule of css.split(";")) {
    const i = rule.indexOf(":");
    if (i > 0) el.style.setProperty(rule.slice(0, i).trim(), rule.slice(i + 1).trim());
  }
  el.removeAttribute("data-css");
}
function scanCss(root: Node): void {
  if (!(root instanceof Element)) return;
  applyCss(root);
  root.querySelectorAll("[data-css]").forEach(applyCss);
}
new MutationObserver((records) => {
  for (const r of records) {
    if (r.type === "attributes") scanCss(r.target);
    else r.addedNodes.forEach(scanCss);
  }
}).observe(document.documentElement, {
  subtree: true,
  childList: true,
  attributes: true,
  attributeFilter: ["data-css"],
});

type RecordRow = Record<string, string>;
interface Window {
  STORM: { coverage: RecordRow[]; estimates: RecordRow[]; csv: string };
}
interface Obs {
  utc: string;
  basin: string;
  a: string;
  b: string;
  v: number;
  km: number;
  split: boolean;
  flags: string;
  line: string;
  ms: number;
}
interface Storm {
  sid: string;
  name: string;
  season: string;
  basins: Set<string>;
  rows: Obs[];
  peak: number;
}
const $ = (key: string) => document.getElementById(key)!;
const field = (key: string) => $(key) as HTMLInputElement;
const btn = (key: string) => $(key) as HTMLButtonElement;
const textAt = (k: string, v: string) => ($(k).textContent = v);
const fmt = (x: number) => x.toLocaleString("en-US");
const plus = (v: number) => (v > 0 ? "+" + v : String(v));
const html = (v: string) =>
  v.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const names: Record<string, string> = {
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
const label = (s: string) =>
  (
    ({
      TOKYO: "Tokyo",
      REUNION: "La Réunion",
      WELLINGTON: "Wellington",
      NEWDELHI: "New Delhi",
      NADI: "Nadi",
      BOM: "BoM",
    }) as Record<string, string>
  )[s] || s.toUpperCase().replaceAll("_", " ");
const cases = [
  "2013306N07162",
  "2023036S12117",
  "2020136N10088",
  "2016041S14170",
  "1992318N06182",
  "1983334N09142",
];
const storms = new Map<string, Storm>();
let all: Storm[] = [],
  shown: Storm[] = [],
  current: Storm,
  series: Obs[] = [],
  page = 0,
  point = 0,
  kmMode = false,
  rawCSV = "",
  headerLine = "";
const pageSize = 8;
function ingest(csv: string) {
  const lines = csv.trimEnd().split("\n");
  headerLine = lines.shift()!;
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
    const s = storms.get(sid)!;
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
    if (s === current) el.setAttribute("aria-current", "true");
    el.innerHTML = `<span><b>${html(s.name === "Unnamed" ? s.sid : s.name)}</b><small>${s.season} · ${[...s.basins].join(" / ")}</small></span><em>${s.peak} hPa</em>`;
    el.onclick = () => {
      choose(s);
      if (innerWidth <= 800) $("card").scrollIntoView({ block: "start" });
    };
    box.append(el);
  }
}
function filter(prefer?: Storm, requested = "", when = "") {
  const q = field("find").value.trim().toLowerCase().split(/\s+/),
    b = field("basin").value;
  const rank = (s: Storm) => (cases.includes(s.sid) ? cases.indexOf(s.sid) : 100);
  shown = all.filter(
    (s) =>
      (!b || s.basins.has(b)) &&
      q.every((w) => (s.name + " " + s.season + " " + s.sid).toLowerCase().includes(w)),
  );
  shown.sort((a, b) => {
    const order = field("order").value;
    return (
      (order === "cases"
        ? rank(a) - rank(b)
        : order === "big"
          ? b.peak - a.peak
          : order === "most"
            ? b.rows.length - a.rows.length
            : 0) || b.sid.localeCompare(a.sid)
    );
  });
  const next = prefer && shown.includes(prefer) ? prefer : shown[0];
  page = next ? Math.floor(shown.indexOf(next) / pageSize) : 0;
  $("card").hidden = !next;
  $("empty").hidden = !!next;
  if (next) choose(next, requested, when);
  else list();
}
function choose(storm: Storm, requested = "", when = "") {
  $("notice").hidden = true;
  current = storm;
  list();
  textAt("name", storm.name + " · " + storm.season);
  textAt("info", [...storm.basins].map((b) => names[b]).join(" / ") + "  ·  " + storm.sid);
  const pairKeys = Array.from(new Set(storm.rows.map((r) => r.a + "~" + r.b)));
  const select = $("pair") as HTMLSelectElement;
  select.replaceChildren(...pairKeys.map((k) => new Option(k.split("~").map(label).join(" − "), k)));
  if (pairKeys.includes(requested)) select.value = requested;
  else if (pairKeys.includes("TOKYO~HKO")) select.value = "TOKYO~HKO";
  if (!when && storm.sid === cases[0] && select.value === "TOKYO~HKO") when = "2013-11-07 18:00:00";
  render(when);
}
function render(when = "") {
  series = current.rows
    .filter((r) => r.a + "~" + r.b === field("pair").value)
    .sort((x, y) => x.ms - y.ms);
  const n = series.length,
    distances = series.map((r) => r.km).sort((x, y) => x - y);
  const max = Math.max(...series.map((r) => Math.abs(r.v)));
  const metric = (key: string, value: string, unit: string) =>
    ($(key).innerHTML = value + " <small>" + unit + "</small>");
  metric("avg", (series.reduce((sum, r) => sum + Math.abs(r.v), 0) / n).toFixed(1), "hPa");
  metric("peak", String(max), "hPa");
  metric(
    "median",
    ((distances[Math.floor(n / 2)] + distances[Math.floor((n - 1) / 2)]) / 2).toFixed(1),
    "km",
  );
  metric("splits", String(series.filter((r) => r.split).length), "of " + n);
  textAt("matches", n + " matched " + (n === 1 ? "time" : "times") + " · UTC");
  field("time").max = String(n - 1);
  field("time").disabled = n === 1;
  $("obs").innerHTML = series
    .map(
      (r, i) =>
        `<tr><td><button data-i="${i}">${r.utc.slice(0, 16)}</button></td><td>${r.basin}</td><td>${plus(r.v)}</td><td>${r.km.toFixed(3)}</td><td>${r.flags}</td><td>${r.split ? "Yes" : "No"}</td></tr>`,
    )
    .join("");
  const j = series.findIndex((r) => r.utc === when);
  selectPoint(j >= 0 ? j : series.findIndex((r) => Math.abs(r.v) === max));
}
function selectPoint(i: number) {
  point = i;
  field("time").value = String(i);
  btn("earlier").disabled = i === 0;
  btn("later").disabled = i + 1 === series.length;
  const r = series[i];
  field("time").setAttribute("aria-valuetext", r.utc + " UTC");
  $("point").innerHTML =
    `<b>${r.utc.slice(0, 16)} UTC</b><span>Δp ${plus(r.v)} hPa</span><span>${r.km.toFixed(3)} km</span><span>${r.split ? "950 hPa split" : "Same side of 950"}</span>`;
  const a = label(r.a),
    b = label(r.b);
  const words =
    r.v === 0
      ? a + " and " + b + " report equal central pressures."
      : a +
        " reports a central pressure " +
        Math.abs(r.v) +
        " hPa " +
        (r.v > 0 ? "higher" : "lower") +
        " than " +
        b +
        ".";
  textAt(
    "explain",
    words +
      (r.km > 100
        ? " The reported centres are more than 100 km apart. Review the match before interpreting this difference."
        : r.km === 0
          ? " The two reported positions coincide at archive precision."
          : ""),
  );
  textAt("stamp", r.basin + " · " + r.flags + " · " + (i + 1) + " of " + series.length);
  draw();
}
function draw() {
  if (!series.length || $("explore").hidden || $("card").hidden) return;
  const W = Math.max(240, $("plot").clientWidth),
    H = W < 460 ? 178 : 208,
    L = 40,
    R = W - 23,
    top = 15,
    bot = H - 28;
  const fieldVal = (r: Obs) => (kmMode ? r.km : r.v);
  const first = series[0].ms,
    last = series.at(-1)!.ms;
  const x = (r: Obs) => (first === last ? (L + R) / 2 : L + ((R - L) * (r.ms - first)) / (last - first));
  const lim = Math.max(2, Math.ceil(Math.max(...series.map((r) => Math.abs(fieldVal(r)))) / 2) * 2);
  const y = (v: number) => bot - (kmMode ? v / lim : (v + lim) / (2 * lim)) * (bot - top);
  const fmtDate = (r: Obs) =>
    new Date(r.ms).toLocaleDateString("en-GB", { timeZone: "UTC", month: "short", day: "numeric" });
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${kmMode ? "Separation in kilometres" : "Signed pressure difference in hectopascals"} over time. Values in the table below.">`;
  for (const v of kmMode ? [0, lim / 2, lim] : [-lim, -lim / 2, 0, lim / 2, lim]) {
    svg += `<path d="M${L} ${y(v)} H${R}" stroke="var(--${v ? "line" : "sub"})" stroke-dasharray="${v ? "3 4" : "none"}"/><text x="${L - 9}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  }
  let cursor = -100,
    day = "";
  for (const r of series) {
    const d = fmtDate(r);
    if (d !== day && x(r) - cursor > 58) {
      svg += `<text text-anchor="middle" x="${x(r)}" y="${H - 6}">${d}</text>`;
      cursor = x(r);
      day = d;
    }
  }
  const sy = (r: Obs) => y(fieldVal(r));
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
    selectPoint(
      series.reduce(
        (best, r, i) => (Math.abs(x(r) - px) < Math.abs(x(series[best]) - px) ? i : best),
        0,
      ),
    );
  };
}
function mode(km: boolean) {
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
      const total = rows.reduce((s, r) => s + Number(r.times), 0),
        n = rows.reduce((s, r) => s + Number(r.paired_times), 0),
        p = total ? (n * 100) / total : 0;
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
      .map(
        (r) =>
          `<tr><td>${label(r.left_source)} − ${label(r.right)}</td><td>${fmt(+r.n_storms)}</td><td>${fmt(+r.n_pairs)}</td><td>${(+r.mae_hpa).toFixed(2)}</td><td>${(+r.storm_mae_hpa).toFixed(2)}</td><td>${r.boot_low ? (+r.boot_low).toFixed(2) + " – " + (+r.boot_high).toFixed(2) : "—"}</td><td>${(+r.median_km).toFixed(2)}</td><td>${fmt(+r.n_split_950)}</td></tr>`,
      )
      .join("") || '<tr><td colspan="8">No eligible comparisons in this basin.</td></tr>';
}
function download(name: string, content: string) {
  const a = document.createElement("a");
  a.download = name + ".csv";
  a.href = URL.createObjectURL(new Blob([content], { type: "text/csv" }));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function reset(s?: Storm, pair = "", t = "") {
  field("find").value = field("basin").value = "";
  field("order").value = "cases";
  filter(s, pair, t);
}
function route() {
  $("notice").hidden = true;
  const [path, q] = location.hash.substring(1).split("?");
  const tab = ["coverage", "wind", "trends", "revisions", "identity", "atlas", "validation", "sources", "reunion", "regimes", "breaks", "reliability", "methods"].includes(path) ? path : "explore";
  for (const k of ["explore", "wind", "trends", "revisions", "identity", "atlas", "validation", "sources", "reunion", "regimes", "breaks", "reliability", "methods", "coverage"]) $(k).hidden = tab !== k;
  document.querySelectorAll("nav a").forEach((el) => {
    if (el.getAttribute("href") === "#" + (tab === "sources" || tab === "reunion" ? "validation" : tab === "regimes" || tab === "breaks" || tab === "reliability" ? "atlas" : tab)) el.setAttribute("aria-current", "page");
    else el.removeAttribute("aria-current");
  });
  if (tab === "wind") windRoute(new URLSearchParams(q));
  if (tab === "identity") identityRoute(new URLSearchParams(q));
  if (tab === "atlas") atlasRoute(new URLSearchParams(q));
  if (tab === "validation") validationRoute(new URLSearchParams(q));
  if (tab === "sources") sourcesRoute(new URLSearchParams(q));
  if (tab === "reunion") reunionRoute(new URLSearchParams(q));
  if (tab === "regimes") regimesRoute(new URLSearchParams(q));
  if (tab === "breaks") breaksRoute(new URLSearchParams(q));
  if (tab === "reliability") reliabilityRoute(new URLSearchParams(q));
  if (tab === "revisions") revisionRoute(new URLSearchParams(q));
  if (tab === "trends") trendsRoute(new URLSearchParams(q));
  if (tab === "explore") {
    if (q) {
      const p = new URLSearchParams(q),
        s = storms.get(p.get("sid") || "");
      const pair = p.get("pair") || "",
        t = p.get("utc") || "";
      if (!s || !s.rows.some((r) => r.a + "~" + r.b === pair && r.utc === t)) {
        reset();
        $("notice").hidden = false;
        textAt("notice", "Unknown record. Showing the opening example.");
      } else {
        reset(s, pair, t);
        mode(p.get("view") === "km");
      }
    } else if (!current) reset();
    else draw();
  }
  window.scrollTo(0, 0);
}
async function main() {
  // Follow the system theme until the reader picks one with the switch.
  const stored = (): string => {
    try {
      return localStorage.getItem("sl-theme") || "";
    } catch {
      return "";
    }
  };
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  document.documentElement.classList.toggle("dark", stored() ? stored() === "dark" : system.matches);
  system.addEventListener("change", (e) => {
    if (!stored()) document.documentElement.classList.toggle("dark", e.matches);
  });
  $("theme").onclick = () => {
    const dark = document.documentElement.classList.toggle("dark");
    try {
      localStorage.setItem("sl-theme", dark ? "dark" : "light");
    } catch {}
  };
  const encoded = atob(window.STORM.csv);
  const bytes = Uint8Array.from(encoded, (c) => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  rawCSV = await new Response(stream).text();
  ingest(rawCSV);
  if (all.length !== 2041) throw Error("Unexpected edition");
  $("notice").hidden = true;
  $("basin").insertAdjacentHTML("beforeend", options);
  $("region").innerHTML = options;
  for (let n = 2024; n >= 1980; n--)
    ($("year") as HTMLSelectElement).add(new Option(String(n), String(n)));
  $("find").oninput = () => filter();
  for (const id of ["basin", "order"]) $(id).onchange = () => filter();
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
    const n = (e.target as HTMLElement).dataset.i;
    if (n != null) selectPoint(+n);
  };
  $("year").onchange = bars;
  $("region").onchange = $("sample").onchange = estimates;
  $("export").onclick = () =>
    download(current.sid, [headerLine, ...current.rows.map((r) => r.line)].join("\n") + "\n");
  $("full").onclick = () => download("stormledger-0.12.0", rawCSV);
  $("est").onclick = () => {
    const r = window.STORM.estimates;
    download(
      "stormledger-estimates",
      [Object.keys(r[0]).join(","), ...r.map((x) => Object.values(x).join(","))].join("\n") + "\n",
    );
  };
  $("share").onclick = async () => {
    const link =
      location.href.split("#")[0] +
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
    } catch {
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
  textAt(
    "notice",
    "Could not open the snapshot. Use a current browser with gzip stream support and keep the assets folder beside index.html.",
  );
  console.error(e);
});
