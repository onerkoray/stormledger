"""Replay derived study results offline or run the full, source-locked audit."""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb
from check_sources import verify
from source import fetch, root, sha
from validation import extract, replay

DATA = root / "data"
SETS = {
    "METHODS": "pairs estimates coverage overlap",
    "WIND": "wind_scope wind_ranks wind_estimates",
    "TRENDS": "trend_annual trend_starts trend_fits",
    "REVISIONS": "revision_events revision_panel revision_support",
    "IDENTITY": "identity_cases identity_checks identity_edges identity_geometry identity_nature identity_replay identity_tracks",
    "ATLAS": "atlas atlas_seasons atlas_contrast",
    "AGENCIES": "agency_annual agency_totals dual_annual dual_windows",
    "REUNION": "reunion_subsets reunion_patterns reunion_sensitivity reunion_results reunion_windows",
    "REGIMES": "regime_annual regime_hko regime_radii regime_windows regime_history",
    "BREAKS": "break_annual break_profile break_tests break_summary break_native break_support",
    "RELIABILITY": "reliability_editions reliability_flags reliability_scope reliability_native reliability_annual reliability_periods",
    "VALIDATION": "clock_reference case_coverage case_sensitivity case_strata composition pair_screen pair_sensitivity prior_trace source_agreement source_exceptions storm_checks stratum_screen",
}


def catalogue():
    tables = []
    for protocol, items in SETS.items():
        for name in items.split():
            csvpath = DATA / (name + ".csv")
            source = ["source.json"]
            if protocol == "RELIABILITY":
                source = {
                    "editions": ["editions.json"],
                    "flags": ["editions.json"],
                    "scope": ["editions.json", "source.json"],
                    "native": ["source.json", "agency_sources.json", "jma.json"],
                    "annual": [
                        "regime_annual.csv",
                        "regime_radii.csv",
                        "reliability_editions.csv",
                        "reliability_flags.csv",
                        "reliability_scope.csv",
                        "reliability_native.csv",
                    ],
                    "periods": [
                        "reliability_annual.csv",
                        "regime_events.json",
                        "break_summary.csv",
                        "break_tests.csv",
                    ],
                }[name.removeprefix("reliability_")]
            if protocol == "BREAKS":
                source.append("regime_annual.csv")
                if name == "break_summary":
                    source.append("regime_events.json")
                if name == "break_native":
                    source = [
                        "source.json",
                        "agency_sources.json",
                        "regime_hko.csv",
                        "regime_radii.csv",
                    ]
            if protocol == "REGIMES":
                source.append("regime_events.json")
                if name in ("regime_hko", "regime_radii", "regime_history"):
                    source.append("agency_sources.json")
            if protocol in ("AGENCIES", "REUNION"):
                source.append("agency_sources.json")
                if name.startswith("dual_"):
                    source.append("jma.json")
            if protocol in ("IDENTITY", "REVISIONS"):
                source = ["editions.json"]
            if name.startswith(("source_", "case_")) or name in (
                "prior_trace",
                "clock_reference",
                "storm_checks",
                "composition",
                "stratum_screen",
            ):
                source.append("jma.json")
            if name == "prior_trace":
                source.append("editions.json")
            with csvpath.open() as f:
                reader = csv.reader(f)
                cols = next(reader)
                count = 0
                for row in reader:
                    if len(row) != len(cols):
                        raise ValueError(csvpath)
                    count += 1
            record = {
                "name": name,
                "file": csvpath.name,
                "sha256": sha(csvpath),
                "rows": count,
                "fields": cols,
                "protocol": "../docs/" + protocol + ".md",
                "inputs": source,
            }
            pq = csvpath.with_suffix(".parquet")
            if pq.exists():
                record.update(parquet=pq.name, parquet_sha256=sha(pq))
            tables.append(record)
    if {r["file"] for r in tables} != {f.name for f in DATA.glob("*.csv")}:
        raise ValueError("unregistered data table")
    return {
        "project": "StormLedger",
        "version": "0.12.0",
        "rights": "../docs/RIGHTS.md",
        "encoding": "UTF-8",
        "missing": "Empty fields indicate missing, withheld or inapplicable values. Preserve literal NA basin labels.",
        "tables": tables,
    }


def check_outputs(d, names):
    for file in names:
        expected = (
            root / "public/assets" / file if file.endswith(".js") else DATA / file
        )
        if (d / file).read_bytes() != expected.read_bytes():
            raise ValueError("replay mismatch " + file)


def check_storms(pairs, d):
    with duckdb.connect(config={"threads": "2"}) as db:
        db.read_csv(str(pairs)).create("matches")
        db.read_csv(str(d / "source_exceptions.csv")).create("exceptions")
        db.read_csv(str(d / "storm_checks.csv")).create("published")
        rows = db.execute("""with base as (
        select m.*, "left"||'~'||"right" as pair,
        case when basin='WP' and "left"='TOKYO' and "right"='HKO' then e.sid is null end ok
        from matches m left join exceptions e using(sid,utc)),
        calc as (select basin,pair,season,sid,count(*) as clocks,avg(position) as a,
        avg(least(position,100)) as b,
        count(*) filter(hour(utc)%6=0 and minute(utc)=0 and second(utc)=0) as ns,
        avg(position) filter(hour(utc)%6=0 and minute(utc)=0 and second(utc)=0) as c,
        sum(ok::int) as nx,avg(position) filter(ok) as x from base group by all)
        select * from calc full join published using(basin,pair,season,sid,clocks)
        where a is null or mean_km is null or abs(a-mean_km)>0.000000501
        or abs(b-capped_km)>0.000000501 or ns!=synoptic_clocks or nx is distinct from exact_clocks
        or abs(coalesce(c,-1)-coalesce(synoptic_km,-1))>0.000000501
        or abs(coalesce(x,-1)-coalesce(exact_km,-1))>0.000000501""").fetchall()
        if rows:
            raise ValueError(("storm audit", rows[:2]))
        print("PASS independent DuckDB aggregation of every storm summary")


def run(rawdir):
    if json.loads((DATA / "catalogue.json").read_text()) != catalogue():
        raise ValueError("catalogue mismatch")
    with tempfile.TemporaryDirectory() as t:
        out = Path(t)
        if rawdir:
            rawdir = rawdir.resolve()
            ib = rawdir / "ibtracs.csv"
            fetch(ib)
            pairs = out / "pairs_local.csv"
            subprocess.run(
                [
                    "cargo",
                    "run",
                    "--release",
                    "--locked",
                    "--offline",
                    "--",
                    "atlas",
                    str(ib),
                    str(pairs),
                ],
                cwd=root,
                check=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(root / "scripts/atlas_audit.py"),
                    str(ib),
                    str(pairs),
                ],
                check=True,
            )
            jma = rawdir / "jma.zip"
            extract(ib, jma, pairs, out)
            verify(ib, jma, rawdir / "r00.csv", out)
            check_storms(pairs, out)
            replay(out, out)
            check_outputs(out, [n + ".csv" for n in SETS["VALIDATION"].split()])
        else:
            replay(DATA, out)
            check_outputs(
                out,
                [
                    "pair_screen.csv",
                    "pair_sensitivity.csv",
                    "composition.csv",
                    "stratum_screen.csv",
                    "case_sensitivity.csv",
                ],
            )
        check_outputs(out, ["validation.js"])
    print(
        "PASS catalogue, validation tables and browser payload",
        "from source" if rawdir else "offline",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources", type=Path, help="private cache for a full online replay"
    )
    args = parser.parse_args()
    run(args.sources)
