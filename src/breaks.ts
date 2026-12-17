interface Window {
  BREAKS: Record<string, RecordRow[]>;
}
function breaksRoute(params: URLSearchParams) {
  const {
    break_summary: summary,
    break_tests: tests,
    break_profile: profiles,
    break_annual: annual,
    break_native: native,
  } = window.BREAKS;
  const select = (id: string) => $(id) as HTMLSelectElement;
  const series = select("bSeries"),
    plan = select("bPlan"),
    year = select("bYear");
  const pick = (el: HTMLSelectElement, s: string, fallback: string) => {
    el.value = s;
    if (el.selectedIndex === -1) el.value = fallback;
  };
  series.innerHTML = summary
    .map((r) => `<option value="${r.series}">${regimeLabels[r.series]}</option>`)
    .join("");
  pick(series, params.get("series") || "reu", "reu");
  pick(plan, params.get("plan") || "0", "0");
  const two = (n: number) => n.toFixed(2).replace("-", "−");
  const dates = (a: string, b: string) => (a === b ? a : a + "–" + b);
  const probability = (n: string) => (+n).toFixed(5);
  const maxima = (k: string, w: string) =>
    profiles.filter((r) => r.series === k && r.weight === w && +r.maximum).map((r) => r.year);
  const model = [
    ["storm", "3", "head"],
    ["storm", "1", "head"],
    ["storm", "5", "head"],
    ["storm", "3", "tail"],
    ["report", "3", "head"],
  ];
  function draw(want: string) {
    const k = series.value,
      s = summary.find((r) => r.series === k)!,
      e = window.REGIMES.events.find((r) => r.series === k)!;
    const [weight, block, end] = model[+plan.value];
    const options = tests.filter((r) => r.weight === weight && r.block === block && r.fixed_end === end);
    const test = options.find((r) => r.series === k)!;
    const a = annual.filter((r) => r.series === k && +r.included),
      pr = profiles.filter((r) => r.series === k && r.weight === weight);
    const best = maxima(k, weight),
      y0 = best[0],
      unit = e.unit === "%" ? "%" : " " + e.unit,
      delta = unit === "%" ? " pp" : unit;
    textAt("bSupportTitle", regimeLabels[k] + " · minimum storm counts");
    $("bSupport").innerHTML = window.BREAKS.break_support
      .filter((r) => r.series === k)
      .map(
        (r) =>
          `<tr><td>${r.minimum}</td><td>${r.eligible}</td><td>${+r.years ? dates(r.first, r.last) : "—"}</td><td>${r.years}</td><td>${r.status === "ok" ? r.split + (+r.maxima > 1 ? " (tie)" : "") : r.status === "short" ? "Fewer than 18 years" : "No maximum"}</td></tr>`,
      )
      .join("");
    $("bSupportCSV").onclick = () => revDownload("stormledger-annual-support", window.BREAKS.break_support);
    const anchor = dates(s.anchor_start, s.anchor_end);
    textAt(
      "bMeasure",
      e.measure +
        " · " +
        e.unit +
        " · " +
        dates(s.first, s.last) +
        " · " +
        (weight === "report" ? "Report weights" : "Storm weights"),
    );
    year.innerHTML = pr.map((r) => `<option value="${r.year}">Split at ${r.year}</option>`).join("");
    $("bDates").innerHTML =
      `<div><strong>${best.join(" / ")}</strong>Peak year(s)</div><div><strong>${anchor}</strong>Documented</div>`;
    textAt(
      "bStatus",
      "Holm p = " +
        probability(test.holm) +
        " · " +
        (+test.pass_05 ? "Meets" : "Does not meet") +
        " the 5% threshold",
    );
    const outside = s.anchor_status !== "inside";
    const inWindow = best.some((t) => +t >= e.start && +t <= e.end);
    textAt(
      "bCompare",
      outside
        ? `The documented date lies outside the eligible splits (${s.earliest}–${s.latest}). This test cannot assess that date.`
        : (inWindow
            ? "At least one maximum falls within the documented transition."
            : "The highest score falls outside the documented transition.") +
            " Timing alone does not show causation.",
    );
    textAt(
      "bStability",
      `Primary scan · Omitting one year at a time gives first maxima in ${dates(s.omit_first, s.omit_last)}. Removing a straight-line trend gives ${s.detrended || "no maximum"}. With four years per side, the first maximum is ${s.side4}.`,
    );
    const check = native.filter((r) => r.series === k),
      agency = check.find((r) => r.source === "native"),
      paired = check.find((r) => r.source === "paired_archive");
    textAt(
      "bNative",
      agency
        ? paired
          ? `Matched reports · First maximum in ${paired.split} for IBTrACS and ${agency.split} for HURDAT2. With four years per side the HURDAT2 maximum starts in ${agency.side4}.`
          : `The Observatory’s own files (${agency.first}–${agency.last}) give a first maximum in ${agency.split}.`
        : e.caution,
    );
    const link = $("bSource") as HTMLAnchorElement;
    link.href = e.url;
    link.textContent = e.citation + " →";
    ($("bHistory") as HTMLAnchorElement).href = "#regimes?series=" + k;
    const x = (y: number) => 55 + ((y - +s.first) * 615) / (a.length - 1);
    const vals = a.map((r) => +r[weight]),
      lo = e.unit === "%" ? 0 : Math.floor(Math.min(...vals)) - 1,
      hi = e.unit === "%" ? 100 : Math.ceil(Math.max(...vals)) + 1;
    const pos = (v: number) => 151 - (124 * (v - lo)) / (hi - lo);
    const top = Math.max(...pr.map((r) => Math.abs(+r.u)));
    function inspect(w: string) {
      pick(year, w, y0);
      const r = pr.find((t) => t.year === year.value)!,
        b = annual.find((t) => t.series === k && t.year === r.year)!;
      textAt("bShare", "Copy link");
      const g = [
        `<svg viewBox="0 0 699 293" role="img" aria-label="Annual values with candidate scores underneath, ${s.first} to ${s.last}"><g fill="var(--sub)" font-size="13">`,
      ];
      for (let i = 0; i <= 2; i++) {
        const v = lo + ((hi - lo) * i) / 2,
          l = pos(v);
        g.push(
          `<path stroke="var(--line)" d="M54 ${l}H677"/><text x="46" y="${l + 5}" text-anchor="end">${v}</text>`,
        );
      }
      const step = x(+s.first + 1) - 55;
      g.push(
        `<rect fill="var(--sand)" x="${x(e.start) - step / 2}" y="18" width="${step * (1 + e.end - e.start)}" height="241"/><path fill="none" stroke="var(--accent)" stroke-width="2.4" d="M${a.map((t) => x(+t.year) + " " + pos(+t[weight])).join("L")}"/>`,
      );
      for (const t of a) {
        const cx = x(+t.year);
        g.push(
          `<circle cx="${cx}" cy="${pos(+t[weight])}" r="2.6" fill="var(--accent)"><title>${t.year} · ${two(+t[weight])}${unit}</title></circle>`,
        );
        if (
          (+t.year % 10 === 0 && +t.year - +s.first > 2 && +s.last - +t.year > 2) ||
          t.year === s.first ||
          t.year === s.last
        )
          g.push(`<text x="${cx}" y="282" text-anchor="middle">${t.year}</text>`);
      }
      g.push(`<text x="4" y="185">Rank score |U|</text><path stroke="var(--line)" d="M53 259H677"/>`);
      for (const t of pr) {
        const h = (64 * Math.abs(+t.u)) / top;
        g.push(
          `<rect x="${x(+t.year) - step * 0.36}" width="${step * 0.72}" y="${259 - h}" height="${h}" fill="${+t.maximum ? "var(--ink)" : "var(--accent)"}" opacity="${+t.maximum ? 1 : 0.42}"/>`,
        );
      }
      const cx = x(+r.year);
      g.push(
        `<path stroke="var(--ink)" stroke-dasharray="4 3" d="M${cx} 15V259"/><circle cx="${cx}" cy="${pos(+b[weight])}" r="5" stroke="var(--bg)" stroke-width="1.5" fill="var(--ink)"/>`,
      );
      for (const t of pr)
        g.push(
          `<rect data-y="${t.year}" x="${x(+t.year) - step / 2}" y="15" width="${step}" height="245" fill="transparent"><title>${t.year} · score ${Math.abs(+t.u)}</title></rect>`,
        );
      $("bGraphic").innerHTML = g.join("") + "</g></svg>";
      $("bGraphic")
        .querySelectorAll<SVGElement>("[data-y]")
        .forEach((el) => (el.onclick = () => inspect(el.dataset.y!)));
      $("bSides").innerHTML = [
        [two(+r.before) + unit, dates(s.first, String(+r.year - 1))],
        [two(+r.after) + unit, dates(r.year, s.last)],
        [two(+r.delta) + delta, "Change in mean"],
      ]
        .map(([v, t]) => `<span><strong>${v}</strong>${t}</span>`)
        .join("");
      textAt(
        "bHover",
        `${r.year} begins the later period. Annual value ${two(+b[weight])}${unit} from ${b.storm_years} storms. Score ${Math.abs(+r.u)} of ${top}. Select a split on the chart or use the year menu. The p-values refer to the full scan.`,
      );
    }
    year.onchange = () => inspect(year.value);
    $("bPeak").onclick = () => inspect(y0);
    $("bCSV").onclick = () => revDownload("stormledger-scores-" + k + "-" + weight, pr);
    inspect(want);
    textAt(
      "bPrompt",
      `${options.filter((t) => +t.pass_05).length} of 11 series meet the adjusted 5% threshold. Select a series to inspect it above. When years tie, the earliest maximum is used for the comparison.`,
    );
    $("bTable").innerHTML = summary
      .map((row) => {
        const t = options.find((v) => v.series === row.series)!,
          peaks = maxima(row.series, weight);
        return `<tr class="${t.series === k ? "bNow" : ""}"><td><button data-key="${t.series}">${regimeLabels[t.series]}</button></td><td>${peaks[0]}</td><td>${peaks.join(", ")}</td><td>${probability(t.p)}</td><td>${probability(t.holm)}</td><td>${+t.pass_05 ? "Meets" : "Does not meet"}</td></tr>`;
      })
      .join("");
    $("bTable")
      .querySelectorAll("button")
      .forEach(
        (el) =>
          (el.onclick = () => {
            series.value = el.dataset.key!;
            draw("");
            series.focus();
            $("breaks").scrollIntoView();
          }),
      );
    textAt(
      "bPerm",
      `${regimeLabels[k]} · ${test.groups} complete blocks. ${+test.remainder ? test.remainder + " remaining years held fixed at the " + (end === "head" ? "start." : "end.") : "No remainder."} ${test.exceed} of ${fmt(+test.draws)} ${test.method === "mc" ? "random draws" : "enumerated orders"} equal or exceed the observed maximum. ${test.method === "mc" ? "One is added to both counts for the Monte Carlo p-value." : ""}`,
    );
  }
  series.onchange = () => draw("");
  plan.onchange = () => draw("");
  $("bAll").onclick = () => revDownload("stormledger-break-summary", summary);
  $("bTests").onclick = () => revDownload("stormledger-break-tests", tests);
  $("bPub").onclick = () => revDownload("stormledger-break-native", native);
  $("bShare").onclick = async () => {
    const url =
      location.href.split("#")[0] +
      "#breaks?" +
      new URLSearchParams({ series: series.value, plan: plan.value, year: year.value });
    history.replaceState(null, "", url);
    try {
      await navigator.clipboard.writeText(url);
      textAt("bShare", "Link copied");
    } catch {
      textAt("bShare", "Copy address bar");
    }
  };
  draw(params.get("year") || "");
}
