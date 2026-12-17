interface Window {
  RESEARCH: Record<string, RecordRow[]>;
}
const evidence = window.RESEARCH;
const vID = (r: RecordRow) => r.basin + "_" + r.pair;
const vLabel = (r: RecordRow) => r.basin + " · " + aPairName(r.pair);
const vFmt = (n: string) => (+n).toFixed(2).replace("-", "−");
function validationRoute(p: URLSearchParams) {
  const pick = (id: string, key: string, def: string) => {
    const s = $(id) as HTMLSelectElement;
    s.value = p.get(key) || def;
    if (s.selectedIndex < 0) s.value = def;
  };
  pick("vBasin", "basin", "all");
  pick("vBlock", "block", "3");
  const flags = evidence.source_exceptions;
  const storms = [...new Set(flags.map((r) => r.sid))];
  $("vStorm").replaceChildren(...storms.map((s) => new Option(s, s)));
  pick("vStorm", "storm", storms[0]);
  function trace() {
    textAt("vShare", "Copy link");
    const rows = flags.filter((r) => r.sid === field("vStorm").value);
    textAt(
      "vTrace",
      rows.length +
        " unmatched Tokyo records in this comparison. Offsets show where the same fields appear in the JMA file relative to the archived UTC.",
    );
    $("vRows").innerHTML = rows
      .map((r) => {
        const q = evidence.prior_trace.find((x) => x.utc === r.utc && x.sid === r.sid);
        return `<tr><td>${r.utc}</td><td>${r.single_offset_hours ? plus(+r.single_offset_hours) + " h" : "No unique hit"}</td><td>${q?.prior_identical === "1" ? "Yes" : "Unconfirmed"}</td></tr>`;
      })
      .join("");
  }
  trace();
  $("vStorm").onchange = trace;
  $("vFlagged").onclick = () => revDownload("stormledger-source-exceptions", flags);
  $("vReview").onclick = () => revDownload("stormledger-source-agreement", evidence.source_agreement);
  $("vCases").onclick = () => revDownload("stormledger-tokyo-hko", evidence.case_sensitivity);
  $("vScreen").onclick = () => revDownload("stormledger-pair-screen", evidence.pair_screen);
  const namesCase: Record<string, string> = {
    mean_km: "All eligible times",
    synoptic_km: "00, 06, 12, 18 UTC",
    capped_km: "Cap at 100 km",
    exact_km: "Exact source matches",
    clean_storm_km: "Exclude flagged storms",
  };
  $("vChecks").innerHTML = evidence.case_sensitivity
    .map(
      (r) =>
        `<tr><td>${namesCase[r.measure]}</td>${["early", "middle", "late", "delta"].map((k) => "<td>" + vFmt(r[k]) + "</td>").join("")}</tr>`,
    )
    .join("");
  const metrics = (rows: string[][]) => rows.map(([n, t]) => `<div><strong>${n}</strong>${t}</div>`).join("");
  const sample = evidence.source_agreement.filter((r) => r.scope === "case");
  $("vCounts").innerHTML = metrics([
    [fmt(revSum(sample, "archive")), "Tokyo records checked"],
    [fmt(revSum(sample, "full_match")), "Exact matches"],
    [fmt(flags.length), "Unmatched"],
    [fmt(flags.filter((r) => Math.abs(+r.single_offset_hours) === 6).length), "Same fields at ±6 h"],
  ]);
  const strata = evidence.composition[1];
  $("vMix").innerHTML = metrics([
    [strata.strata, "Grade × latitude groups"],
    [vFmt(strata.delta) + " km", "Supported change"],
    [vFmt(strata.within) + " km", "Within groups"],
    ["+" + vFmt(strata.mix) + " km", "Changing shares"],
  ]);
  function plot(pref: string) {
    const basin = field("vBasin").value,
      block = field("vBlock").value;
    const rows = evidence.pair_sensitivity
      .filter((r) => basin === "all" || r.basin === basin)
      .sort((a, b) => +a.delta - +b.delta);
    $("vSave").onclick = () => revDownload("stormledger-comparisons-" + basin, rows);
    $("vPair").replaceChildren(...rows.map((r) => new Option(vLabel(r), vID(r))));
    const x = (n: string) => ((70 + +n) / 70) * 100;
    $("vPlot").innerHTML =
      `<div class="vAxis"><span>Pair by basin</span><div>${[-70, -50, -30, -10, 0].map((n) => `<small data-css="left:${x(String(n))}%">${n}</small>`).join("")}</div><span>km</span></div>` +
      rows
        .map(
          (r) =>
            `<button type="button" class="vLine" data-group="${vID(r)}"><span>${vLabel(r)}</span><div><i data-css="left:${x(r["low" + block])}%;width:${x(r["high" + block]) - x(r["low" + block])}%"></i><b data-css="left:${x(r.delta)}%"></b><em data-css="left:${x(r.capped)}%"></em></div><span>${vFmt(r.delta)}</span></button>`,
        )
        .join("");
    function focusPair(id: string) {
      textAt("vShare", "Copy link");
      const r = rows.find((r) => vID(r) === id) || rows.find((r) => vID(r) === "WP_TOKYO~HKO") || rows[0],
        sid = vID(r);
      field("vPair").value = sid;
      document
        .querySelectorAll<HTMLElement>(".vLine")
        .forEach((el) => el.setAttribute("aria-pressed", String(el.dataset.group === sid)));
      const counts = evidence.pair_screen.find((q) => vID(q) === sid)!;
      $("vOut").innerHTML =
        `<p>${names[r.basin]}</p><strong>${vFmt(r.delta)} km</strong><p>Central 95% range · ${block} season${block === "1" ? "" : "s"}<br>${vFmt(r["low" + block])} to ${vFmt(r["high" + block])} km</p>
 <table><thead><tr><th>Seasons</th><th>Storms</th><th>km</th></tr></thead><tbody>${["early", "middle", "late"].map((k, i) => `<tr><td>${aSeasons[i]}</td><td>${counts["n_" + k]}</td><td>${vFmt(r[k])}</td></tr>`).join("")}</tbody></table>
 <p>100 km cap <b>${vFmt(r.capped)} km</b><br>Six-hourly times <b>${vFmt(r.synoptic)} km</b></p>
 <p>Omitting one endpoint season at a time gives ${vFmt(r.omit_min)} to ${vFmt(r.omit_max)} km.</p>`;
      $("vAtlas").setAttribute(
        "href",
        "#atlas?metric=position&period=change&pair=" + encodeURIComponent(r.pair),
      );
    }
    focusPair(pref);
    $("vPair").onchange = () => focusPair(field("vPair").value);
    $("vPlot")
      .querySelectorAll<HTMLElement>(".vLine")
      .forEach((el) => (el.onclick = () => focusPair(el.dataset.group!)));
  }
  plot(p.get("group") || "WP_TOKYO~HKO");
  for (const key of ["vBasin", "vBlock"]) $(key).onchange = () => plot(field("vPair").value);
  $("vShare").onclick = async () => {
    const link =
      location.href.split("#")[0] +
      "#validation?" +
      new URLSearchParams({
        group: field("vPair").value,
        basin: field("vBasin").value,
        block: field("vBlock").value,
        storm: field("vStorm").value,
      });
    history.replaceState(null, "", link);
    try {
      await navigator.clipboard.writeText(link);
      textAt("vShare", "Link copied");
    } catch {
      textAt("vShare", "Copy address bar");
    }
  };
}
