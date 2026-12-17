"""Season-level paired wind trends. No third-party libraries required to fit."""

import csv
import json
import sys
from collections import defaultdict
from math import fsum, sqrt
from statistics import fmean, median
from pathlib import Path
from wind import pack, strategies, period

KEY = "clock,sample,basin,left,right,scale"
ANNUAL = KEY + ",season,storms,times,a_kt,b_kt,gap_kt"
DIMS = "slope,lo,hi,sen,omit_min,omit_max"
STATS = ",".join(k + "_" + v for k in ("a", "b", "gap") for v in DIMS.split(","))
FITS = (
    KEY
    + ",start,end,seasons,storms,status,"
    + STATS
    + ",knot,before,after,gain,lag0_lo,lag0_hi,lag4_lo,lag4_hi"
)
WINDOWS = (1980, 1990, 2000)
END = 2024
PREC = 8


def rows(path):
    with path.open(encoding="ascii") as f:
        yield from csv.DictReader(f)


def annual(src):
    groups = defaultdict(lambda: defaultdict(list))
    seen = set()
    for clock, stem in (("pair", "wind"), ("triple", "triple")):
        for r in rows(src / (stem + "_inputs.csv")):
            sample, basin, left, right = (
                r[x] for x in ["sample", "basin", "left", "right"]
            )
            if sample == "all":
                continue
            key = (clock, sample, basin, left, right)
            unique = key + (r["sid"],)
            year = int(r["season"])
            vals = tuple(int(r[x]) for x in ["a", "b", "n"])
            if unique in seen or not 1980 <= year <= END or min(vals) < 1:
                raise ValueError(unique)
            seen.add(unique)
            groups[key][year].append(vals)
    for key, byyear in sorted(groups.items()):
        if sum(map(len, byyear.values())) < 30:
            continue
        for scale, f in strategies(key[1], period(key[3]), period(key[4])):
            if f is None:
                continue
            for y in range(1980, END + 1):
                v = byyear[y]
                count = len(v)
                values = [""] * 3
                if count >= 3:
                    a = sum(p[0] for p in v) * f
                    b = sum(p[1] for p in v) * 100
                    values = [round(x / (100 * count), PREC) for x in (a, b, a - b)]
                yield (*key, scale, y, count, sum(p[2] for p in v), *values)


def dot(x, y):
    return fsum(a * b for a, b in zip(x, y, strict=True))


def centred(t):
    m = fmean(t)
    return [(v - m) / 10 for v in t]


def slope(years, v):
    x = centred(years)
    mu = fmean(v)
    return dot(x, [y - mu for y in v]) / dot(x, x)


def regression(t, v, lag=2):
    n = len(t)
    if n < 4 or t != sorted(set(t)) or n != len(v) or lag < 0:
        raise ValueError("invalid time axis")
    x = centred(t)
    ss = dot(x, x)
    beta = slope(t, v)
    mu = fmean(v)
    scores = [a * (b - mu - beta * a) for a, b in zip(x, v)]
    # Calendar lags. In particular, 1990 and 1993 are not adjacent after omissions.
    lookup = dict(zip(t, scores))
    meat = dot(scores, scores) + 2 * fsum(
        (1 - h / (lag + 1)) * s * lookup.get(y - h, 0)
        for y, s in lookup.items()
        for h in range(1, lag + 1)
    )
    half = 1.96 * sqrt(max(meat, 0) * n / (n - 2)) / ss
    sen = median(10 * (v[i] - v[j]) / (t[i] - t[j]) for i in range(n) for j in range(i))
    omit = [slope(t[:i] + t[i + 1 :], v[:i] + v[i + 1 :]) for i in range(n)]
    return beta, beta - half, beta + half, sen, min(omit), max(omit)


def hinge(t, v):
    """Residualize the hinge against intercept and time. Earliest tied knot wins."""
    x = centred(t)
    beta = slope(t, v)
    mu = fmean(v)
    e = [y - mu - beta * a for a, y in zip(x, v)]
    sse = dot(e, e)
    empty = ("",) * 4
    if sse < 1e-14:
        return empty
    best = 0
    result = empty
    for k in t[7:-8]:
        h = [max(0, y - k) / 10 for y in t]
        u = fmean(h)
        m = dot(h, x) / dot(x, x)
        z = [a - u - m * b for a, b in zip(h, x)]
        change = dot(z, e) / dot(z, z)
        gain = change**2 * dot(z, z) / sse
        if gain > best + 1e-12:
            before = beta - change * m
            best = gain
            result = (k, before, before + change, gain)
    return result


def screen(t, start):
    if len(t) * 5 < (END - start + 1) * 4:
        return "sparse"
    if t[0] > start + 2 or t[-1] < END - 2:
        return "edge"
    return "ok"


def fits(annual_rows, starts=WINDOWS):
    series = defaultdict(dict)
    for row in annual_rows:
        key = tuple(row[k] for k in KEY.split(","))
        y = int(row["season"])
        if y in series[key] or (int(row["storms"]) >= 3) != bool(row["a_kt"]):
            raise ValueError((key, y))
        series[key][y] = row
    for key, group in series.items():
        if sorted(group) != list(range(1980, END + 1)):
            raise ValueError("missing count")
        for start in starts:
            t = sorted(y for y, r in group.items() if y >= start and r["a_kt"])
            status = screen(t, start)
            head = (
                *key,
                start,
                END,
                len(t),
                sum(int(group[y]["storms"]) for y in t),
                status,
            )
            if status != "ok":
                yield (*head, *([""] * (len(STATS.split(",")) + 8)))
                continue
            out = []
            for field in ("a_kt", "b_kt", "gap_kt"):
                values = [float(group[y][field]) for y in t]
                out.extend(regression(t, values))
            out.extend(hinge(t, values))
            for lag in (0, 4):
                out.extend(regression(t, values, lag)[1:3])
            yield (*head, *(round(f, PREC) if isinstance(f, float) else f for f in out))


def derive(data, out):
    a = list(rows(data / "trend_annual.csv"))
    pack(out / "trend_fits.csv", FITS, fits(a))
    flagship = [
        r
        for r in a
        if (r["basin"], r["left"], r["right"]) == ("WP", "jtwc_wp", "TOKYO")
    ]
    pack(
        out / "trend_starts.csv",
        FITS,
        fits(flagship, [y for y in range(1980, 2001) if y not in WINDOWS]),
    )
    content = json.dumps(
        dict(
            annual=a,
            fits=list(rows(out / "trend_fits.csv"))
            + list(rows(out / "trend_starts.csv")),
        ),
        separators=(",", ":"),
    )
    (out / "trend.js").write_bytes(("window.TRENDS=" + content + ";\n").encode())


def run(src, out, parquet):
    out.mkdir(parents=True, exist_ok=True)
    pack(out / "trend_annual.csv", ANNUAL, annual(src))
    derive(out, out)
    if parquet:
        import duckdb

        for name in ("trend_fits", "trend_annual", "trend_starts"):
            duckdb.read_csv(str(out / (name + ".csv")), sample_size=-1).write_parquet(
                str(out / (name + ".parquet")), compression="zstd"
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), "--parquet" in sys.argv)
