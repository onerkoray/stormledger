"""Exact UTC-slot bounds and field contributions for Study 09."""

import json
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path

from agencies import SOURCES, channels, get_file, grid, read, reunion, write
from source import fetch, root

YEARS = range(1987, 2025)
DATA = root / "data"
NAMES = (
    "reunion_subsets",
    "reunion_patterns",
    "reunion_sensitivity",
    "reunion_results",
    "reunion_windows",
)
METRICS = "single_raw single_grid single_complete complete_grid ties even_grid wind_lower wind_same wind_higher abs_100 abs_110 closer_110 equal_110 within_100 within_110 wind_pairs all_abs_100 all_abs_110"
HEADER = (
    "year shared exact rounded recovered residual lower position_sixths pressure_sixths wind_sixths single "
    + METRICS
)
FIELDS = (1, 2, 4)


def bounds(a, b):
    """Minimum and maximum agreements over all full injections of the smaller bag."""
    x, y = Counter(a), Counter(b)
    size = max(x.total(), y.total())
    return max([0] + [x[k] + y[k] - size for k in x.keys() & y.keys()]), (x & y).total()


def contributions(m):
    if len(m) != 8 or any(n < 0 for n in m):
        raise ValueError("invalid counts")
    totals = Counter()
    for order in permutations(FIELDS):
        s = 0
        for bit in order:
            d = m[s] - m[s | bit]
            if d < 0:
                raise ValueError("non-monotone projection")
            totals[bit] += d
            s |= bit
    return [totals[k] for k in FIELDS]


def project(r, quant=grid):
    return ((quant(r[2]), quant(r[3]) % 3600), r[4], r[5])


def pattern(x, y):
    mask = int(x[0] != y[0])
    for bit, a, b in zip((2, 4), x[1:], y[1:], strict=True):
        if a != b:
            mask |= 8 if -1 in (a, b) else bit
    return mask


def even(n):
    q, r = divmod(n, 10)
    return q + int(r > 5 or (r == 5 and q % 2 == 1))


def annual(a, b):
    bags = defaultdict(lambda: ([], []))
    for i, side in enumerate((a, b)):
        for r in side:
            bags[r[0]][i].append(r)
    lo, hi, pat = [0] * 8, [0] * 8, [0] * 16
    facts = Counter()
    for left, right in bags.values():
        if not left or not right:
            continue
        u, v = list(map(project, left)), list(map(project, right))
        for m in range(8):

            def select(row, m=m):
                return tuple(r for i, r in enumerate(row) if m & (1 << i))

            l, h = bounds(map(select, u), map(select, v))
            lo[m] += l
            hi[m] += h
        facts["even_grid"] += bounds(
            [project(r, even) for r in left], [project(r, even) for r in right]
        )[1]
        if len(u) == len(v) == 1:
            x, y = left[0], right[0]
            k = pattern(u[0], v[0])
            pat[k] += 1
            facts["single_raw"] += x == y
            facts["single_grid"] += k == 0
            complete = -1 not in x[4:] + y[4:]
            facts["single_complete"] += complete
            facts["complete_grid"] += complete and k == 0
            if min(x[5], y[5]) >= 0:
                facts["wind_pairs"] += 1
                facts["all_abs_100"] += 10 * abs(x[5] - y[5])
                facts["all_abs_110"] += abs(10 * x[5] - 11 * y[5])
            if complete and k in (0, 4):
                key = (
                    "wind_lower"
                    if x[5] < y[5]
                    else "wind_higher"
                    if x[5] > y[5]
                    else "wind_same"
                )
                facts[key] += 1
                base, scaled = 10 * abs(x[5] - y[5]), abs(10 * x[5] - 11 * y[5])
                facts["abs_100"] += base
                facts["abs_110"] += scaled
                facts["closer_110"] += scaled < base
                facts["equal_110"] += scaled == base
                facts["within_100"] += base <= 10
                facts["within_110"] += scaled <= 10
            facts["ties"] += any(z % 10 == 5 for z in x[2:4] + y[2:4])
    return lo, hi, pat, [facts[k] for k in METRICS.split()]


def build(file, c, out):
    src = defaultdict(list)
    with file.open(encoding="utf-8-sig") as f:
        for r in reunion(f):
            src[int(r[0][:4])].append(r)
    arc, _ = channels(c)
    subsets, patterns, counts = [], [], []
    for year in YEARS:
        lo, hi, pat, facts = annual(src[year], arc["REU", year])
        subsets.extend([year, m, lo[m], hi[m]] for m in range(8))
        patterns.extend([year, m, v] for m, v in enumerate(pat))
        counts.append([year, *facts])
    write(out, NAMES[0], "year mask lower upper", subsets)
    write(out, NAMES[1], "year mask slots", patterns)
    write(out, NAMES[2], "year " + METRICS, counts)
    replay(out, out)


def windows(rows):
    """Pooled absolute gaps and delete-one-calendar-year sensitivity."""
    for start, end in ((1987, 1998), (1999, 2000), (2001, 2024)):
        era = [r for r in rows if start <= int(r["year"]) <= end]
        for sample, prefix in (("screen", ""), ("any", "all_")):

            def totals(r, prefix=prefix):
                n = (
                    int(r["wind_pairs"])
                    if prefix
                    else sum(
                        int(r[k]) for k in ("wind_lower", "wind_same", "wind_higher")
                    )
                )
                return n, int(r[prefix + "abs_100"]), int(r[prefix + "abs_110"])

            by_year = list(map(totals, era))
            n, a, b = map(sum, zip(*by_year, strict=True))
            changes = [((b - y) - (a - x)) / (10 * (n - i)) for i, x, y in by_year]
            yield [
                start,
                end,
                sample,
                n,
                *[
                    f"{z:.6f}"
                    for z in (
                        a / (10 * n),
                        b / (10 * n),
                        (b - a) / (10 * n),
                        min(changes),
                        max(changes),
                    )
                ],
            ]


