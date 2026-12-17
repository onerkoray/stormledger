"""Study 12. Rebuild the observatory from annual sufficient statistics."""

import argparse
import json
import tempfile
from pathlib import Path

from agencies import read, write
from source import root

DATA = root / "data"
WINDOWS = [(1980, 2024), (1980, 1994), (1995, 2009), (2010, 2024), (1980, 2022)]
START = {"reu": 1987, "hko": 1985, "tokyo": 1980}
RADII = {"atl34", "pac34", "atlrmw", "pacrmw"}
BASE = ["editions", "flags", "scope", "native"]
KEYS = [
    "shared",
    "changed",
    "old_only",
    "new_only",
    "old_candidates",
    "new_candidates",
    "all_only",
    "subset_only",
    "scope_changed",
]
PAIRS = ["paired", "same", "unique_utc", "same_utc", "both", "positive_union"]


def check(ok, context):
    if not ok:
        raise ValueError(f"Invalid support or inconsistent totals at {context}")


def index(folder, name, keys):
    result = {}
    for row in read(folder, name):
        k, y = row.pop("series"), int(row.pop("year"))
        key = (k, y)
        if "edition" in row:
            key += (row.pop("edition"),)
        check(key not in result and key in keys, (name, key))
        r = {
            field: int(v)
            for field, v in row.items()
            if field not in ("sum_means", "total") or name != "regime_annual"
        }
        check(all(v >= 0 or field == "signed" for field, v in r.items()), key)
        result[key] = r
    return result


def pct(a, b):
    return f"{100 * a / b:.4f}" if b else ""


def longest(values):
    best = run = 0
    for v in values:
        run = run + 1 if v else 0
        best = max(run, best)
    return best


def annual(data, inputs, labels):
    years = [(k, y) for k in labels for y in range(1980, 2025)]
    horizon = {p for p in years if p[1] <= 2022}
    sources = {(k, y) for k, y in years if y >= START.get(k, 9999)}
    radii = {(k, y) for k, y in years if k in RADII}
    curr = index(data, "regime_annual", set(years))
    radius = index(data, "regime_radii", radii)
    direct = index(inputs, "reliability_native", sources)
    check(
        set(curr) == set(years) and set(radius) == radii and set(direct) == sources,
        "dense panel",
    )
    ed = index(inputs, "reliability_editions", horizon)
    scope = index(inputs, "reliability_scope", horizon)
    flags = index(
        inputs,
        "reliability_flags",
        {(*p, v) for p in horizon for v in ("v04r00", "v04r01")},
    )
    for p in years:
        k, y = p
        n = curr[p]["reports"]
        s = curr[p]["storm_years"]
        check(s <= n and bool(s) == bool(n), p)
        a = {
            "series": k,
            "year": y,
            "reports": n,
            "storm_years": s,
            "observed": int(n > 0),
            "supported": int(s >= 5),
            "direct_window": int(p in sources | radii),
            "edition_window": int(p in horizon),
        }
        a.update(dict.fromkeys(KEYS + PAIRS, ""))
        if p in horizon:
            d = ed.get(
                p,
                dict.fromkeys(
                    [
                        "shared",
                        "changed",
                        "old_only",
                        "new_only",
                        "signed",
                        "absolute",
                        "old_sum",
                        "new_sum",
                    ],
                    0,
                ),
            )
            m, c = d["shared"], d["changed"]
            check(
                c <= m
                and abs(d["signed"]) <= d["absolute"]
                and c <= d["absolute"]
                and bool(c) == bool(d["absolute"]),
                p,
            )
            if k not in ("reu", "tokyo"):
                check(
                    d["absolute"] == c
                    and (c - d["signed"]) % 2 == 0
                    and d["old_sum"] <= m + d["old_only"]
                    and d["new_sum"] <= m + d["new_only"],
                    p,
                )
            a.update({field: d[field] for field in KEYS[:4]})
            for side, v in [("old", "v04r00"), ("new", "v04r01")]:
                f = flags.get((*p, v), {})
                t = f.get("total", 0)
                check(
                    sum(f.values()) == 2 * t
                    and f.get("original", 0) == m + d[side + "_only"],
                    (p, side),
                )
                a[side + "_candidates"] = t
            sc = scope.get(
                p, dict.fromkeys(["shared", "changed", "all_only", "subset_only"], 0)
            )
            check(
                sc["shared"] + sc["all_only"] == m + d["new_only"]
                and sc["shared"] + sc["subset_only"] == n
                and sc["changed"] <= sc["shared"],
                p,
            )
            a.update(
                all_only=sc["all_only"],
                subset_only=sc["subset_only"],
                scope_changed=sc["changed"],
            )
        if p in direct:
            r = direct[p]
            check(
                r["same"] <= r["paired"] <= r["unique_utc"] <= n
                and 0 <= r["same_utc"] - r["same"] <= r["unique_utc"] - r["paired"]
                and abs(r["signed"]) <= r["absolute"]
                and r["paired"] - r["same"] <= r["absolute"],
                p,
            )
            a.update({f: r[f] for f in PAIRS[:4]})
        if p in radius:
            r = radius[p]
            check(sum(r.values()) == 2 * r["paired"] and r["paired"] <= n, p)
            a.update(
                paired=r["paired"],
                same=r["both"] + r["neither"],
                both=r["both"],
                positive_union=r["paired"] - r["neither"],
            )
        yield a


