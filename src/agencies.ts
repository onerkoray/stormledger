interface Window {
  AGENCIES: Record<string, RecordRow[]>;
}
const sourceNames: Record<string, string> = {
  HKO: "Hong Kong Observatory",
  REU: "La Réunion",
  ATL: "NHC · Atlantic",
  PAC: "NHC · Pacific",
};
const sourceNote: Record<string, string> = {
  HKO: "Post-analysis CSVs and the HKO channel, grouped by UTC. The annual files start in 1985. Records are assigned to their actual calendar year.",
  REU: "Météo-France and the REUNION channel, grouped by UTC. Some native coordinates have hundredths of a degree. IBTrACS stores tenths in this extract.",
  ATL: "Atlantic HURDAT2 and the hurdat_atl channel. Matching uses ATCF code and exact UTC, including fixes between standard hours. This checks two publications of one source.",
  PAC: "Northeast and North Central Pacific HURDAT2 and hurdat_epa. Matching uses ATCF code and UTC. The separate cphc channel is outside this comparison.",
};
function sourcesRoute(p: URLSearchParams) {
  const { agency_totals: totals, agency_annual: annual, dual_windows: windows } = window.AGENCIES;
  const pick = (id: string, key: string, def: string) => {
    const n = $(id) as HTMLSelectElement;
    n.value = p.get(key) || def;
    if (n.selectedIndex < 0) n.value = def;
  };
  pick("sMode", "mode", "exact");
  pick("sWindows", "windows", "aligned");
  let feed = Object.hasOwn(sourceNames, p.get("feed") || "") ? p.get("feed")! : "HKO";
  const reset = () => textAt("sLink", "Copy link");
  const percent = (a: number, b: number) => (b ? ((100 * a) / b).toFixed(2) + "%" : "—");
  const nums = (r: RecordRow, keys: string[]) => keys.map((k) => "<td>" + fmt(+r[k]) + "</td>").join("");
  $("sCompare").innerHTML = totals
    .map(
      (r) =>
        `<tr><td>${sourceNames[r.feed]}</td>${nums(r, ["native_only", "archive_only", "shared", "exact", "different", "tenth_exact"])}</tr>`,
    )
    .join("");
  $("sAll").onclick = () => revDownload("stormledger-agency-totals", totals);
  function pane(pref: string) {
    reset();
    const rows = annual.filter((r) => r.feed === feed),
      all = totals.find((r) => r.feed === feed)!;
    const mode = field("sMode").value,
      denom = mode === "complete_exact" ? "comparable" : "shared";
    const tabBtns = totals.map((r) => {
      const b = document.createElement("button");
      b.innerHTML = `${sourceNames[r.feed]}<small>${r.start}–${r.end}</small>`;
      b.dataset.feed = r.feed;
      b.setAttribute("aria-pressed", String(feed === r.feed));
      b.onclick = () => {
        feed = r.feed;
        pane("");
        document.querySelector<HTMLElement>('#sTabs [aria-pressed="true"]')?.focus({ preventScroll: true });
      };
      return b;
    });
    $("sTabs").replaceChildren(...tabBtns);
    $("sCSV").onclick = () => revDownload("stormledger-" + feed.toLowerCase() + "-annual", rows);
    textAt("sTitle", sourceNames[feed] + " · " + all.start + "–" + all.end);
    textAt("sMethod", sourceNote[feed]);
    textAt(
      "sHint",
      (
        {
          exact:
            "All fields require the same position, pressure and wind codes, including shared missing codes.",
          tenth_exact:
            "Sensitivity only. Both locations are rounded to a tenth of a degree. Wind and pressure codes are unchanged.",
          same_position: "Only coordinates are compared within each shared slot.",
          complete_exact:
            "The denominator is restricted to slots with pressure and wind present in both publications.",
        } as Record<string, string>
      )[mode],
    );
    $("sTotals").innerHTML = [
      [fmt(+all[mode]), "Matches"],
      [fmt(+all[denom]), "Shared slots"],
      [percent(+all[mode], +all[denom]), "Agreement"],
    ]
      .map(([v, k]) => `<div><strong>${v}</strong>${k}</div>`)
      .join("");
    const year = $("sYear") as HTMLSelectElement;
    year.replaceChildren(...rows.map((r) => new Option(r.year, r.year)));
    $("sPlot").innerHTML = rows
      .map((r, i) => {
        const share = percent(+r[mode], +r[denom]);
        return `<button data-year="${r.year}" title="${r.year} · ${share}" aria-label="${r.year} · ${share}" class="${+r[denom] ? "" : "noData"}"><i data-css="height:${+r[denom] ? share : "0%"}"></i>${i === 0 || i === rows.length - 1 || (i % 10 === 0 && i < rows.length - 4) ? "<small>" + r.year + "</small>" : ""}</button>`;
      })
      .join("");
    function inspect(y: string) {
      reset();
      const r = rows.find((r) => r.year === y) || rows.at(-1)!;
      year.value = r.year;
      $("sPlot")
        .querySelectorAll<HTMLElement>("button")
        .forEach((el) => el.setAttribute("aria-pressed", String(el.dataset.year === r.year)));
      $("sInspect").innerHTML =
        `<strong>${percent(+r[mode], +r[denom])}</strong><p>${fmt(+r[mode])} of ${fmt(+r[denom])} slots · ${($("sMode") as HTMLSelectElement).selectedOptions[0].text}</p><table><tbody>${[
          ["Agency rows", "native"],
          ["IBTrACS rows", "archive"],
          ["Agency only", "native_only"],
          ["IBTrACS only", "archive_only"],
          ["All shared slots", "shared"],
          ["All fields equal", "exact"],
          ["At 0.1°", "tenth_exact"],
        ]
          .map(([title, key]) => "<tr><td>" + title + "</td><td>" + fmt(+r[key]) + "</td></tr>")
          .join("")}</tbody></table>
 <p>${fmt(+r.single)} slots have one record on each side. Of these, ${fmt(+r.single_location_diff)} differ in position.</p>`;
    }
    year.onchange = () => inspect(year.value);
    $("sPlot")
      .querySelectorAll<HTMLElement>("button")
      .forEach((el) => (el.onclick = () => inspect(el.dataset.year!)));
    inspect(pref);
  }
  function dual() {
    reset();
    const equal = field("sWindows").value === "equal",
      rs = equal ? windows.slice(3) : windows.slice(0, 3);
    $("sWindowsBody").innerHTML = rs
      .map(
        (r) =>
          `<tr><td>${r.start}–${r.end}</td>${nums(r, ["clocks", "both"])}<td>${r.kept_storms} / ${r.storms}</td><td>${vFmt(r.raw_km)}</td><td>${vFmt(r.kept_km)}</td></tr>`,
      )
      .join("");
    textAt("sDelta", "Screened change · " + vFmt(String(+rs[2].kept_km - +rs[0].kept_km)) + " km");
    textAt(
      "sCaution",
      (equal
        ? "Three equal-length windows omit 1985."
        : "The first window begins in 1985 and is five seasons shorter than the others.") +
        " Changes compare the last and first storm-weighted means. They measure agreement, not accuracy.",
    );
    $("sDual").onclick = () => revDownload("stormledger-dual-" + field("sWindows").value, rs);
  }
  pane(p.get("year") || "");
  dual();
  $("sMode").onchange = () => pane(field("sYear").value);
  $("sWindows").onchange = dual;
  $("sLink").onclick = async () => {
    const link =
      location.href.split("#")[0] +
      "#sources?" +
      new URLSearchParams({
        feed,
        year: field("sYear").value,
        mode: field("sMode").value,
        windows: field("sWindows").value,
      });
    history.replaceState(null, "", link);
    try {
      await navigator.clipboard.writeText(link);
      textAt("sLink", "Link copied");
    } catch {
      textAt("sLink", "Copy address bar");
    }
  };
}
