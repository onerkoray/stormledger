interface Window {
  ATLAS: string;
  COAST: string;
}
let atlasRows: RecordRow[] = [];
const aSeasons = ["1980-1994", "1995-2009", "2010-2024"];
const aControl = ["Metric", "Period", "Grid", "Min", "Pair", "Cell"];
const aConfig: Record<string, [string, string, number[], number, string]> = {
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
const aValue = (k: string) => field("a" + k).value;
const aPairName = (p: string) => (p === "all" ? "All eligible pairs" : p.split("~").map(label).join(" / "));
const aKey = (r: RecordRow) => r.west + "_" + r.south;
const aLon = (x: number) => (x === 0 || x === 180 ? x + "°" : x > 180 ? 360 - x + "°W" : x + "°E");
const aLat = (y: number) => Math.abs(y) + "°" + (y < 0 ? "S" : y > 0 ? "N" : "");
function aLabel(r: RecordRow) {
  const x = +r.west,
    y = +r.south,
    s = +r.area;
  return `${aLat(y)}–${aLat(y + s)} · ${aLon(x)}–${aLon(x + s)}`;
}
async function setupAtlas() {
  const bytes = Uint8Array.from(atob(window.ATLAS), (c) => c.charCodeAt(0));
  atlasRows = readTable(
    await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text(),
  );
  for (const k of aControl.slice(0, 5))
    $("a" + k).onchange = () => renderAtlas(aValue("Pair"), aValue("Cell"));
  $("aZoom").onclick = () => {
    const large = $("aMap").classList.toggle("large");
    $("aZoom").setAttribute("aria-pressed", String(large));
    textAt("aZoom", large ? "Fit map" : "Enlarge");
    if (large) $("aFocus").scrollIntoView({ block: "nearest", inline: "center" });
  };
  $("aReset").onclick = () => atlasRoute(new URLSearchParams());
  $("aLink").onclick = async () => {
    const params = new URLSearchParams(aControl.map((k) => [k.toLowerCase(), aValue(k)]));
    const link = location.href.split("#")[0] + "#atlas?" + params;
    history.replaceState(null, "", link);
    try {
      await navigator.clipboard.writeText(link);
      textAt("aLink", "Link copied");
    } catch {
      textAt("aLink", "Copy address bar");
    }
  };
}
function atlasRoute(p: URLSearchParams) {
  $("aMap").classList.remove("large");
  $("aZoom").setAttribute("aria-pressed", "false");
  textAt("aZoom", "Enlarge");
  for (const k of aControl.slice(0, 4)) {
    const node = $("a" + k) as HTMLSelectElement;
    node.value = p.get(k.toLowerCase()) || "";
    if (node.selectedIndex < 0) node.selectedIndex = 0;
  }
  renderAtlas(p.get("pair") || "all", p.get("cell") || "");
}
function renderAtlas(prefer: string, cell: string) {
  textAt("aLink", "Copy link");
  const metric = aValue("Metric"),
    period = aValue("Period"),
    grid = aValue("Grid"),
    min = +aValue("Min"),
    change = period === "change",
    s = +grid;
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
  const get = (r: RecordRow, p: string) => byKey.get([r.area, aKey(r), p].join(":"));
  const ok = (r?: RecordRow) => !!r?.mean_abs && +r.storms >= min;
  const show = (v: number) => v.toFixed(2);
  const value = (r: RecordRow): number | null => {
    if (!change) return ok(r) ? +r.mean_abs : null;
    const [a, m, b] = aSeasons.map((p) => get(r, p));
    return ok(a) && ok(m) && ok(b) ? +b!.mean_abs - +a!.mean_abs : null;
  };
  const display = (r?: RecordRow) =>
    !r || value(r) === null ? "—" : (change && value(r)! > 0 ? "+" : "") + show(value(r)!);
  const active = own.filter((r) => r.period === (change ? "all" : period));
  const world = active.find((r) => r.area === "world");
  const cells = active
    .filter((r) => r.area === grid)
    .sort((a, b) => Number(value(b) !== null) - Number(value(a) !== null) || +b.storms - +a.storms);
  const supported = cells.filter((r) => value(r) !== null);
  const summary = change
    ? `<span><b>${supported.filter((r) => value(r)! < 0).length}</b> cells with smaller gaps</span><span><b>${supported.filter((r) => value(r)! > 0).length}</b> with larger gaps</span><span>2010–24 minus 1980–94</span>`
    : `<span><b>${fmt(+(world?.storms || 0))}</b> storms</span><span><b>${fmt(+(world?.comparisons || 0))}</b> comparisons</span><span>Storm mean <b>${display(world)} ${unit}</b></span><span>Pair-time mean <b>${ok(world) ? show(+world!.mean_pooled) : "—"} ${unit}</b></span>`;
  $("aScope").innerHTML = summary + `<a href="#methods">Atlas protocol →</a>`;
  textAt("aTitle", title + (change ? " change" : "") + " · " + unit);
  const bins = change ? [-2 * step, -step, 0, step, 2 * step] : breaks;
  const colors = change
    ? ["#173c88", "#457fbe", "#a4d6f4", "#ffde9b", "#db8138", "#9b321e"]
    : ["#b8ede1", "#79d3d2", "#3caaca", "#2a7db4", "#374e99", "#3e226b"];
  const colour = (v: number | null) =>
    v === null ? "url(#sparse)" : change && v === 0 ? "#ccc" : colors[bins.filter((n) => v >= n).length];
  const legends = colors.map(
    (c, i) =>
      `<span><i data-css="background:${c}"></i>${i === 0 ? "&lt; " + bins[0] : i === 5 ? "≥ " + bins[4] : bins[i - 1] + " to &lt; " + bins[i]}</span>`,
  );
  $("aLegend").innerHTML =
    legends.join("") +
    (change ? '<span><i data-css="background:#ccc"></i>Zero</span>' : "") +
    '<span><i class="aStripe"></i>Below support</span>';
  const lines =
    Array.from({ length: 11 }, (_, i) => (i + 1) * 30)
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
  textAt(
    "aRead",
    `${supported.length} of ${cells.length} occupied cells meet the minimum of ${min} storms and 5 seasons${change ? " in each of the three periods" : ""}. Unmarked areas have no matched records. ${change ? "Blue means smaller gaps. Orange means larger gaps." : "Darker shades indicate larger mean absolute differences."}`,
  );
  const select = $("aCell") as HTMLSelectElement;
  select.replaceChildren(...cells.map((r) => new Option(aLabel(r), aKey(r))));
  select.disabled = !cells.length;
  const inspect = (id: string) => {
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
          return `<tr><td>${p.replace("-", "–")}</td><td>${q?.storms || 0}</td><td>${ok(q) ? show(+q!.mean_abs) : "—"}</td></tr>`;
        })
        .join("") +
      "</tbody></table><small>Means use the same metric and pair.</small>";
  };
  select.onchange = () => inspect(select.value);
  $("aMap")
    .querySelectorAll<SVGRectElement>(".aTile")
    .forEach((el) => (el.onclick = () => inspect(el.dataset.cell!)));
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
              return ok(q) ? show(+q!.mean_abs) : "—";
            }),
            display(r),
          ]
        : [
            fmt(+(r?.storms || 0)),
            r?.seasons || 0,
            fmt(+(r?.comparisons || 0)),
            display(r),
            ok(r) ? show(+r!.mean_pooled) : "—",
          ];
      return (
        "<tr><td>" +
        (i ? Object.values(names)[i - 1] : "All matched storms") +
        "</td>" +
        cols.map((v) => "<td>" + v + "</td>").join("") +
        "</tr>"
      );
    })
    .join("");
  textAt(
    "aHelp",
    method +
      " Values in " +
      unit +
      ". A dash indicates insufficient support. " +
      (change
        ? "Basin changes use all matched storms within the basin, independently of cell support. Period differences can reflect reporting changes."
        : "Differences measure agreement, not error against a known track."),
  );
  for (const [id, set, kind] of [
    ["aCSV", cells, "grid"],
    ["aRegionCSV", regions.filter(Boolean) as RecordRow[], "regions"],
  ] as const) {
    btn(id).disabled = !set.length;
    $(id).onclick = () =>
      revDownload(
        "stormledger-" + metric + "-" + kind + "-" + period,
        set.map((r) => {
          const extra: RecordRow = {
            min_storms: min.toString(),
            view: period,
            displayed: value(r) === null ? "" : value(r)!.toFixed(4),
          };
          if (change)
            for (const p of aSeasons) {
              const q = get(r, p);
              extra["mean_" + p] = ok(q) ? q!.mean_abs : "";
              extra["storms_" + p] = q?.storms || "0";
              extra["seasons_" + p] = q?.seasons || "0";
            }
          return { ...r, ...extra };
        }),
      );
  }
}
