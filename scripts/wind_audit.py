"""Independent reconstruction from NOAA. Requires SciPy for tie-aware checks."""

from datetime import datetime
from pathlib import Path
from collections import defaultdict
from itertools import combinations
from fractions import Fraction
import sys, csv
import numpy as np
from scipy.stats import spearmanr, rankdata, kendalltau
from source import root, check


def need(actual, expected, context):
    if actual != expected:
        raise ValueError((context, actual, expected))


def get(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def audit(raw, local, folder):
    check(raw)
    agencies = "USA TOKYO CMA HKO KMA NEWDELHI REUNION BOM NADI WELLINGTON".split()
    cells = defaultdict(list)
    matched = 0
    sids = set()
    pairs = 0
    with raw.open(encoding="ascii") as f:
        src = csv.DictReader(f)
        next(src)
        for row in src:
            if (
                row["NATURE"] != "TS"
                or row["TRACK_TYPE"] != "main"
                or not 1980 <= int(row["SEASON"]) <= 2024
            ):
                continue
            vals = []
            for org, flag in zip(agencies, row["IFLAG"]):
                v = row[org + "_WIND"].strip()
                if (
                    flag not in ["O", "V"]
                    or not v
                    or int(v) <= 0
                    or (org == "CMA" and int(v) == 17)
                ):
                    continue
                vals.append((org if org != "USA" else row["USA_AGENCY"], int(v)))
            if len(vals) < 2:
                continue
            matched += 1
            sids.add(row["SID"])
            for (a, x), (b, y) in combinations(vals, 2):
                pairs += 1
                for limit, tag in [(200, "d200"), (100, "d100"), (0, "all")]:
                    if int(row["DIST2LAND"]) >= limit:
                        k = (tag, row["BASIN"], a, b, row["SID"])
                        cells[k].append(
                            (row["ISO_TIME"], x, y, row["SEASON"], row["NAME"].strip())
                        )
    need((matched, len(sids), pairs), (59288, 2504, 211501), "raw counts")

    def key(r):
        return tuple(r[i] for i in ("sample", "basin", "left", "right"))

    grouped = defaultdict(list)
    for r in get(local):
        k = key(r)
        v = cells.pop((*k, r["sid"]))
        x, y = [max(z[j] for z in v) for j in (1, 2)]
        a, b = [min(z[0] for z in v if z[j] == pk) for j, pk in [(1, x), (2, y)]]
        need(
            [r[i] for i in ("season", "name", "n", "a", "b", "first_a", "first_b")],
            [*v[0][3:], str(len(v)), str(x), str(y), a, b],
            k,
        )
        hours = (
            datetime.fromisoformat(b) - datetime.fromisoformat(a)
        ).total_seconds() / 3600
        grouped[k].append((r["sid"], x, y, len(v), round(hours, 4)))
    need(len(cells), 0, "missing source rows")
    rank = {(key(r), r["sid"]): r for r in get(folder / "wind_ranks.csv")}
    stats = {(key(r), r["scenario"]): r for r in get(folder / "wind_estimates.csv")}
    scope = {key(r): r for r in get(folder / "wind_scope.csv")}

    def slots(v):
        boundary = sorted(v, reverse=True)[9]
        fraction = Fraction(10 - sum(i > boundary for i in v), v.count(boundary))
        return [fraction if i == boundary else int(i > boundary) for i in v]

    def minutes(c):
        return {"CMA": 2, "NEWDELHI": 3}.get(c, 1 if c.islower() else 10)

    for k, v in grouped.items():
        r = scope.pop(k)
        n = len(v)
        m = tuple(map(minutes, k[2:]))
        need(
            tuple(
                int(r[i])
                for i in ["storms", "matches", "left_min", "right_min", "included"]
            ),
            (n, sum(i[3] for i in v), *m, int(n >= 30)),
            k,
        )
        if n < 30:
            continue
        x, y = [[z[j] for z in v] for j in [1, 2]]
        rx = rankdata(-np.array(x))
        ry = rankdata(-np.array(y))
        for i, z in enumerate(v):
            row = rank.pop((k, z[0]))
            need(
                tuple(float(row[j]) for j in ("rank_a", "rank_b", "n", "lag_hours")),
                (rx[i], ry[i], z[3], z[4]),
                k,
            )
        scores = [
            kendalltau(x, y).statistic,
            spearmanr(x, y).statistic,
            float(sum(map(min, slots(x), slots(y))) / 10),
            np.median(np.abs(rx - ry)),
        ]
        modes = {"ranks": None}
        if m == (10, 10):
            modes = {"native10": 100}
        if m == (1, 10) and k[0] != "all":
            modes = {"sea93": 93, "legacy88": 88}
        for name, c in modes.items():
            st = stats.pop((k, name))
            for col, value in zip(
                ["tau_b", "spearman", "top10_overlap", "median_rank_gap"], scores
            ):
                if not abs(float(st[col]) - value) < 0.000000501:
                    raise ValueError((k, col, value))
            if c:
                d = [Fraction(a * c, 100) - b for a, b in zip(x, y)]
                for col, val in [
                    ("mean_gap_kt", sum(d) / n),
                    ("mae_kt", sum(map(abs, d)) / n),
                ]:
                    if abs(float(st[col]) - float(val)) > 0.000050001:
                        raise ValueError((k, col, val))
                crossing = [
                    sum(Fraction(a * c, 100) >= 64 > b for a, b in zip(x, y)),
                    sum(Fraction(a * c, 100) < 64 <= b for a, b in zip(x, y)),
                ]
                need(crossing, [int(st["left_only_64"]), int(st["right_only_64"])], k)
            else:
                need(st["mean_gap_kt"], "", k)
    need((len(rank), len(stats), len(scope)), (0, 0, 0), "extra results")
    print(
        "PASS independent NOAA reconstruction, 29,408 support cells, SciPy ranks and correlations, exact rational 64 kt classifications."
    )


if __name__ == "__main__":
    audit(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        Path(sys.argv[3]) if len(sys.argv) > 3 else root / "data",
    )
