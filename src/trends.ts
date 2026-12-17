interface Window {
  TRENDS: { annual: RecordRow[]; fits: RecordRow[] };
}
const trendPair = (r: RecordRow) => r.left + "~" + r.right;
const trendFmt = (v: string | number) => (v === "" ? "—" : (+v).toFixed(2).replace("-", "−"));
const trendRange = (r: RecordRow, a: string, b: string) => trendFmt(r[a]) + " to " + trendFmt(r[b]);
function trendCSV(name: string, rows: RecordRow[]) {
  download(
    "stormledger-" + name,
    [Object.keys(rows[0]).join(","), ...rows.map((r) => Object.values(r).join(","))].join("\n") + "\n",
  );
}
function trendsRoute(params: URLSearchParams) {
  let pool = window.TRENDS.fits;
  const valid = new URLSearchParams();
  const labels: RecordRow = {
    pair: "Two archives",
    triple: "Three archives",
    d100: "≥ 100 km",
    d200: "≥ 200 km",
    sea93: "1 min × 0.93",
    legacy88: "1 min × 0.88",
    native10: "Both 10 min",
  };
  function choose(
    id: string,
    key: string,
    preferred: string,
    choices: string[],
    format: (k: string) => string,
  ) {
    const sel = $(id) as HTMLSelectElement;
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
  function filter(
    id: string,
    key: string,
    preferred: string,
    format: (s: string) => string = (k) => labels[k],
    read: (r: RecordRow) => string = (r) => r[key],
  ) {
    const choice = choose(id, key, preferred, [...new Set(pool.map(read))], format);
    pool = pool.filter((r) => read(r) === choice);
  }
  filter("tBasin", "basin", "WP", (v) => names[v]);
  filter(
    "tPair",
    "pair",
    ({ WP: "jtwc_wp~TOKYO", SI: "jtwc_sh~REUNION", SP: "jtwc_sh~WELLINGTON" } as RecordRow)[
      pool[0].basin
    ],
    (v) => v.split("~").map(label).join(" / "),
    trendPair,
  );
  filter("tClock", "clock", "pair");
  filter("tSample", "sample", "d100");
  filter("tScale", "scale", "sea93");
  pool.sort((a, b) => +a.start - +b.start);
  const windows = pool.filter((w) => +w.start % 10 === 0);
  textAt(
    "tScan",
    pool.length > 3 ? "Use Seasons above to try every starting year from 1980 to 2000." : "",
  );
  filter("tStart", "start", "1980", (v) => v + "–2024");
  const r = pool[0],
    a = label(r.left),
    b = label(r.right);
  const rows = window.TRENDS.annual.filter(
    (s) =>
      ["clock", "sample", "basin", "left", "right", "scale"].every((k) => s[k] === r[k]) &&
      s.season >= r.start,
  );
  const ok = r.status === "ok";
  $("tResult").hidden = $("tDetails").hidden = !ok;
  $("tFail").hidden = ok;
  textAt(
    "tN",
    fmt(+r.storms) +
      " storms in " +
      r.seasons +
      " of " +
      (2025 - +r.start) +
      " seasons meeting the minimum · " +
      (r.clock === "triple" ? "Joint JTWC, Tokyo and HKO times" : "Shared times for this pair"),
  );
  textAt("tA", a + " · kt");
  textAt("tB", b + " · kt");
  $("tRows").innerHTML = rows
    .map(
      (s) =>
        `<tr><td>${s.season}</td><td>${s.storms}</td><td>${s.times}</td><td>${trendFmt(s.a_kt)}</td><td>${trendFmt(s.b_kt)}</td><td>${trendFmt(s.gap_kt)}</td></tr>`,
    )
    .join("");
  $("tAll").onclick = () => trendCSV("fits", window.TRENDS.fits);
  $("tCsv").onclick = () =>
    trendCSV([r.basin, r.left, r.right, r.clock, r.sample, r.scale, r.start].join("-"), rows);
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
    } catch {
      textAt("tCopy", "Copy address bar");
    }
  };
  if (!ok) {
    textAt(
      "tReason",
      (r.status === "edge"
        ? "One end of the series has no usable season within three years."
        : "Fewer than 80% of seasons have three or more storms.") +
        " Omitted seasons include all years with fewer than three matched storms. See the counts below or change the reporting pair or window.",
    );
    return;
  }
  const series = [
    ["a", a],
    ["b", b],
    ["gap", "Paired gap"],
  ];
  $("tCards").innerHTML = series
    .map(
      ([k, name]) =>
        `<div><span>${name}</span><b>${trendFmt(r[k + "_slope"])}</b><small>${trendRange(r, k + "_lo", k + "_hi")}</small></div>`,
    )
    .join("");
  textAt(
    "tSummary",
    `Slopes in kt per decade with approximate 95% intervals. The interval for ${a} minus ${b} ${+r.gap_lo <= 0 && +r.gap_hi >= 0 ? "includes zero" : "lies " + (+r.gap_lo > 0 ? "above" : "below") + " zero"}.`,
  );
  $("tWindows").innerHTML = windows
    .map(
      (w) =>
        `<button data-start="${w.start}" aria-pressed="${r === w}">${w.start}–2024 <b>${trendFmt(w.gap_slope)}</b>${w.status === "ok" ? "gap" : "omitted"}</button>`,
    )
    .join("");
  $("tWindows")
    .querySelectorAll("button")
    .forEach(
      (el) =>
        (el.onclick = () => {
          field("tStart").value = el.dataset.start!;
          $("tStart").dispatchEvent(new Event("change"));
        }),
    );
  $("tStats").innerHTML = series
    .map(
      ([k, name]) =>
        `<tr><td>${name}</td><td>${trendFmt(r[k + "_slope"])}</td><td>${trendRange(r, k + "_lo", k + "_hi")}</td><td>${trendFmt(r[k + "_sen"])}</td><td>${trendRange(r, k + "_omit_min", k + "_omit_max")}</td></tr>`,
    )
    .join("");
  textAt(
    "tLag",
    `Gap intervals in kt per decade range from ${trendRange(r, "lag0_lo", "lag0_hi")} at lag 0 and ${trendRange(r, "lag4_lo", "lag4_hi")} at lag 4. Omitting each season in turn measures leverage.`,
  );
  textAt(
    "tKnot",
    r.knot
      ? `The closest two-segment fit to the gap bends in ${r.knot}. Its slopes are ${trendFmt(r.before)} and ${trendFmt(r.after)} kt per decade. Searching across years reduces in-sample squared error by ${(100 * +r.gain).toFixed(1)}%. The selected date is exploratory and cannot identify a cause.`
      : "No bend was estimated.",
  );
  textAt(
    "tHistory",
    r.basin === "WP"
      ? "Routine aircraft reconnaissance ended in 1987 in this basin. Satellite techniques evolved over subsequent years. Compare the 1980, 1990 and 2000 starts to assess sensitivity to the period covered."
      : "Monitoring practices and reporting coverage can change through time. Compare the seasonal counts before interpreting shifts.",
  );
  const year = field("tYear");
  year.min = r.start;
  year.value = r.end;
  const gap = view.value === "gap";
  $("tLegend").innerHTML =
    (gap ? `<b>● &nbsp;${a} − ${b}</b>` : `<b>● &nbsp;${a}</b><strong>■ &nbsp;${b}</strong>`) +
    "<span>knots</span>";
  function render() {
    if ($("trends").hidden || !ok) return;
    const pick = +year.value;
    const v = rows[pick - +r.start];
    textAt(
      "tRead",
      v.season +
        " · " +
        v.storms +
        " storms · " +
        (v.a_kt
          ? `${a} ${trendFmt(v.a_kt)} · ${b} ${trendFmt(v.b_kt)} · Gap ${trendFmt(v.gap_kt)} kt`
          : "Below coverage floor"),
    );
    drawTrend(rows, r, gap, pick);
  }
  year.oninput = render;
  $("tChart").onpointerdown = (e) => {
    const box = $("tChart").getBoundingClientRect();
    year.value = String(
      Math.round(+r.start + ((+r.end - +r.start) * (e.clientX - box.left - 36)) / (box.width - 58)),
    );
    render();
  };
  window.onresize = render;
  render();
}

