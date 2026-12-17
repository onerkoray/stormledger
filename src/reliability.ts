interface Window {
  RELIABILITY: { annual: RecordRow[]; periods: RecordRow[] };
}
function reliabilityRoute(params: URLSearchParams) {
  const { annual, periods } = window.RELIABILITY;
  const select = (id: string) => $(id) as HTMLSelectElement;
  const series = select("relSeries"),
    period = select("relPeriod"),
    year = select("relYear");
  const key = (r: RecordRow) => r.start + "-" + r.end;
  const options = (
    s: HTMLSelectElement,
    values: string[],
    label: (v: string) => string,
    requested: string,
  ) => {
    s.replaceChildren(...values.map((v) => new Option(label(v), v)));
    s.value = values.includes(requested) ? requested : values[0];
  };
  options(series, Object.keys(regimeLabels), (k) => regimeLabels[k], params.get("series") || "reu");
  options(
    period,
    periods.filter((r) => r.series === "reu").map(key),
    (v) => v.replace("-", "–"),
    params.get("period") || "",
  );
  const num = (x: string) => (x === "" ? "—" : fmt(+x));
  const rate = (x: string) => (x === "" ? "—" : (+x).toFixed(2) + "%");
  const pair = (a: string, b: string) => num(a) + " / " + num(b);
  function draw(requested: string) {
    const k = series.value,
      rows = periods.filter((r) => key(r) === period.value),
      r = rows.find((r) => r.series === k)!;
    const e = window.REGIMES.events.find((item) => item.series === k)!;
    const years = annual.filter((t) => t.series === k && +t.year >= +r.start && +t.year <= +r.end);
    const span = period.value.replace("-", "–"),
      edSpan = r.start + "–" + Math.min(+r.end, 2022);
    options(
      year,
      years.map((a) => a.year),
      (v) => v + " UTC",
      requested || String(Math.min(+r.end, Math.max(e.end, +r.start))),
    );
    textAt("relShare", "Copy link");
    textAt("relAgency", e.agency);
    textAt("relMeasure", e.measure + " · " + e.region);
    const metric = (name: string, v: string, note: string) =>
      `<div><span>${name}</span><b>${v}</b><small>${note}</small></div>`;
    $("relMetrics").innerHTML =
      metric("Years observed", pair(r.observed, r.years), r.longest_observed + " consecutive at most") +
      metric(
        "Years with ≥5 storms",
        pair(r.supported, r.years),
        r.longest_supported + " consecutive at most",
      ) +
      metric(
        "Publication agreement",
        rate(r.same_pct),
        +r.paired
          ? pair(r.same, r.paired) + " pairs agree"
          : +r.direct_window
            ? "No eligible pairs"
            : "No direct comparison",
      ) +
      metric(
        "Edition changes",
        rate(r.changed_pct),
        +r.shared ? pair(r.changed, r.shared) + " shared keys changed" : "No shared keys",
      );
    const channel: Record<string, string> = { hko: "HKO", tokyo: "JMA", reu: "Météo-France" };
    textAt(
      "relNative",
      !+r.direct_window
        ? "No direct publication check covers this diagnostic in the selected period. Agreement is unknown."
        : `${channel[k] || "NHC HURDAT2"} · ${r.direct_window} years in scope. ${pair(r.paired, r.direct_reports)} eligible IBTrACS reports paired (${rate(r.paired_pct)}). ${+r.paired ? num(r.same) + " agree on this diagnostic." : "Agreement is undefined."}`,
    );
    textAt(
      "relCheck",
      !+r.direct_window
        ? "Edition overlap alone cannot establish fidelity to an agency file."
        : channel[k]
          ? `One report per source at the same UTC, then the same centre rounded to 0.1°. Without the centre check, ${pair(r.same_utc, r.unique_utc)} agree (${rate(r.utc_pct)}). Time and location cannot prove storm identity.`
          : `Same ATCF identifier and UTC. Both sources must report ≥34 kt. Positive in both as a share of positive in either is ${pair(r.both, r.positive_union)} (${rate(r.positive_pct)}). Shared absences count toward overall agreement. Radius magnitudes are outside this check.`,
    );
    textAt(
      "relEdit",
      `${edSpan} · v04r00 → v04r01. ${pair(r.shared, r.union)} eligible keys occur in both ALL files (${rate(r.overlap_pct)}). Earlier only ${num(r.old_only)}, later only ${num(r.new_only)}. ${+r.shared ? num(r.changed) + " shared diagnostic values differ." : "No shared denominator for change."}`,
    );
    textAt(
      "relFlags",
      `Before filtering for original reports, ${num(r.old_candidates)} earlier and ${num(r.new_candidates)} later candidates qualify. ${k === "nadi" ? "None in the earlier edition pass the O/V flag filter. " : ""}${+r.all_only + +r.subset_only + +r.scope_changed ? "Current ALL vs since1980 file differences: " + r.all_only + " ALL only, " + r.subset_only + " subset only, " + r.scope_changed + " changed. " : ""}${+r.end > 2022 ? "2023–24 are outside the edition comparison." : ""}`,
    );
    textAt(
      "relEvent",
      `${e.start}${e.start === e.end ? "" : "–" + e.end} · ${e.title}${+r.anchor_inside ? "" : " (outside selected years)"}. ${e.caution}`,
    );
    textAt(
      "relTest",
      `Full-series scan · Earliest maximum in ${r.full_split} (${r.full_maxima} maximum year${+r.full_maxima > 1 ? "s" : ""}). Holm-adjusted p = ${(+r.full_holm_3).toFixed(5)} for 3-year blocks and ${(+r.full_holm_5).toFixed(5)} for 5-year blocks. These exploratory dates cannot identify causes.`,
    );
    $("relHistory").setAttribute("href", "#regimes?series=" + k);
    $("relScan").setAttribute("href", "#breaks?series=" + k);
    function inspect() {
      textAt("relShare", "Copy link");
      const a = years.find((t) => t.year === year.value)!;
      textAt(
        "relDetail",
        `${a.year}  ·  ${num(a.storm_years)} storms, ${num(a.reports)} reports  ·  ${+a.direct_window ? (+a.paired ? pair(a.same, a.paired) + " pairs agree" : "No pairs") : "No direct check"}  ·  ${+a.edition_window ? (+a.shared ? pair(a.changed, a.shared) + " shared keys changed" : "No shared keys") + "  ·  " + a.old_only + " earlier only, " + a.new_only + " later only" : "Outside edition window"}`,
      );
      $("relPlot")
        .querySelectorAll("button")
        .forEach((el) => el.setAttribute("aria-pressed", String(el.dataset.year === year.value)));
      const plot = $("relPlot"),
        selected = plot.querySelector<HTMLElement>("button[aria-pressed=true]");
      if (selected && plot.scrollWidth > plot.clientWidth) {
        plot.scrollLeft +=
          selected.getBoundingClientRect().left - plot.getBoundingClientRect().left - plot.clientWidth * 0.62;
      }
    }
    const tile = (title: string, n: number, d: number) =>
      `<i title="${title}" data-css="--rel:${d ? Math.min(100, (n * 100) / d) : 0}%" class="${!d ? "relNA" : n === 0 ? "relZero" : ""}">${!d ? "–" : ""}</i>`;
    const peak = Math.max(1, ...years.map((t) => +t.storm_years));
    $("relPlot").innerHTML =
      `<div><span>Storms · max ${peak}</span><span>Paired / reports</span><span>Shared / union</span></div>` +
      years
        .map(
          (t, i) =>
            `<button type="button" aria-label="Inspect ${t.year}" data-year="${t.year}">${tile(t.year + " · " + t.storm_years + " storms", +t.storm_years, peak)}${tile(t.year + " · publication coverage", +t.paired, +t.direct_window ? +t.reports : 0)}${tile(t.year + " · edition overlap", +t.shared, +t.shared + +t.old_only + +t.new_only)}<small>${i === 0 || i === years.length - 1 || (+t.year % 5 === 0 && i < years.length - 3) ? t.year : ""}</small></button>`,
        )
        .join("");
    $("relPlot")
      .querySelectorAll("button")
      .forEach(
        (el) =>
          (el.onclick = () => {
            year.value = el.dataset.year!;
            inspect();
          }),
      );
    year.onchange = inspect;
    inspect();
    textAt("relTitle", "Compare diagnostics · " + span);
    $("relTable").innerHTML = rows
      .map(
        (t) =>
          `<tr class="${k === t.series ? "relActive" : ""}"><td><button data-key="${t.series}">${regimeLabels[t.series]}</button></td><td>${t.observed}</td><td>${t.supported}</td><td>${num(t.paired)}</td><td>${rate(t.same_pct)}</td><td>${num(t.shared)}</td><td>${rate(t.changed_pct)}</td><td>${num(t.old_only)}</td><td>${num(t.new_only)}</td></tr>`,
      )
      .join("");
    $("relTable")
      .querySelectorAll("button")
      .forEach(
        (el) =>
          (el.onclick = () => {
            series.value = el.dataset.key!;
            draw("");
            series.focus();
            $("reliability").scrollIntoView();
          }),
      );
    $("relCSV").onclick = () => revDownload("stormledger-period-" + period.value, rows);
    $("relAnnual").onclick = () => revDownload("stormledger-" + k + "-" + period.value, years);
  }
  series.onchange = period.onchange = () => draw("");
  $("relAll").onclick = () => revDownload("stormledger-reliability", periods);
  $("relShare").onclick = async () => {
    const url =
      location.href.split("#")[0] +
      "#reliability?" +
      new URLSearchParams({ series: series.value, period: period.value, year: year.value });
    history.replaceState(null, "", url);
    try {
      await navigator.clipboard.writeText(url);
      textAt("relShare", "Link copied");
    } catch {
      textAt("relShare", "Copy address bar");
    }
  };
  draw(params.get("year") || "");
}
