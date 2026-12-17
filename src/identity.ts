interface Window {
  IDENTITIES: string;
}
const idLabels: RecordRow = {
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
const idNotes: RecordRow = {
  corroborated:
    "The tracks overlap in time and space and share a single ATCF code. This is a candidate link.",
  geometry: "The tracks meet the position rule. At least one lacks a usable ATCF code.",
  split:
    "One earlier track overlaps multiple later tracks. Review the individual time spans before interpreting changes.",
  merge:
    "Multiple earlier tracks overlap one later track. These records are excluded from the one-to-one replay.",
  role_only:
    "This ID occurs in a secondary track in the other edition. No qualifying main-track link was found.",
  eligibility:
    "Both editions have this main-track ID. Only one contributes eligible wind or pressure values.",
  unresolved:
    "No main-track candidate meets even the wide screen. The record may still have a counterpart.",
  wide_only: "This link requires the wider distance or overlap limits. It is excluded from the replay.",
  reserved:
    "An identifier is already present in both main-track inventories. This case requires review.",
  no_reports: "A nearby track has no eligible wind or pressure report in the comparison.",
};
let idCases: RecordRow[] = [],
  idEdges: RecordRow[] = [],
  idReplay: RecordRow[] = [],
  idVisible: RecordRow[] = [],
  idPos = 0;
const idHome = "2018141N08059";
async function setupIdentity() {
  const bytes = Uint8Array.from(atob(window.IDENTITIES), (c) => c.charCodeAt(0));
  const text = await new Response(
    new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
  ).text();
  let nature: RecordRow[];
  [idEdges, idCases, idReplay, nature] = text.split("\n\n").map(readTable);
  const renderMatrix = () => {
    const rs = nature.filter((r) => r.cohort === field("iGroup").value);
    const labels: RecordRow = {
      DS: "Disturbance",
      TS: "Tropical",
      ET: "Extratropical",
      SS: "Subtropical",
      NR: "Not reported",
      MX: "Mixed",
    };
    textAt(
      "iTypes",
      fmt(
        revSum(
          rs.filter((x) => x.old_label !== x.new_label),
          "clocks",
        ),
      ) +
        " of " +
        fmt(revSum(rs, "clocks")) +
        " shared times have a different storm type code.",
    );
    $("iMatrix").innerHTML = Object.keys(labels)
      .map(
        (a) =>
          "<tr><td>" +
          labels[a] +
          " · " +
          a +
          "</td>" +
          Object.keys(labels)
            .map((b) => {
              const n = revSum(
                rs.filter((t) => t.old_label === a && t.new_label === b),
                "clocks",
              );
              return (
                '<td data-css="background:var(' +
                (a === b ? "--pale" : n ? "--soft" : "--bg") +
                ')">' +
                fmt(n) +
                "</td>"
              );
            })
            .join("") +
          "</tr>",
      )
      .join("");
  };
  $("iGroup").onchange = renderMatrix;
  renderMatrix();
  $("iClass").replaceChildren(
    new Option("All evidence categories", ""),
    ...Object.entries(idLabels).map(
      ([v, k]) => new Option(k + " (" + idCases.filter((r) => r.status === v).length + ")", v),
    ),
  );
  $("iBasin").innerHTML = '<option value="">All basins</option>' + options;
  for (const k of ["iClass", "iBasin"]) $(k).onchange = () => filterCases("");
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
  const conservative = coded.filter(
    (r) => r.grade === "strict" && !roles.has(r.old_sid) && !roles.has(r.new_sid),
  );
  const groups: [string, RecordRow[]][] = [
    ["Original IDs", []],
    ["Conservative", conservative],
    ["Track + ATCF code", coded],
    ["All one-to-one candidates", idReplay],
  ];
  $("iScenarios").innerHTML = groups
    .map(([title, rs]) => {
      const matches = revSum(rs, "matched"),
        changes = revSum(rs, "changed");
      return `<tr><td>${title}</td><td>${new Set(rs.map((r) => r.old_sid)).size}</td><td>${fmt(matches)}</td><td>${fmt(changes)}</td><td>${((100 * (1474 + changes)) / (665148 + matches)).toFixed(3)}%</td></tr>`;
    })
    .join("");
}
function identityRoute(p: URLSearchParams) {
  for (const k of ["iClass", "iFind", "iBasin"]) field(k).value = "";
  filterCases(p.get("sid") || idHome);
}
function filterCases(id: string) {
  const q = field("iFind").value.trim().toUpperCase(),
    group = field("iClass").value,
    basin = field("iBasin").value;
  idVisible = idCases.filter(
    (r) =>
      (!basin || r.basins.split("|").includes(basin)) &&
      (!group || r.status === group) &&
      (!q ||
        (r.name + " " + r.sid).includes(q) ||
        idEdges.some(
          (e) =>
            (e.old_sid === r.sid || e.new_sid === r.sid) &&
            [e.old_sid, e.new_sid, e.old_name, e.new_name].join(" ").includes(q),
        )),
  );
  idVisible.sort((a, b) => +b.season - +a.season || a.sid.localeCompare(b.sid));
  idPos = Math.max(
    0,
    idVisible.findIndex((r) => r.sid === id),
  );
  drawIdentity();
}
function drawIdentity() {
  const c = idVisible[idPos],
    page = Math.floor(idPos / 6) * 6;
  $("iEmpty").hidden = !!c;
  $("iCase").hidden = !c;
  $("iList").replaceChildren(
    ...idVisible.slice(page, page + 6).map((r, j) => {
      const b = document.createElement("button");
      b.setAttribute("aria-pressed", String(r === c));
      b.innerHTML = `<b>${html(r.name || "UNNAMED")} · ${r.season}</b><small>${r.basins} · ${idLabels[r.status]} · ${r.side}</small>`;
      b.onclick = () => {
        idPos = page + j;
        drawIdentity();
      };
      return b;
    }),
  );
  textAt(
    "iPages",
    c ? `${page + 1}–${Math.min(page + 6, idVisible.length)} of ${idVisible.length}` : "0 cases",
  );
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
  if (!c) return;
  textAt("iMeta", idLabels[c.status] + " · " + c.basins + " · " + c.season);
  textAt("iTitle", (c.name || "UNNAMED") + " · " + c.sid);
  textAt(
    "iWhy",
    idNotes[c.status] +
      (c.other_role ? " The other edition lists this ID as " + c.other_role + "." : ""),
  );
  textAt("iCopy", "Copy link");
  $("iCopy").onclick = async () => {
    const u = location.href.split("#")[0] + "#identity?sid=" + c.sid;
    history.replaceState(null, "", u);
    try {
      await navigator.clipboard.writeText(u);
      textAt("iCopy", "Link copied");
    } catch {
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
      .map(
        (r) =>
          `<div class="iPair"><span>${html(r.old_name || "UNNAMED")}<small>${r.old_sid}</small></span><span>${html(r.new_name || "UNNAMED")}<small>${r.new_sid}</small></span></div>`,
      )
      .join("");
  $("iRows").innerHTML = linked
    .map(
      (r) =>
        `<tr><td>${r.old_sid}</td><td>${r.new_sid}</td><td>${r.common}</td><td>${(+r.median_km).toFixed(2)}</td><td>${(+r.p90_km).toFixed(2)}</td><td>${r.atcf}</td><td>${r.nature_changes}</td></tr>`,
    )
    .join("");
  const ts = (s: string) => Date.parse(s.replace(" ", "T") + "Z"),
    start = Math.min(...linked.map((r) => ts(r.first))),
    end = Math.max(...linked.map((r) => ts(r.last)));
  const pos = (v: string) => (100 * (ts(v) - start)) / Math.max(1, end - start);
  $("iClock").innerHTML = linked
    .map(
      (r) =>
        `<div class="iTime"><div class="row"><b>${r.common} shared times · ${(+r.median_km).toFixed(1)} km median</b><span>${r.first.slice(0, 10)} – ${r.last.slice(0, 10)}</span></div><div><i data-css="left:${pos(r.first)}%;width:${pos(r.last) - pos(r.first)}%;background:var(--${r.old_sid === r.new_sid ? "gold" : "blue"})"></i></div></div>`,
    )
    .join("");
  textAt(
    "iHint",
    linked.length
      ? "Bars follow the rows above from first to last shared UTC, including any gaps. Blue marks different IDs and amber marks retained IDs."
      : "",
  );
  $("iNumbers").innerHTML =
    `<div>${c.side === "earlier" ? "Earlier" : "Later"} ID · wind values<b>${c.wind}</b></div><div>Pressure values<b>${c.pressure}</b></div>`;
  const pairs = idReplay.filter((r) => r.old_sid === c.sid || r.new_sid === c.sid);
  textAt(
    "iReplay",
    pairs.length
      ? `If we link these IDs, ${revSum(pairs, "matched")} additional values can be compared. Of these, ${revSum(pairs, "changed")} differ between editions. The comparison holds season, basin, UTC, reporting source and field fixed.`
      : "No additional observations from this case enter the replay.",
  );
}