def period(rows, e, b, tests):
    a = {
        "series": e["series"],
        "start": rows[0]["year"],
        "end": rows[-1]["year"],
        "years": len(rows),
    }
    for field in list(rows[0])[2:]:
        nums = [r[field] for r in rows if r[field] != ""]
        a[field] = sum(nums) if nums else ""
    for key in ("supported", "observed"):
        a["longest_" + key] = longest(r[key] for r in rows)
    a["direct_reports"] = (
        sum(r["reports"] for r in rows if r["direct_window"])
        if a["direct_window"]
        else ""
    )
    a["paired_pct"] = pct(a["paired"], a["direct_reports"])
    a["same_pct"] = pct(a["same"], a["paired"])
    a["utc_pct"] = pct(a["same_utc"], a["unique_utc"])
    a["positive_pct"] = pct(a["both"], a["positive_union"])
    a["changed_pct"] = pct(a["changed"], a["shared"])
    a["union"] = (
        a["shared"] + a["old_only"] + a["new_only"] if a["edition_window"] else ""
    )
    a["overlap_pct"] = pct(a["shared"], a["union"])
    a.update(
        anchor_start=e["start"],
        anchor_end=e["end"],
        anchor_inside=int(a["start"] <= e["end"] and a["end"] >= e["start"]),
        full_split=b["split"],
        full_maxima=b["maxima"],
    )
    for size in ("3", "5"):
        a["full_holm_" + size] = tests[e["series"], size]
    return a


def replay(data, out, inputs=None):
    events = json.loads((data / "regime_events.json").read_text(encoding="utf-8"))
    allrows = list(annual(data, inputs or data, [r["series"] for r in events]))
    breaks = {r["series"]: r for r in read(data, "break_summary")}
    tests = {
        (r["series"], r["block"]): r["holm"]
        for r in read(data, "break_tests")
        if r["weight"] == "storm" and r["fixed_end"] == "head"
    }
    periods = []
    for lo, hi in WINDOWS:
        for e in events:
            k = e["series"]
            records = [r for r in allrows if r["series"] == k and lo <= r["year"] <= hi]
            periods.append(period(records, e, breaks[k], tests))
    payload = {}
    for suffix, rows in [("annual", allrows), ("periods", periods)]:
        name = "reliability_" + suffix
        write(out, name, " ".join(rows[0]), (r.values() for r in rows))
        payload[suffix] = read(out, name)
    (out / "reliability.js").write_bytes(
        (
            "window.RELIABILITY=" + json.dumps(payload, separators=(",", ":")) + ";\n"
        ).encode()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources", type=Path, help="Private directory for checksum-locked sources"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)
        names = ["annual", "periods"]
        if args.sources:
            from reliability_audit import build

            build(args.sources.resolve(), out)
            names += BASE
        replay(DATA, out, out if args.sources else DATA)
        for suffix in names:
            name = f"reliability_{suffix}.csv"
            check((DATA / name).read_bytes() == (out / name).read_bytes(), name)
        check(
            (root / "public/assets/reliability.js").read_bytes()
            == (out / "reliability.js").read_bytes(),
            "browser data",
        )
    print("PASS annual identities, 11 series, five windows and browser payload")


if __name__ == "__main__":
    main()