function drawTrend(rows: RecordRow[], r: RecordRow, gap: boolean, year: number) {
  const width = Math.max(210, $("tChart").clientWidth);
  const h = 244;
  const keys = gap ? ["gap"] : ["a", "b"];
  const used = rows.filter((s) => s.a_kt);
  const avg = (k: string) => used.reduce((sum, s) => sum + +s[k], 0) / used.length;
  const prediction = (k: string, t: number) =>
    avg(k + "_kt") + ((t - avg("season")) * +r[k + "_slope"]) / 10;
  const vals = keys.flatMap((k) => [
    prediction(k, +r.start),
    prediction(k, +r.end),
    ...used.map((s) => +s[k + "_kt"]),
  ]);
  if (gap) vals.push(0);
  const step = Math.max(2, Math.ceil((Math.max(...vals) - Math.min(...vals)) / 20) * 5);
  const lo = step * Math.floor(Math.min(...vals) / step),
    hi = step * Math.ceil(Math.max(...vals) / step);
  const x = (t: number) => 36 + ((width - 58) * (t - +r.start)) / (+r.end - +r.start),
    y = (v: number) => 12 + ((h - 48) * (hi - v)) / (hi - lo || 1);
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
    let path = "",
      pts = "";
    for (const s of used) {
      const i = +s.season,
        u = x(i),
        v = y(+s[k + "_kt"]),
        size = i === year ? 4.3 : 2.4;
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
