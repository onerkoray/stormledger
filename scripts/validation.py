"""Build sufficient statistics, then replay the validation study without raw observations."""

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from provenance import audit, locked_jma

WINDOWS = (1980, 1995, 2010)


def start(year):
    return 1980 + 15 * ((int(year) - 1980) // 15)


def write(folder, name, header, rows):
    with (folder / (name + ".csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def read(folder, name):
    with (folder / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def mean(x):
    return sum(x) / len(x)


def fmt(x):
    return f"{x:.6f}"


def timeshift(r, native):
    t = datetime.fromisoformat(r[0])
    return [
        h
        for h in (-12, -9, -6, -3, 3, 6, 9, 12)
        if ((t + timedelta(hours=h)).isoformat(" "), *r[1:]) in native
    ]


def extract(ib, jma, pairs, out):
    records = audit(ib, jma, out)
    original = locked_jma(jma)
    native = set(original)
    if len(original) != len(native) or len({r[0] for r in records}) != len(records):
        raise ValueError("tuple-level exclusions require unique records")
    case = {}
    flags = []
    offsets = defaultdict(Counter)
    access = defaultdict(Counter)
    for fields, sid, y, k, eligible, paired in records:
        if not eligible:
            continue
        utc, lat, _, grade, _, _ = fields
        w = start(y)
        access[w, grade]["eligible"] += 1
        if paired:
            access[w, grade]["paired"] += 1
            exact = fields in native
            case[sid, utc] = (grade, 0 if lat < 200 else 20 if lat < 300 else 30, exact)
            shifts = timeshift(fields, native)
            v = offsets["matched" if exact else "unmatched"]
            v["total"] += 1
            v[
                "none" if not shifts else "single" if len(shifts) == 1 else "multiple"
            ] += 1
            if len(shifts) == 1 and abs(shifts[0]) == 6:
                v["unique_six"] += 1
            if not exact:
                flags.append(
                    [sid, utc, y, len(shifts), shifts[0] if len(shifts) == 1 else ""]
                )
            else:
                access[w, grade]["verified"] += 1
    write(
        out,
        "source_exceptions",
        "sid utc season alternate_hits single_offset_hours",
        sorted(flags),
    )
    write(
        out,
        "case_coverage",
        "start grade eligible paired verified",
        (
            [w, g, d["eligible"], d["paired"], d["verified"]]
            for (w, g), d in sorted(access.items())
        ),
    )
    write(
        out,
        "clock_reference",
        "status total none single multiple unique_six",
        (
            [k, v["total"], v["none"], v["single"], v["multiple"], v["unique_six"]]
            for k, v in sorted(offsets.items())
        ),
    )
    groups = defaultdict(list)
    with pairs.open() as f:
        for row in csv.DictReader(f):
            pair = row["left"] + "~" + row["right"]
            y, b, s, t = int(row["season"]), row["basin"], row["sid"], row["utc"]
            attrs = case.pop((s, t)) if b == "WP" and pair == "TOKYO~HKO" else None
            groups[b, pair, y, s].append(
                (
                    float(row["position"]),
                    t[11:] in ["00:00:00", "06:00:00", "12:00:00", "18:00:00"],
                    attrs,
                )
            )
    if case:
        raise ValueError("case clocks missing in Rust results")
    rows = []
    cells = defaultdict(lambda: [0, 0, 0, 0])
    for (b, p, y, s), values in sorted(groups.items()):
        full = [x for x, _, _ in values]
        syn = [x for x, ok, _ in values if ok]
        exact = [x for x, _, a in values if a and a[2]]
        rows.append(
            [
                b,
                p,
                y,
                s,
                len(full),
                fmt(mean(full)),
                fmt(mean([min(x, 100) for x in full])),
                len(syn),
                fmt(mean(syn)) if syn else "",
                len(exact) if values[0][2] else "",
                fmt(mean(exact)) if exact else "",
            ]
        )
        # Equal weight per storm. A storm contributes a fraction to each stratum it visits.
        seen = set()
        for x, _, a in values:
            if a:
                key = (y, a[0], a[1])
                v = cells[key]
                v[0] += int(key not in seen)
                v[1] += 1
                v[2] += 1 / len(values)
                v[3] += x / len(values)
                seen.add(key)
    write(
        out,
        "storm_checks",
        "basin pair season sid clocks mean_km capped_km synoptic_clocks synoptic_km exact_clocks exact_km",
        rows,
    )
    write(
        out,
        "case_strata",
        "season grade lat_band storms clocks mass distance_mass",
        (
            [*k, n, c, f"{a:.12f}", f"{d:.12f}"]
            for k, (n, c, a, d) in sorted(cells.items())
        ),
    )


def circular_indices(length, reps, seed):
    if 15 % length:
        raise ValueError("Block length must divide 15")
    rng = np.random.default_rng(seed)
    base = rng.integers(0, 15, size=(reps, 2, 15 // length, 1))
    return ((base + np.arange(length)) % 15).reshape(reps, 2, 15)


def resample(seasons, indices):
    totals = seasons[np.arange(2)[None, :, None], indices].sum(axis=2)
    valid = (totals[:, :, 0] > 0).all(axis=1)
    if not valid.any():
        return [0, "", ""]
    estimates = totals[valid, :, 1] / totals[valid, :, 0]
    gaps = estimates[:, 1] - estimates[:, 0]
    return [
        len(gaps),
        *map(fmt, np.quantile(gaps, [0.025, 0.975], method="inverted_cdf")),
    ]


def matrix(rows):
    a = np.zeros((2, 15, 2))
    for row in rows:
        year = int(row["season"])
        if start(year) == 1995:
            continue
        a[int(year >= 2010), year - start(year)] += [1, float(row["mean_km"])]
    return a


def family(source, dest):
    groups = defaultdict(list)
    cases = []
    for r in read(source, "storm_checks"):
        groups[r["basin"], r["pair"]].append(r)
    screens = []
    res = []
    blocks = {k: circular_indices(k, 20000, 73100 + k) for k in (1, 3, 5)}
    for (b, p), rows in sorted(groups.items()):
        windows = [[r for r in rows if start(r["season"]) == w] for w in WINDOWS]
        counts = [len(z) for z in windows]
        seasons = [len({r["season"] for r in z}) for z in windows]
        accepted = min(counts) >= 30 and min(seasons) >= 10
        screens.append([b, p, *counts, *seasons, int(accepted)])
        if not accepted:
            continue

        def estimates(field, windows=windows):
            return [mean([float(r[field]) for r in z if r[field]]) for z in windows]

        def delta(values):
            return values[-1] - values[0]

        level = estimates("mean_km")
        season = matrix(rows)
        omit = []
        for j in range(2):
            for i in range(15):
                removed = season.copy()
                removed[j, i] = 0
                v = removed.sum(axis=1)
                omit.append(v[1, 1] / v[1, 0] - v[0, 1] / v[0, 0])
        res.append(
            [
                b,
                p,
                *map(
                    fmt,
                    [
                        *level,
                        delta(level),
                        delta(estimates("capped_km")),
                        delta(estimates("synoptic_km")),
                        min(omit),
                        max(omit),
                    ],
                ),
                *[v for ids in blocks.values() for v in resample(season, ids)],
            ]
        )
        if (b, p) == ("WP", "TOKYO~HKO"):
            for r in rows:
                r["clean_storm_km"] = (
                    r["mean_km"] if r["exact_clocks"] == r["clocks"] else ""
                )
            for field in [
                "mean_km",
                "capped_km",
                "synoptic_km",
                "exact_km",
                "clean_storm_km",
            ]:
                vals = estimates(field)
                cases.append(
                    [
                        field,
                        *[sum(bool(r[field]) for r in z) for z in windows],
                        *map(fmt, [*vals, delta(vals)]),
                    ]
                )
    write(
        dest,
        "pair_screen",
        "basin pair n_early n_middle n_late years_early years_middle years_late included",
        screens,
    )
    write(
        dest,
        "pair_sensitivity",
        "basin pair early middle late delta capped synoptic omit_min omit_max valid1 low1 high1 valid3 low3 high3 valid5 low5 high5",
        res,
    )
    write(
        dest,
        "case_sensitivity",
        "measure n_early n_middle n_late early middle late delta",
        cases,
    )


def split_change(a, b):
    # Columns are storm mass and the distance-weighted mass.
    u = a[:, 0] / a[:, 0].sum()
    v = b[:, 0] / b[:, 0].sum()
    x = a[:, 1] / a[:, 0]
    y = b[:, 1] / b[:, 0]
    within = (u + v) * (y - x) / 2
    mix = (x + y) * (v - u) / 2
    return u, v, x, y, within, mix


def decompose(source, dest):
    cells = defaultdict(lambda: np.zeros((3, 15, 4)))
    for r in read(source, "case_strata"):
        y = int(r["season"])
        cells[int(r["grade"]), int(r["lat_band"])][
            WINDOWS.index(start(y)), y - start(y)
        ] = [float(r[k]) for k in ["storms", "clocks", "mass", "distance_mass"]]
    strata = []
    totals = defaultdict(list)
    for scheme in ["grade", "grade_lat"]:
        by = defaultdict(lambda: np.zeros((3, 15, 4)))
        for (g, l), v in cells.items():
            by[g, l if scheme == "grade_lat" else "all"] += v
        selected = []
        for (g, l), v in sorted(by.items()):
            # The grade-only screen uses the largest single-band SID count as a conservative lower bound.
            real = (
                v[:, :, 0]
                if scheme == "grade_lat"
                else np.maximum.reduce(
                    [x[:, :, 0] for (t, _), x in cells.items() if t == g]
                )
            )
            floor = int(real.sum(axis=1).min())
            years = int((real > 0).sum(axis=1).min())
            good = g in [2, 3, 4, 5] and floor >= 10 and years >= 5
            strata.append([scheme, g, l, floor, years, int(good)])
            if good:
                selected.append(v)
        panel = np.asarray(selected).sum(axis=2)[:, [0, 2], 2:]
        a, b = panel[:, 0], panel[:, 1]
        u, v, x, y, within, mix = split_change(a, b)
        early = u @ x
        late = v @ y
        if abs(late - early - within.sum() - mix.sum()) > 1e-8:
            raise ValueError("decomposition")
        totals[scheme] = [
            len(panel),
            *map(
                fmt,
                [
                    a[:, 0].sum(),
                    b[:, 0].sum(),
                    early,
                    late,
                    late - early,
                    within.sum(),
                    mix.sum(),
                ],
            ),
        ]
    write(
        dest,
        "stratum_screen",
        "scheme grade lat_band min_storm_lower_bound min_seasons included",
        strata,
    )
    write(
        dest,
        "composition",
        "scheme strata mass_early mass_late early late delta within mix",
        ([k, *v] for k, v in totals.items()),
    )


def replay(source, dest):
    family(source, dest)
    decompose(source, dest)
    payload = {
        name: read(
            dest
            if name
            in ("pair_sensitivity", "case_sensitivity", "composition", "pair_screen")
            else source,
            name,
        )
        for name in (
            "source_agreement",
            "case_coverage",
            "pair_sensitivity",
            "case_sensitivity",
            "composition",
            "pair_screen",
            "source_exceptions",
            "prior_trace",
            "clock_reference",
        )
    }
    (dest / "validation.js").write_text(
        "window.RESEARCH=" + json.dumps(payload, separators=(",", ":")) + ";\n"
    )


if __name__ == "__main__":
    from check_sources import verify

    ib, jma, prior, pairs, out = map(Path, sys.argv[1:])
    extract(ib, jma, pairs, out)
    verify(ib, jma, prior, out)
    replay(out, out)
