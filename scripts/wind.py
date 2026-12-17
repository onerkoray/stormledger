"""Matched peak comparisons. Only derived ranks and group estimates are published."""

from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations
from math import sqrt
from statistics import fmean, correlation, median
from pathlib import Path
import csv, sys, io, gzip, base64
from build import cluster
from source import root

MIN_N = 30
TEN = {"TOKYO", "HKO", "KMA", "REUNION", "BOM", "NADI", "WELLINGTON"}


def period(code):
    if code in TEN:
        return 10
    if code == "CMA":
        return 2
    if code == "NEWDELHI":
        return 3
    if code.startswith(("jtwc_", "hurdat_")) or code in ("atcf", "cphc"):
        return 1
    raise ValueError(code)


def rank(x):
    # Average tied positions in descending order. Ten top slots shared exactly.
    counts = Counter(x)
    mids = {}
    slots = {}
    prior = 0
    for key, n in sorted(counts.items(), reverse=True):
        mids[key] = prior + (n + 1) / 2
        slots[key] = min(1, max(0, (10 - prior) / n))
        prior += n
    return [mids[v] for v in x], [slots[v] for v in x]


def bounds(sx, sy, k=10):
    """Extrema over strict top-k lists compatible with the two weak orderings."""
    if len(sx) != len(sy):
        raise ValueError("unpaired votes")

    def choices(w):
        if w == 0:
            return (0,)
        if w == 1:
            return (1,)
        return (0, 1)

    state = {(0, 0): (0, 0)}
    for a, b in zip(sx, sy):
        if a == b == 0:
            continue
        step = {}
        for (i, j), (lo, hi) in state.items():
            for u in choices(a):
                for v in choices(b):
                    if i + u > k or j + v > k:
                        continue
                    pair = i + u, j + v
                    low, high = step.get(pair, (k + 1, -1))
                    step[pair] = min(low, lo + u * v), max(high, hi + u * v)
        state = step
    return state[k, k]


def tau(x, y):
    # Aggregate concordance over distinct value pairs. Joint ties enter neither count.
    joint = Counter(zip(x, y))
    num = 0
    for ((a, b), n), ((c, d), m) in combinations(joint.items(), 2):
        z = (a - c) * (b - d)
        num += n * m * ((z > 0) - (z < 0))

    def free(v):
        return (len(v) ** 2 - sum(n * n for n in Counter(v).values())) // 2

    denom = sqrt(free(x) * free(y))
    return num / denom if denom else None


def strategies(sample, l, r):
    if (l, r) == (10, 10):
        return [("native10", 100)]
    if (l, r) == (1, 10) and sample != "all":
        return [("sea93", 93), ("legacy88", 88)]
    return [("ranks", None)]


def diffstats(xs, ys, factor):
    if factor is None:
        return [""] * 6
    # Integer hundredths of a knot. No threshold comparisons on rounded velocities.
    x = [v * factor for v in xs]
    y = [v * 100 for v in ys]
    d = [(a - b) / 100 for a, b in zip(x, y)]
    return [
        round(fmean(d), 4),
        *cluster(d),
        round(fmean(map(abs, d)), 4),
        sum(a >= 6400 > b for a, b in zip(x, y)),
        sum(b >= 6400 > a for a, b in zip(x, y)),
    ]


def pack(path, header, rows):
    with path.open("w", encoding="ascii", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(header.split(","))
        w.writerows(rows)


def run(src, out):
    out.mkdir(parents=True, exist_ok=True)
    grouped = defaultdict(list)
    with src.open() as f:
        for r in csv.DictReader(f):
            grouped[tuple(r[k] for k in ("sample", "basin", "left", "right"))].append(r)
    scope = []
    est = []
    detail = []
    for key, rows in sorted(grouped.items()):
        sample, b, l, r = key
        rows.sort(key=lambda x: x["sid"])
        n = len(rows)
        nt = sum(int(z["n"]) for z in rows)
        if n != len({s["sid"] for s in rows}):
            raise ValueError("duplicate storm")
        mins = period(l), period(r)
        scope.append([*key, *mins, n, nt, int(n >= MIN_N)])
        if n < MIN_N:
            continue
        x = [int(z["a"]) for z in rows]
        y = [int(z["b"]) for z in rows]
        rx, sx = rank(x)
        ry, sy = rank(y)
        t = tau(x, y)
        if t is None:
            raise ValueError("constant series")
        metrics = [
            round(t, 6),
            round(correlation(rx, ry), 6),
            round(sum(min(a, b) for a, b in zip(sx, sy)) / 10, 6),
            median([abs(a - b) for a, b in zip(rx, ry)]),
            *bounds(sx, sy),
        ]
        for tag, factor in strategies(sample, *mins):
            est.append([*key, tag, n, nt, *metrics, *diffstats(x, y, factor)])
        for i, z in enumerate(rows):
            lag = (
                datetime.fromisoformat(z["first_b"])
                - datetime.fromisoformat(z["first_a"])
            ).total_seconds() / 3600
            detail.append(
                [
                    *key,
                    z["sid"],
                    z["season"],
                    z["name"],
                    z["n"],
                    rx[i],
                    ry[i],
                    round(lag, 4),
                ]
            )
    pack(
        out / "wind_scope.csv",
        "sample,basin,left,right,left_min,right_min,storms,matches,included",
        scope,
    )
    pack(
        out / "wind_estimates.csv",
        "sample,basin,left,right,scenario,storms,matches,tau_b,spearman,top10_overlap,median_rank_gap,min_shared10,max_shared10,mean_gap_kt,boot_low,boot_high,mae_kt,left_only_64,right_only_64",
        est,
    )
    pack(
        out / "wind_ranks.csv",
        "sample,basin,left,right,sid,season,name,n,rank_a,rank_b,lag_hours",
        detail,
    )
    bundle = b"\n".join(
        (out / ("wind_" + name + ".csv")).read_bytes()
        for name in ["scope", "estimates", "ranks"]
    )
    encoded = base64.b64encode(gzip.compress(bundle, mtime=0)).decode()
    (out / "wind.js").write_bytes(('window.WIND="' + encoded + '";\n').encode())
    print(
        f"Wind output: {len(scope)} scopes, {len(est)} estimates, {len(detail)} ranking rows."
    )


def parquet(folder):
    import duckdb

    sql_path = lambda name: str((folder / name).resolve()).replace("'", "''")
    with duckdb.connect(config={"threads": "1"}) as db:
        db.execute(
            "copy (select * from read_csv('"
            + sql_path("wind_ranks.csv")
            + "', header=true, all_varchar=false)) to '"
            + sql_path("wind_ranks.parquet")
            + "' (format parquet, compression zstd)"
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
    if "--parquet" in sys.argv[3:]:
        parquet(Path(sys.argv[2]))
