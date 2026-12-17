const regimeLabels: Record<string, string> = {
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
interface RegimeEvent {
  series: string;
  agency: string;
  region: string;
  kind: string;
  start: number;
  end: number;
  title: string;
  measure: string;
  unit: string;
  caution: string;
  citation: string;
  url: string;
}
interface Window {
  REGIMES: {
    events: RegimeEvent[];
    regime_annual: RecordRow[];
    regime_radii: RecordRow[];
    regime_hko: RecordRow[];
    regime_history: RecordRow[];
    regime_windows: RecordRow[];
  };
}
function regimesRoute(p: URLSearchParams) {
  const {
    events,
    regime_annual: annual,
    regime_radii: radii,
    regime_hko: hk,
    regime_history: historyRows,
    regime_windows: windows,
  } = window.REGIMES;
  const labels = regimeLabels;
  const date = (e: RegimeEvent) => (e.start === e.end ? String(e.start) : e.start + "–" + e.end);
  $("gList").innerHTML = events
    .map(
      (e) =>
        `<button data-id="${e.series}"><span>${labels[e.series]}</span><small>${date(e)}</small></button>`,
    )
    .join("");
  $("gSeries").innerHTML = events
    .map((e) => `<option value="${e.series}">${labels[e.series]} · ${date(e)}</option>`)
    .join("");
  const pick = (id: string, key: string, fallback: string) => {
    const el = $(id) as HTMLSelectElement;
    el.value = p.get(key) || fallback;
    if (el.selectedIndex < 0) el.value = fallback;
    return el;
  };
  const sel = pick("gSeries", "series", "atlrmw"),
    width = pick("gWidth", "width", sel.value.endsWith("rmw") ? "3" : "5"),
    weight = pick("gWeight", "weight", "storm");
  const yr = $("gYear") as HTMLSelectElement;
  yr.innerHTML = annual
    .filter((r) => r.series === "hko")
    .map((r) => `<option>${r.year}</option>`)
    .join("");
  const fixed = (v: number) => v.toFixed(2).replace("-", "−");
  function draw(want: string) {
    const k = sel.value,
      e = events.find((a) => a.series === k)!,
      h = historyRows.find((a) => a.series === k)!,
      w = +width.value;
    const data = annual.filter((a) => a.series === k),
      rows = windows.filter((a) => a.series === k);
    const active = rows.find((a) => a.width === width.value && a.weight === weight.value)!;
    const storm = weight.value === "storm",
      unit = e.unit === "%" ? "%" : " " + e.unit,
      change = e.unit === "%" ? " pp" : unit;
    const value = (r: RecordRow) =>
      +r.reports
        ? (unit === "%" ? 100 : 1) * (storm ? +r.sum_means / +r.storm_years : +r.total / +r.reports)
        : null;
    $("gList")
      .querySelectorAll("button")
      .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === k)));
    textAt("gBadge", e.region + " · " + e.kind + " · " + date(e));
    textAt("gTitle", e.title);
    textAt("gMeasure", e.agency + " · " + e.measure);
    const valid = data.map(value).filter((v): v is number => v !== null);
    const low = unit === "%" ? 0 : Math.floor(Math.min(...valid)) - 1,
      high = unit === "%" ? 100 : Math.ceil(Math.max(...valid)) + 1;
    const show = (r: RecordRow) => {
      const v = value(r);
      return v === null ? "No reports" : fixed(v) + unit;
    };
    $("gChart").innerHTML =
      `<div class="gAxis"><span>${high}</span><span>${(low + high) / 2}</span><span>${low}</span></div><div class="gPlot">${data
        .map((r, i) => {
          const v = value(r),
            y = +r.year,
            cls = y >= e.start && y <= e.end ? "gEvent" : y >= e.start - w && y <= e.end + w ? "gPeriod" : "";
          const caption = r.year + " · " + show(r);
          return `<button class="${cls}" data-year="${r.year}" title="${caption}" aria-label="${caption}">${v === null ? "<em></em>" : `<i data-css="height:${(100 * (v - low)) / (high - low)}%"></i>`}${[0, 10, 20, 30, 40].includes(i) ? "<small>" + r.year + "</small>" : ""}</button>`;
        })
        .join("")}</div>`;
    function inspect(s: string) {
      textAt("gShare", "Copy link");
      yr.value = s;
      if (yr.selectedIndex < 0) yr.value = String(e.start);
      const r = data.find((a) => a.year === yr.value)!;
      textAt(
        "gInspect",
        show(r) + " · " + fmt(+r.storm_years) + " storm-years · " + fmt(+r.reports) + " reports",
      );
      $("gChart")
        .querySelectorAll("button")
        .forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.year === yr.value)));
    }
    yr.onchange = () => inspect(yr.value);
    $("gChart")
      .querySelectorAll("button")
      .forEach((b) => (b.onclick = () => inspect(b.dataset.year!)));
    inspect(want);
    textAt(
      "gHistory",
      "First eligible report in this extract · " +
        h.first_report +
        ". " +
        (h.prior_positive !== ""
          ? `First positive · ${h.first_positive}. Before ${e.start}, ${fmt(+h.prior_positive)} of ${fmt(+h.prior_reports)} eligible reports meet the condition.`
          : `There are ${fmt(+h.prior_reports)} eligible reports before ${e.start}.`),
    );
    textAt("gNote", e.caution);
    const ref = $("gRef") as HTMLAnchorElement;
    ref.href = e.url;
    ref.textContent = e.citation + " →";
    $("gCheck").hidden = !h.check_type;
    if (h.check_type) {
      const paired = h.check_type === "paired",
        direct = paired ? radii.filter((r) => r.series === k) : hk;
      textAt(
        "gCheckTitle",
        (paired ? "HURDAT2 matched records" : "Hong Kong post-analysis files") + " · before " + e.start,
      );
      textAt(
        "gDetail",
        paired
          ? `${fmt(+h.check_n)} exact storm-code and UTC matches with winds ≥34 kt on both sides. The comparison checks whether a radius is positive, irrespective of its magnitude.`
          : `${fmt(+h.native_positive)} of ${fmt(+h.check_n)} reports in the original 1985–2008 files carry ST or SuperT. These counts include all track types and use a shorter period than the chart.`,
      );
      const both = +h.native_positive - +h.native_only;
      $("gCross").hidden = !paired;
      if (paired) {
        $("gCrossRows").innerHTML = [
          direct.filter((r) => +r.year < e.start),
          direct.filter((r) => +r.year >= e.start),
        ]
          .map((rows, i) => {
            const sum = (col: string) => rows.reduce((n, r) => n + +r[col], 0);
            const n = sum("paired"),
              a = sum("both") + sum("archive_only"),
              b = sum("both") + sum("native_only");
            return `<tr><td>${i === 0 ? "1980–" + (e.start - 1) : e.start + "–2024"}</td><td>${fmt(n)}</td><td>${fmt(a)} · ${fixed((100 * a) / n)}%</td><td>${fmt(b)} · ${fixed((100 * b) / n)}%</td><td>${fmt(sum("archive_only"))}</td></tr>`;
          })
          .join("");
      }
      $("gDirectChart").innerHTML = (
        paired
          ? [
              [both, "Both positive"],
              [+h.archive_only, "IBTrACS only"],
              [+h.native_only, "HURDAT2 only"],
              [+h.check_n - both - +h.archive_only - +h.native_only, "Neither positive"],
            ]
          : [
              [+h.native_positive, "ST or SuperT"],
              [+h.check_n - +h.native_positive, "Other labels"],
            ]
      )
        .map(([n, l]) => `<div><strong>${fmt(+n)}</strong>${l}</div>`)
        .join("");
      textAt(
        "gRead",
        paired
          ? "A positive radius in a merged row does not establish a reanalysis. Zeros and missing values count as nonpositive."
          : "These labels are present in the current agency publication itself. Publication history cannot be recovered from the labels alone.",
      );
      $("gDirect").onclick = () => revDownload("stormledger-" + k + "-source-check", direct);
    }
    const range = (r: RecordRow) => fixed(+r.omit_min) + " to " + fixed(+r.omit_max);
    const years = (a: number, b: number) => a + "–" + b;
    const first = years(e.start - w, e.start - 1),
      last = years(e.end + 1, e.end + w);
    textAt(
      "gRule",
      `Exclude ${date(e)}. The windows contain ${active.storms_before} and ${active.storms_after} storm-years over ${active.years_before} and ${active.years_after} observed years. A grey dash on the chart marks absent reports.`,
    );
    const ok = active.status === "ok";
    $("gSummary").innerHTML = [
      ["before", first, unit],
      ["after", last, unit],
      ["delta", "Change", change],
    ]
      .map(([key, label, u]) => `<span><strong>${ok ? fixed(+active[key]) + u : "—"}</strong>${label}</span>`)
      .join("");
    const reason = (s: string) =>
      s === "outside" ? "Window outside 1980–2024" : "Insufficient observations";
    textAt(
      "gRange",
      ok
        ? "Omitting one observed year at a time gives changes from " +
            range(active) +
            change +
            ". This range measures sensitivity to individual years."
        : reason(active.status) +
            ". Each complete window needs at least three observed years and ten storm-years.",
    );
    $("gRows").innerHTML = rows
      .map(
        (r) =>
          `<tr><td>${r.width}</td><td>${r.weight === "storm" ? "Storm-year" : "Report"}</td>${r.status === "ok" ? ["before", "after", "delta"].map((x) => "<td>" + fixed(+r[x]) + (x === "delta" ? change : unit) + "</td>").join("") + "<td>" + range(r) + change + "</td>" : '<td colspan="4">' + reason(r.status) + "</td>"}</tr>`,
      )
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
    .forEach(
      (b) =>
        (b.onclick = () => {
          sel.value = b.dataset.id!;
          sel.dispatchEvent(new Event("change"));
        }),
    );
  weight.onchange = width.onchange = () => draw(yr.value);
  $("gWindows").onclick = () => revDownload("stormledger-regime-windows", windows);
  $("gShare").onclick = async () => {
    const url =
      location.href.split("#")[0] +
      "#regimes?" +
      new URLSearchParams({ series: sel.value, width: width.value, weight: weight.value, year: yr.value });
    history.replaceState(null, "", url);
    try {
      await navigator.clipboard.writeText(url);
      textAt("gShare", "Link copied");
    } catch {
      textAt("gShare", "Copy address bar");
    }
  };
  draw(p.get("year") || "");
}
