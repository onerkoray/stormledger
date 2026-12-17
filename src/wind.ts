interface Window {
  WIND: string;
}
const windKey = (r: RecordRow) => r.left + "~" + r.right;
const windSize = 12;
let scopes: RecordRow[] = [],
  estimatesWind: RecordRow[] = [],
  windData: RecordRow[] = [],
  selectedWind: RecordRow[] = [],
  windPage = 0;
let windSelected: RecordRow | undefined;
let rowsHeader = "";
function readTable(t: string) {
  const lines = t.trim().split("\n"),
    keys = lines.shift()!.split(",");
  return lines.map((line) => {
    const cols = line.split(",");
    return Object.fromEntries(keys.map((k, i) => [k, cols[i]])) as RecordRow;
  });
}
function windRoute(p: URLSearchParams) {
  const b = p.get("basin") || "WP",
    s = p.get("sample") || "d100";
  field("windBasin").value = Object.hasOwn(names, b) ? b : "WP";
  field("windSample").value = ["all", "d100", "d200"].includes(s) ? s : "d100";
  changeWind(p.get("pair") || "jtwc_wp~TOKYO", p.get("sid") || "2013306N07162");
}
function changeWind(pref: string, sid = "") {
  const rows = scopes.filter(
    (r) => r.sample === field("windSample").value && r.basin === field("windBasin").value,
  );
  const choices = rows.filter((r) => +r.included).sort((a, b) => +b.storms - +a.storms);
  const sel = $("windPair") as HTMLSelectElement;
  sel.replaceChildren(
    ...choices.map(
      (r) =>
        new Option(
          `${label(r.left)} (${r.left_min}m) / ${label(r.right)} (${r.right_min}m)`,
          windKey(r),
        ),
    ),
  );
  sel.disabled = choices.length === 0;
  $("windMain").hidden = sel.disabled;
  btn("windExport").disabled = sel.disabled;
  btn("windLink").disabled = sel.disabled;
  if (sel.disabled) {
    sel.add(new Option("No eligible pairs", ""));
    textAt(
      "windInfo",
      rows.length
        ? "No pair reaches 30 storms. Largest available group: " +
            Math.max(...rows.map((r) => +r.storms)) +
            " storms."
        : "No matched wind reports under this filter.",
    );
    return;
  }
  if (choices.some((r) => windKey(r) === pref)) sel.value = pref;
  const test = (r: RecordRow) =>
    r.sample === field("windSample").value &&
    r.basin === field("windBasin").value &&
    windKey(r) === sel.value;
  const series = estimatesWind.filter(test),
    first = series[0];
  selectedWind = windData
    .filter(test)
    .sort((a, b) => +a.rank_a - +b.rank_a || a.sid.localeCompare(b.sid));
  const a = label(first.left),
    b = label(first.right);
  textAt(
    "windInfo",
    fmt(+first.matches) +
      " shared times · Peaks use only the selected distance sample. Averaging periods are in minutes.",
  );
  textAt("windTotal", fmt(selectedWind.length) + " storms");
  textAt("axes", "Horizontal axis · " + a + "     /     Vertical axis · " + b);
  textAt("leftName", a + " rank");
  textAt("rightName", b + " rank");
  textAt("tau", (+first.tau_b).toFixed(3));
  textAt("rho", (+first.spearman).toFixed(3));
  textAt("topTen", (+first.top10_overlap * 100).toFixed(1) + "%");
  textAt("middle", (+first.median_rank_gap).toFixed(1));
  textAt(
    "tieRange",
    first.min_shared10 === first.max_shared10
      ? "All ways of breaking ties give " + first.min_shared10 + " shared storms in the top ten."
      : "Breaking ties to make two lists of ten gives between " +
          first.min_shared10 +
          " and " +
          first.max_shared10 +
          " shared storms.",
  );
  const converted = series.length === 2;
  textAt(
    "scenarioTitle",
    converted
      ? "Conversion sensitivity"
      : first.scenario === "ranks"
        ? "Different averaging periods"
        : "Ten-minute peaks",
  );
  if (first.scenario === "ranks") {
    $("scenarios").replaceChildren();
    textAt(
      "windNote",
      first.left.startsWith("jtwc") && first.right !== "NEWDELHI" && first.right !== "CMA"
        ? "Rank comparison only. Select a distance screen to test two at-sea assumptions for this pair."
        : "Rank comparison only. This edition does not impose a common wind scale on these records.",
    );
  } else {
    $("scenarios").innerHTML =
      `<p class="windSub">Mean peak gap in knots · ${a} minus ${b}</p>` +
      series
        .map(
          (r) =>
            `<div class="factor"><div class="row"><b>${r.scenario === "sea93" ? "At sea × 0.93" : r.scenario === "legacy88" ? "Historical × 0.88" : "Reported scale"}</b><strong>${+r.mean_gap_kt > 0 ? "+" : ""}${(+r.mean_gap_kt).toFixed(2)} kt</strong></div><p>95% interval ${(+r.boot_low).toFixed(2)} to ${(+r.boot_high).toFixed(2)} kt</p><p>Only ${a} ≥64 kt <b>${r.left_only_64}</b> · Only ${b} ≥64 kt <b>${r.right_only_64}</b></p></div>`,
        )
        .join("");
    textAt(
      "windNote",
      converted
        ? "Changing the factor changes the 64 kt classification for " +
            (+first.left_only_64 -
              +series[1].left_only_64 +
              (+series[1].right_only_64 - +first.right_only_64)) +
            " storms. Ranks stay fixed. Distance is a proxy for exposure."
        : "Both sources report ten-minute winds. The 64 kt screen is illustrative.",
    );
  }
  windSelected = selectedWind.find((r) => r.sid === sid) || selectedWind[0];
  field("windFind").value = "";
  field("windSort").value = "rank_a";
  windPage = 0;
  windTable();
  scatter();
}
function scatter() {
  if (!windSelected || $("windMain").hidden || $("wind").hidden) return;
  const w = Math.max(210, $("scatter").clientWidth),
    h = Math.min(400, w * 0.86),
    n = selectedWind.length;
  const x = (r: number) => 36 + ((w - 55) * (r - 1)) / (n - 1),
    y = (r: number) => 14 + ((h - 43) * (r - 1)) / (n - 1);
  let svg = `<svg role="img" aria-label="Paired storm ranks, rank one at upper left. Values in Storm ledger." viewBox="0 0 ${w} ${h}">`;
  for (let i = 0; i <= 4; i++) {
    const t = Math.max(1, Math.round((i * n) / 4)),
      u = x(t),
      v = y(t);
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
    const dist = (z: RecordRow) =>
      Math.hypot(x(+z.rank_a) - e.clientX + rect.left, y(+z.rank_b) - e.clientY + rect.top);
    windSelected = selectedWind.reduce((a, b) => (dist(a) <= dist(b) ? a : b));
    scatter();
  };
  textAt(
    "picked",
    r.name +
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
      +r.rank_b,
  );
}
function windTable() {
  const q = field("windFind").value.trim().toLowerCase().split(/\s+/);
  const sort = field("windSort").value;
  const val = (r: RecordRow) => (sort === "gap" ? -Math.abs(+r.rank_a - +r.rank_b) : +r[sort]);
  const rows = selectedWind
    .filter((r) => q.every((v) => (r.name + " " + r.sid + " " + r.season).toLowerCase().includes(v)))
    .sort((a, b) => val(a) - val(b));
  const n = Math.ceil(rows.length / windSize);
  windPage = Math.max(0, Math.min(windPage, n - 1));
  $("windRows").innerHTML =
    rows
      .slice(windPage * windSize, (windPage + 1) * windSize)
      .map(
        (r) =>
          `<tr><td><button data-sid="${r.sid}">${html(r.name || "Unnamed")} · ${r.sid}</button></td><td>${r.season}</td><td>${r.n}</td><td>${+r.rank_a}</td><td>${+r.rank_b}</td><td>${Math.abs(+r.rank_a - +r.rank_b)}</td><td>${plus(+r.lag_hours)}</td></tr>`,
      )
      .join("") || '<tr><td colspan="7">No storm matches this search.</td></tr>';
  textAt("windPages", n ? `${windPage + 1} / ${n}` : "0 results");
  btn("windPrev").disabled = !windPage;
  btn("windNext").disabled = windPage + 1 >= n;
}
async function setupWind() {
  const bytes = Uint8Array.from(atob(window.WIND), (c) => c.charCodeAt(0));
  const csv = await new Response(
    new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
  ).text();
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
    const id = (e.target as HTMLElement).dataset.sid;
    if (!id) return;
    windSelected = selectedWind.find((r) => r.sid === id);
    scatter();
    $("picked").scrollIntoView({ block: "center" });
  };
  $("windExport").onclick = () =>
    download(
      ["wind", field("windBasin").value, field("windSample").value, field("windPair").value].join("-"),
      [rowsHeader, ...selectedWind.map((r) => Object.values(r).join(","))].join("\n") + "\n",
    );
  $("windStats").onclick = () => download("wind-estimates", stats + "\n");
  $("windScopes").onclick = () => download("wind-scope", overview + "\n");
  $("windLink").onclick = async () => {
    const link =
      location.href.split("#")[0] +
      "#wind?" +
      new URLSearchParams({
        basin: field("windBasin").value,
        sample: field("windSample").value,
        pair: field("windPair").value,
        sid: windSelected!.sid,
      });
    try {
      await navigator.clipboard.writeText(link);
      textAt("windLink", "Copied");
      setTimeout(() => textAt("windLink", "Copy study link"), 1600);
    } catch {
      window.prompt("Copy study link", link);
    }
  };
  new ResizeObserver(scatter).observe($("scatter"));
}
