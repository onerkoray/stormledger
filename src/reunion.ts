interface Window {
  REUNION: Record<string, RecordRow[]>;
}
function reunionRoute(p: URLSearchParams) {
  const { reunion_results: results, reunion_subsets: subsets, reunion_patterns: patterns } = window.REUNION;
  const years = results.slice(0, -1);
  const stages = ["All", "1987–1998", "1999–2000", "2001–2024"];
  const choices = [...stages, ...years.map((r) => r.year)];
  const orders = ["CPW", "CWP", "PCW", "PWC", "WCP", "WPC"];
  const names = ["Position", "Pressure", "Wind"];
  const pick = (id: string, k: string, fallback: string) => {
    const el = $(id) as HTMLSelectElement;
    el.value = p.get(k) || fallback;
    if (el.selectedIndex < 0) el.value = fallback;
    return el;
  };
  $("uYear").innerHTML = choices
    .map((k) => `<option value="${k}">${k === "All" ? "All years" : k}</option>`)
    .join("");
  $("uOrder").innerHTML =
    '<option value="mean">All six orders</option>' +
    orders.map((k) => `<option value="${k}">${k.split("").join(" → ")}</option>`).join("");
  const year = pick("uYear", "year", "All"),
    order = pick("uOrder", "order", "mean"),
    sample = pick("uSample", "sample", "screen");
  const contains = (k: string, y: string) => k === "All" || (y >= k.slice(0, 4) && y <= k.slice(-4));
  const sum = (rows: RecordRow[], key: string) => rows.reduce((s, r) => s + Number(r[key]), 0);
  const pct = (v: number, n: number) => (n ? ((100 * v) / n).toFixed(1) + "%" : "—");
  const label = (k: string) => (k === "All" ? "1987–2024" : k);
  $("uPlot").innerHTML = years
    .map((r, i) => {
      const alt = `${r.year} · ${r.exact} original, ${r.recovered} gained, ${r.residual} different`;
      return `<button type="button" data-year="${r.year}" title="${alt}" aria-label="${alt}"><i data-css="height:${(100 * +r.recovered) / +r.shared}%"></i><i data-css="height:${(100 * +r.exact) / +r.shared}%"></i>${[0, 8, 16, 24, 31, 37].includes(i) ? "<small>" + r.year + "</small>" : ""}</button>`;
    })
    .join("");
  function draw() {
    textAt("uLink", "Copy link");
    const k = year.value,
      inside = (r: RecordRow) => contains(k, r.year),
      filtered = years.filter(inside);
    const v = (key: string) => sum(filtered, key);
    const n = v("shared"),
      res = v("residual");
    $("uPlot")
      .querySelectorAll("button")
      .forEach((b) => b.setAttribute("aria-pressed", String(k !== "All" && contains(k, b.dataset.year!))));
    $("uFacts").innerHTML = [
      ["Original", "exact"],
      ["Gain at 0.1°", "recovered"],
      ["Residual", "residual"],
    ]
      .map(([title, key]) => `<span><strong>${fmt(v(key))}</strong>${title} · ${pct(v(key), n)}</span>`)
      .join("");
    textAt(
      "uBounds",
      `${label(k)} · ${fmt(n)} shared slots. Depending on how simultaneous records are paired, ${fmt(v("lower"))} to ${fmt(v("rounded"))} slots can agree at 0.1°. The bars use the maximum with half steps rounded away from zero. Rounding ties to even gives ${fmt(v("even_grid"))}.`,
    );
    const m = Array.from({ length: 8 }, (_, i) =>
      sum(
        subsets.filter((r) => inside(r) && +r.mask === i),
        "upper",
      ),
    );
    const selected = order.value === "mean" ? orders : [order.value];
    const amounts = [0, 0, 0];
    for (const seq of selected) {
      let mask = 0;
      for (const code of seq) {
        const idx = "CPW".indexOf(code),
          next = mask | (1 << idx);
        amounts[idx] += m[mask] - m[next];
        mask = next;
      }
    }
    textAt(
      "uExplain",
      `${fmt(res)} slots remain different after rounding. ${selected.length > 1 ? "Each field receives its average loss of matches across all six orders." : "The first field to break a match receives the loss in this order."}`,
    );
    $("uBars").innerHTML = names
      .map((s, i) => {
        const a = amounts[i] / selected.length;
        return `<div><span>${s}</span><b>${a.toLocaleString("en-US", { maximumFractionDigits: 2 })} · ${pct(a, res)}</b></div><div class="uTrack"><i data-css="width:${res ? (100 * a) / res : 0}%"></i></div>`;
      })
      .join("");
    textAt(
      "uCaution",
      res
        ? "C = coordinates, P = pressure, W = wind. Shared losses can shift with order. These shares do not identify causes."
        : "All slots can match. Percentages are undefined.",
    );
    const screen = sample.value === "screen";
    const intervals = window.REUNION.reunion_windows.filter((r) => r.sample === sample.value);
    const span = (r: RecordRow) =>
      [r.drop_min, r.drop_max].map((v) => (+v).toFixed(3).replace("-", "−")).join(" to ");
    textAt(
      "uDrop",
      "Omitting one year at a time gives changes of " +
        span(intervals[0]) +
        " knots in 1987–1998 and " +
        span(intervals[2]) +
        " knots in 2001–2024. These ranges describe sensitivity to individual years.",
    );
    textAt(
      "uSampleText",
      (screen
        ? "Only complete pairs with matching pressure and position at 0.1°. "
        : "All single-record times with both winds reported. ") +
        "Each gap is a mean absolute difference in knots. Multiply the IBTrACS wind by the column factor before comparing it with the native value.",
    );
    $("uWindows").innerHTML = [...stages.slice(1), ...(stages.slice(1).includes(k) ? [] : [k])]
      .map((t) => {
        const rs = years.filter((r) => contains(t, r.year)),
          get = (key: string) => sum(rs, key);
        const count = screen ? get("wind_same") + get("wind_lower") + get("wind_higher") : get("wind_pairs");
        const gap = (id: string) => get((screen ? "" : "all_") + "abs_" + id) / (10 * count);
        const x = gap("100"),
          y = gap("110");
        return `<tr class="${t === k ? "uHighlight" : ""}"><td>${label(t)}</td><td>${fmt(count)}</td>${[x, y, y - x].map((z) => "<td>" + (count ? z.toFixed(3).replace("-", "−") : "—") + "</td>").join("")}</tr>`;
      })
      .join("");
    textAt(
      "uWindNote",
      screen
        ? `${label(k)} · The native wind is higher in ${fmt(v("wind_higher"))} pairs, identical in ${fmt(v("wind_same"))} and lower in ${fmt(v("wind_lower"))}. The 1.10× scenario brings ${fmt(v("closer_110"))} pairs closer.`
        : "This broader sample also allows differences in pressure, position or pressure availability. Gaps can include unrelated storms at a shared time.",
    );
    textAt("uPeriod", label(k));
    const mask = patterns.filter(inside);
    const cells = Array.from({ length: 16 }, (_, i) =>
      sum(
        mask.filter((r) => +r.mask === i),
        "slots",
      ),
    );
    textAt(
      "uUnique",
      `${fmt(v("single_grid"))} of ${fmt(v("single"))} single-record times agree on the common grid. Requiring complete records leaves ${fmt(v("complete_grid"))} matches among ${fmt(v("single_complete"))} times. Wind alone differs at ${fmt(cells[4])} times.`,
    );
    $("uMasks").innerHTML = cells
      .map(
        (c, i) =>
          `<tr><td>${[...names, "Missingness"].filter((_, j) => i & (1 << j)).join(" + ") || "No differences"}</td><td>${fmt(c)}</td><td>${pct(c, v("single"))}</td></tr>`,
      )
      .join("");
    $("uSub").onclick = () => revDownload("stormledger-field-subsets", subsets.filter(inside));
    $("uExport").onclick = () => revDownload("stormledger-patterns", mask);
  }
  $("uPlot")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          year.value = b.dataset.year!;
          draw();
        }),
    );
  $("uCSV").onclick = () => revDownload("stormledger-reunion", years);
  $("uStability").onclick = () => revDownload("stormledger-reunion-periods", window.REUNION.reunion_windows);
  year.onchange = sample.onchange = order.onchange = draw;
  $("uLink").onclick = async () => {
    const link =
      location.href.split("#")[0] +
      "#reunion?" +
      new URLSearchParams({ year: year.value, order: order.value, sample: sample.value });
    history.replaceState(null, "", link);
    try {
      await navigator.clipboard.writeText(link);
      textAt("uLink", "Link copied");
    } catch {
      textAt("uLink", "Copy address bar");
    }
  };
  draw();
}
