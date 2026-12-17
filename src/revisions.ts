interface Window {
  REVISIONS: string;
}
const revControls = ["rVersion", "rMetric", "rBasin", "rProvider", "rEra", "rMode"];
let revData: RecordRow[] = [],
  revEvents: RecordRow[] = [],
  revList: RecordRow[] = [],
  revPos = 0;
const revID = (r: RecordRow) => [r.sid, r.season, r.basin, r.provider].join("~");
const revSum = (rs: RecordRow[], k: string) => rs.reduce((s, r) => s + +r[k], 0);
const revName = (r: RecordRow) => r.name || "UNNAMED";
function revRate(rs: RecordRow[]) {
  const n = revSum(rs, "matched");
  return n ? ((100 * revSum(rs, "changed")) / n).toFixed(2) + "%" : "—";
}
function revDownload(stem: string, rs: RecordRow[]) {
  if (rs.length)
    download(
      stem,
      [Object.keys(rs[0]).join(","), ...rs.map((r) => Object.values(r).join(","))].join("\n") + "\n",
    );
}
async function setupRevisions() {
  const b = Uint8Array.from(atob(window.REVISIONS), (c) => c.charCodeAt(0));
  const [panel, events] = (
    await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).text()
  ).split("\n\n");
  revData = readTable(panel);
  revEvents = readTable(events);
  if (revData.length !== 65986 || revEvents.length !== 13862) throw Error("Wrong revision release");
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
      (el as HTMLButtonElement).onclick = () =>
        revisionRoute(
          new URLSearchParams({
            rMetric: i === 2 ? "pressure" : "wind",
            record: [
              "2018348S08093~2019~SI~BOM",
              "1971249N26289~1971~NA~hurdat_atl",
              "2003034S12117~2003~SI~BOM",
            ][i],
          }),
        );
    });
}
function setRev(k: string, v: string) {
  const sel = $(k) as HTMLSelectElement;
  sel.value = v;
  if (sel.selectedIndex < 0) sel.selectedIndex = 0;
}
function revisionRoute(p: URLSearchParams) {
  for (const k of revControls) setRev(k, p.get(k) || "");
  field("rFind").value = "";
  refreshRevisions(p.get("record") ?? "2018348S08093~2019~SI~BOM", p.get("rProvider") || "");
}
let revPool: RecordRow[] = [];
function refreshRevisions(id: string, preferred = field("rProvider").value) {
  const [version, metric, basin] = revControls.map((k) => field(k).value),
    modern = version === "modern";
  const e = $("rEra") as HTMLSelectElement;
  e.options[1].disabled = !modern;
  if (!modern && e.value === "2020") e.value = "";
  const base = revData.filter(
    (r) =>
      r.transition === version &&
      r.metric === metric &&
      (!basin || r.basin === basin) &&
      (!e.value || Math.floor(+r.season / 10) * 10 === +e.value),
  );
  $("rProvider").replaceChildren(
    new Option("All sources", ""),
    ...[...new Set(base.map((r) => r.provider))].sort().map((v) => new Option(label(v), v)),
  );
  setRev("rProvider", preferred);
  const source = field("rProvider").value;
  revPool = base.filter((r) => !source || r.provider === source);
  const rows = revPool;
  textAt(
    "rContext",
    modern
      ? "28 May 2024 → 13 December 2026 · Original intensity reports through the 2022 season."
      : "30 September 2016 → 28 May 2024 · Legacy comparison through 2015. Source layouts and precision differ. " +
          fmt(revSum(rows, "grid_equal")) +
          " differences disappear on a whole-unit grid.",
  );
  const sum = (k: string) => fmt(revSum(rows, k));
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
      return (
        "<tr>" +
        [
          names[k],
          fmt(revSum(rs, "matched")),
          fmt(revSum(rs, "changed")),
          revRate(rs),
          ...["old_only", "new_only", "entered", "exited"].map((n) => fmt(revSum(rs, n))),
        ]
          .map((v) => "<td>" + v + "</td>")
          .join("") +
        "</tr>"
      );
    })
    .join("");
  textAt(
    "rThreshold",
    "Entered and exited count individual reports crossing " +
      (metric === "wind" ? "wind ≥ 64 kt." : "pressure ≤ 950 hPa.") +
      " These are illustrative cutoffs. Providers use different wind averaging periods.",
  );
  btn("rCSV").disabled = !rows.length;
  $("rCSV").onclick = () => revDownload("stormledger-" + version + "-" + metric, rows);
  pickRevision(id);
}
function pickRevision(id: string) {
  const q = field("rFind").value.trim().toUpperCase(),
    mode = field("rMode").value;
  revList = revPool.filter(
    (r) =>
      (r.sid + " " + revName(r)).includes(q) &&
      (mode === "all" ||
        (mode === "changes" && +r.changed > 0) ||
        (mode === "coverage" && +r.old_only + +r.new_only > 0) ||
        (mode === "cross" && +r.entered + +r.exited > 0) ||
        (mode === "extremes" && +r.total_extreme !== 0)),
  );
  revList.sort((a, b) => +b.changed - +a.changed || +b.matched - +a.matched || +b.season - +a.season);
  revPos = Math.max(
    0,
    revList.findIndex((r) => revID(r) === id),
  );
  drawRevision();
}
function drawRevision() {
  const page = Math.floor(revPos / 6) * 6,
    r = revList[revPos];
  $("rList").replaceChildren(
    ...revList.slice(page, page + 6).map((t, i) => {
      const button = document.createElement("button");
      button.innerHTML = `<span>${html(revName(t))} · ${t.season} <b>${t.changed} / ${t.matched}</b></span><small>${t.basin} · ${html(label(t.provider))} · ${t.sid}</small>`;
      button.setAttribute("aria-pressed", String(r === t));
      button.onclick = () => {
        revPos = page + i;
        drawRevision();
      };
      return button;
    }),
  );
  const selected = $("rList").querySelector<HTMLButtonElement>("button[aria-pressed=true]");
  if (selected) {
    const list = $("rList");
    const top = selected.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (top < 0 || top + selected.offsetHeight > list.clientHeight) list.scrollTop += top;
  }
  textAt(
    "rPages",
    r ? `${page + 1}–${Math.min(page + 6, revList.length)} of ${fmt(revList.length)}` : "0 records",
  );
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
  if (!r) return;
  const wind = r.metric === "wind",
    unit = wind ? "kt" : "hPa",
    extreme = wind ? "peak wind" : "minimum pressure";
  textAt("rMeta", names[r.basin] + " · " + label(r.provider) + " · " + r.sid);
  textAt("rTitle", revName(r) + " · " + r.season);
  textAt(
    "rCaption",
    `${r.changed} of ${r.matched} matched reports changed. ${r.old_only} reports appear only in the earlier selection and ${r.new_only} only in the later one.`,
  );
  textAt("rExtreme", "Change in " + extreme + " · " + unit);
  $("rDecomp").innerHTML = [
    ["Common times", r.common_extreme],
    ["Coverage effect", r.support],
    ["All times", r.total_extreme],
  ]
    .map(([k, v]) => `<div>${k}<b>${v === "" ? "—" : plus(+v)}</b></div>`)
    .join("");
  textAt(
    "rMeaning",
    !+r.matched
      ? "No shared report times. The change cannot be separated into components."
      : +r.total_extreme * +r.common_extreme < 0
        ? "The direction reverses when each edition uses its full set of times. Compare the matched reports below."
        : "Common-time change plus the coverage effect equals the full change. Positive numbers mean higher values in the later edition.",
  );
  const events = revEvents.filter(
    (e) => e.transition === r.transition && e.metric === r.metric && revID(e) === revID(r),
  );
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
    } catch {
      textAt("rLink", "Copy address bar");
    }
  };
  $("rDetail").hidden = !events.length;
  $("rBody").innerHTML = events
    .map(
      (e) =>
        `<tr><td>${e.utc}</td><td>${plus(+e.delta)} ${unit}</td><td>${+e.crossing === 0 ? "—" : +e.crossing > 0 ? "Entered" : "Exited"}</td></tr>`,
    )
    .join("");
  $("rChart").replaceChildren();
  textAt(
    "rRead",
    events.length
      ? "Select a bar to inspect its time and signed change."
      : "No changed matched reports in this selection.",
  );
  if (!events.length) return;
  const max = Math.max(...events.map((e) => Math.abs(+e.delta)));
  const chart = document.createElement("div");
  chart.className = "rBars";
  const title = document.createElement("h3");
  title.textContent = "Changed reports in time order · " + unit;
  const axis = document.createElement("div");
  axis.className = "rAxis";
  axis.innerHTML = `<span>+${max}</span><span>0</span><span>−${max}</span>`;
  for (const e of events) {
    const el = document.createElement("button"),
      v = +e.delta;
    const msg = e.utc + " UTC · " + plus(v) + " " + unit + (+e.crossing ? " · Threshold crossed" : "");
    el.title = msg;
    el.setAttribute("aria-label", msg);
    el.innerHTML = `<i data-css="${v > 0 ? "bottom" : "top"}:50%;background:var(--${v > 0 ? "blue" : "gold"});height:${(Math.abs(v) * 47) / max}%"></i>`;
    el.onfocus = el.onpointerenter = el.onclick = () => textAt("rRead", msg);
    chart.appendChild(el);
  }
  $("rChart").append(title, axis, chart);
}