def replay(folder, out):
    data = {k: read(folder, k) for k in NAMES[:3]}

    def indexed(name, size, fields):
        rows = data[name]
        if len(rows) != len(YEARS) * size:
            raise ValueError(name)
        result = defaultdict(list)
        for r, (y, i) in zip(
            rows, ((y, i) for y in YEARS for i in range(size)), strict=True
        ):
            if int(r["year"]) != y or int(r.get("mask", 0)) != i:
                raise ValueError("key order")
            for f in fields.split():
                n = int(r[f])
                if n < 0:
                    raise ValueError("negative count")
                result[y, f].append(n)
        return result

    sub = indexed(NAMES[0], 8, "lower upper")
    pat = indexed(NAMES[1], 16, "slots")
    sens = indexed(NAMES[2], 1, METRICS)
    baseline = [r for r in read(DATA, "agency_annual") if r["feed"] == "REU"]
    rows = []
    for y, r in zip(YEARS, baseline, strict=True):
        lo, hi, p = sub[y, "lower"], sub[y, "upper"], pat[y, "slots"]
        facts = [sens[y, k][0] for k in METRICS.split()]
        (
            raw,
            rounded,
            complete,
            both,
            ties,
            alt,
            less,
            same,
            more,
            base,
            scaled,
            closer,
            equal,
            w100,
            w110,
            npairs,
            allbase,
            allscaled,
        ) = facts
        n = less + same + more
        if not (
            n <= npairs <= sum(p)
            and allbase >= base
            and allscaled >= scaled
            and closer + equal <= n
            and closer <= more
            and same <= w100 <= n
            and w110 <= n
            and base >= 10 * (n - same)
            and base % 10 == 0
            and scaled >= (n - w110) * 11
        ):
            raise ValueError("invalid wind diagnostic")
        single = sum(p)
        if not (
            y == int(r["year"])
            and lo[0] == hi[0] == int(r["shared"])
            and hi[7] == int(r["tenth_exact"])
            and all(a <= b for a, b in zip(lo, hi))
        ):
            raise ValueError("Study 08 bounds")
        contributions(lo)
        parts = contributions(hi)
        for bit, key in [(2, "pressure"), (4, "wind"), (8, "missing")]:
            if sum(n for i, n in enumerate(p) if i & bit) != int(
                r[f"single_{key}_diff"]
            ):
                raise ValueError(key)
        exact = int(r["exact"])
        if not (
            raw == int(r["single_exact"]) <= rounded == p[0] <= lo[7]
            and single == int(r["single"])
            and 0 <= both <= min(complete, rounded)
            and complete <= single
            and rounded - both <= single - complete
            and same == both
            and less + more <= p[4]
            and less + more + same <= complete
            and ties <= single
            and exact <= alt <= hi[0]
            and exact <= hi[7]
            and hi[7] - lo[7] <= hi[0] - single
            and sum(parts) == 6 * (hi[0] - hi[7])
        ):
            raise ValueError("cross-check failed")
        rows.append(
            [
                y,
                hi[0],
                exact,
                hi[7],
                hi[7] - exact,
                hi[0] - hi[7],
                lo[7],
                *parts,
                single,
                *facts,
            ]
        )
    rows.append(["All", *map(sum, zip(*(r[1:] for r in rows), strict=True))])
    write(out, NAMES[3], HEADER, rows)
    data[NAMES[3]] = read(out, NAMES[3])
    write(
        out,
        NAMES[4],
        "start end sample n gap_100 gap_110 change drop_min drop_max",
        windows(data[NAMES[3]][:-1]),
    )
    data[NAMES[4]] = read(out, NAMES[4])
    (out / "reunion.js").write_text(
        "window.REUNION=" + json.dumps(data, separators=(",", ":")) + ";\n"
    )


def main():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        if len(sys.argv) == 1:
            replay(DATA, out)
        elif len(sys.argv) == 3 and sys.argv[1] == "--sources":
            folder = Path(sys.argv[2]).resolve()
            folder.mkdir(exist_ok=True, parents=True)
            raw = folder / "ibtracs.csv"
            fetch(raw)
            file = get_file(folder, next(m for m in SOURCES if m["feed"] == "REU"))
            c = out / "channels.csv"
            subprocess.run(
                [
                    "cargo",
                    "run",
                    "--release",
                    "--offline",
                    "--locked",
                    "--",
                    "channels",
                    str(raw),
                    str(c),
                ],
                cwd=root,
                check=True,
            )
            build(file, c, out)
            from reunion_audit import verify

            verify(file, raw, out)
        else:
            raise SystemExit(
                "Usage: python scripts/reunion.py [--sources PRIVATE_CACHE]"
            )
        for name in NAMES:
            f = out / (name + ".csv")
            if f.exists() and f.read_bytes() != (DATA / f.name).read_bytes():
                raise ValueError(name)
        if (out / "reunion.js").read_bytes() != (
            root / "public/assets/reunion.js"
        ).read_bytes():
            raise ValueError("browser layer")
        print(
            "PASS Study 09 • 38 years, 8 field combinations and 16 singleton patterns"
        )


if __name__ == "__main__":
    main()
