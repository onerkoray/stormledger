"""Reconstruct the panel from NOAA and refit using separate linear algebra."""

import csv, sys
from pathlib import Path
from collections import defaultdict
from itertools import combinations
import numpy as np
from scipy.stats import theilslopes
from source import root, check


def read(name):
    with (root / "data" / ("trend_" + name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def require(actual, expect):
    if actual != expect:
        raise ValueError((actual, expect))


def reconstruct(path):
    check(path)
    groups = defaultdict(lambda: defaultdict(list))
    codes = "USA TOKYO CMA HKO KMA NEWDELHI REUNION BOM NADI WELLINGTON".split()
    wp = {"jtwc_wp", "TOKYO", "HKO"}
    with path.open(encoding="ascii") as f:
        src = csv.DictReader(f)
        next(src)
        for r in src:
            if (
                r["NATURE"] != "TS"
                or r["TRACK_TYPE"] != "main"
                or not "1980" <= r["SEASON"] <= "2024"
            ):
                continue
            reports = {}
            for c, flag in zip(codes, r["IFLAG"]):
                if c in {"CMA", "NEWDELHI"} or flag not in "OV":
                    continue
                value = r[c + "_WIND"].strip()
                if value and int(value) > 0:
                    reports[r["USA_AGENCY"] if c == "USA" else c] = int(value)
            if len(reports) < 2:
                continue
            for limit in [100, 200]:
                if int(r["DIST2LAND"]) < limit:
                    continue
                for a, b in combinations(reports, 2):
                    for clock in ["pair", "triple"]:
                        if clock == "triple" and (
                            r["BASIN"] != "WP"
                            or not wp <= reports.keys()
                            or {a, b} - wp
                        ):
                            continue
                        k = (clock, f"d{limit}", r["BASIN"], a, b)
                        groups[k][(r["SEASON"], r["SID"])].append(
                            (reports[a], reports[b])
                        )
    return {k: v for k, v in groups.items() if len(v) >= 30}


def check_annual(path):
    g = reconstruct(path)
    annual = read("annual")
    require(set(g), {tuple(r.values())[:5] for r in annual})
    panel = defaultdict(dict)
    for k, storms in g.items():
        for (year, _), values in storms.items():
            a, b = np.max(values, axis=0)
            panel[k].setdefault(year, []).append([a, b, len(values)])
    for r in annual:
        k = tuple(r.values())[:5]
        v = panel[k].get(r["season"], [])
        require(int(r["storms"]), len(v))
        require(int(r["times"]), sum(x[2] for x in v))
        if len(v) >= 3:
            a, b, _ = np.mean(v, axis=0)
            a *= dict(sea93=0.93, legacy88=0.88, native10=1)[r["scale"]]
            np.testing.assert_allclose(
                [float(r[c + "_kt"]) for c in ["a", "b", "gap"]],
                [a, b, a - b],
                rtol=0,
                atol=5.1e-9,
            )
        else:
            require(list(r.values())[-3:], [""] * 3)
    print("PASS NOAA reconstruction of all seasonal means and counts", len(annual))


def audit():
    annual = read("annual")
    total = 0
    for r in read("fits") + read("starts"):
        sub = [
            s
            for s in annual
            if tuple(s.values())[:6] == tuple(r.values())[:6]
            and s["season"] >= r["start"]
            and int(s["storms"]) >= 3
        ]
        t = np.array([int(s["season"]) for s in sub])
        require(len(t), int(r["seasons"]))
        require(sum(int(s["storms"]) for s in sub), int(r["storms"]))
        start = int(r["start"])
        if (
            len(t) < np.ceil(0.8 * (2025 - start))
            or t.min() > start + 2
            or t.max() < 2022
        ):
            require(bool(r["a_slope"]), False)
            continue
        require(r["status"], "ok")
        X = np.stack((np.ones_like(t), (t - 2000) / 10), axis=1)
        P = np.linalg.pinv(X)
        total += 1

        def eq(keys, values):
            np.testing.assert_allclose(
                [float(r[k]) for k in keys], values, atol=1e-7, rtol=0
            )

        for c in ("a", "b", "gap"):
            y = np.array([float(s[c + "_kt"]) for s in sub])
            co = P @ y
            e = y - X @ co
            omit = [np.linalg.lstsq(X[t != j], y[t != j], rcond=None)[0][1] for j in t]
            eq(
                [c + "_" + f for f in ("slope", "sen", "omit_min", "omit_max")],
                [co[1], 10 * theilslopes(y, t).slope, min(omit), max(omit)],
            )
            for lag in [0, 2, 4] if c == "gap" else [2]:
                W = np.maximum(0, 1 - np.abs(np.subtract.outer(t, t)) / (lag + 1))
                V = P @ (W * np.outer(e, e)) @ P.T * len(t) / (len(t) - 2)
                ci = co[1] + np.array([-1, 1]) * 1.96 * np.sqrt(V[1, 1])
                eq(
                    [
                        (c if lag == 2 else "lag" + str(lag)) + "_" + s
                        for s in ("lo", "hi")
                    ],
                    ci,
                )
        candidates = []
        for k in t[7:-8]:
            design = np.column_stack([X, np.maximum(0, t - k) / 10])
            a, res, *_ = np.linalg.lstsq(design, y, rcond=None)
            candidates.append((res.item(), k, a[1], a[1] + a[2]))
        err, k, before, after = min(candidates)
        eq(["knot", "before", "after", "gain"], [k, before, after, 1 - err / (e @ e)])
    print(
        "PASS NumPy and SciPy cross-check of slopes, intervals, omissions and hinge fits",
        total,
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        check_annual(Path(sys.argv[1]))
    audit()
