"""Study 11. Single-shift rank screen. Attach historical dates only after all scans."""

import argparse
import itertools
import json
import subprocess
import tempfile
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from agencies import read, write
from scipy.stats import rankdata
from source import root

DATA = root / "data"
NAMES = [
    "break_annual",
    "break_profile",
    "break_tests",
    "break_summary",
    "break_native",
    "break_support",
]
M = 49999
SIDE = 6
# series weight, block length, position of the fixed remainder
PLANS = [
    ("storm", 3, "head"),
    ("storm", 1, "head"),
    ("storm", 5, "head"),
    ("storm", 3, "tail"),
    ("report", 3, "head"),
]


def longest(years):
    runs = [
        list(v) for _, v in itertools.groupby(enumerate(years), lambda t: t[1] - t[0])
    ]
    if not runs:
        return []
    return [y for _, y in max(runs, key=len)]


def ticks(x):
    return round(x * 1_000_000)


def centered(x):
    return (2 * rankdata(x, method="average") - len(x) - 1).astype(np.int32)


def profile(x, side=SIDE):
    if len(x) < 2 * side or side < 1:
        raise ValueError("short sequence")
    return np.cumsum(centered(x))[side - 1 : len(x) - side]


def peaks(u, side=SIDE):
    if not np.any(u):
        return []
    return (np.flatnonzero(np.abs(u) == max(abs(u))) + side).tolist()


@lru_cache(maxsize=10)
def orders(groups):
    # Common draws for the same number of complete blocks.
    if groups <= 8:
        return np.array(list(itertools.permutations(range(groups))), dtype=np.int16)
    rng = np.random.Generator(np.random.PCG64(20261216 + groups))
    return rng.permuted(
        np.broadcast_to(np.arange(groups, dtype=np.int16), (M, groups)), axis=1
    )


def randomization(x, b, where):
    r = centered(x)
    n = len(r)
    g, rem = divmod(n, b)
    left = rem if where == "head" else 0
    blocks = r[left : left + g * b].reshape(g, b)
    observed = max(abs(profile(x)))
    perm = orders(g)
    hits = 0
    for i in range(0, len(perm), 2048):
        p = perm[i : i + 2048]
        a = np.broadcast_to(r, (len(p), n)).copy()
        a[:, left : left + g * b] = blocks[p].reshape(len(p), -1)
        scores = np.abs(a.cumsum(axis=1)[:, SIDE - 1 : n - SIDE]).max(axis=1)
        hits += int(np.count_nonzero(scores >= observed))
    exact = g <= 8
    p = hits / len(perm) if exact else (hits + 1) / (len(perm) + 1)
    return g, rem, "exact" if exact else "mc", len(perm), hits, p


def holm(values):
    out = {}
    prev = 0
    for i, (key, p) in enumerate(sorted(values.items(), key=lambda v: v[1])):
        if not 0 <= p <= 1:
            raise ValueError("invalid probability")
        prev = max(prev, min(1, (len(values) - i) * p))
        out[key] = prev
    return out


def mean(x):
    return sum(x) / (len(x) * 1e6)


def fixed(x):
    return f"{x:.6f}"


def starts(years, x, side=SIDE):
    return [years[i] for i in peaks(profile(x, side), side)]


def series_data():
    cells = defaultdict(dict)
    for r in read(DATA, "regime_annual"):
        k, y = r["series"], int(r["year"])
        if y in cells[k]:
            raise ValueError("duplicate")
        m, n = int(r["storm_years"]), int(r["reports"])
        if not 0 <= m <= n or bool(m) != bool(n):
            raise ValueError("support")
        scale = 1 if k in ("reu", "tokyo") else 100
        a = ticks(float(r["sum_means"]) * scale / m) if m else None
        b = ticks(int(r["total"]) * scale / n) if n else None
        cells[k][y] = (m, n, a, b)
    return cells


def scan(cells, out):
    annual = []
    profiles = []
    stats = []
    summary = {}
    families = defaultdict(dict)
    for k, rows in sorted(cells.items()):
        if sorted(rows) != list(range(1980, 2025)):
            raise ValueError("year grid")
        ys = longest(sorted(y for y, r in rows.items() if r[0]))
        if len(ys) < 18:
            raise ValueError("protocol needs at least 18 continuous years")
        for y, (m, n, a, b) in sorted(rows.items()):
            annual.append(
                [
                    k,
                    y,
                    m,
                    n,
                    "" if a is None else fixed(a / 1e6),
                    "" if b is None else fixed(b / 1e6),
                    int(y in ys),
                ]
            )
        for weight, col in [("storm", 2), ("report", 3)]:
            x = [rows[y][col] for y in ys]
            u = profile(x)
            candidates = peaks(u)
            for i, z in enumerate(u, SIDE):
                profiles.append(
                    [
                        k,
                        weight,
                        ys[i],
                        i,
                        len(ys) - i,
                        int(z),
                        int(i in candidates),
                        fixed(mean(x[:i])),
                        fixed(mean(x[i:])),
                        fixed(mean(x[i:]) - mean(x[:i])),
                    ]
                )
            for plan in PLANS:
                if plan[0] != weight:
                    continue
                _, b, where = plan
                g, r, mode, draws, hits, p = randomization(x, b, where)
                families[plan][k] = p
                stats.append((k, plan, [g, r, mode, draws, hits], p))
            if weight == "storm":
                dates = [ys[i] for i in candidates]
                omit = []
                for i in range(len(ys)):
                    s = starts(ys[:i] + ys[i + 1 :], x[:i] + x[i + 1 :])
                    if s:
                        omit.append(s[0])
                # A linear annual trend can give the same rank maximum as a step.
                t = np.arange(len(x), dtype=float)
                z = np.array(x, dtype=float)
                residual = (
                    z
                    - z.mean()
                    - (t - t.mean())
                    * np.sum((t - t.mean()) * z)
                    / np.sum((t - t.mean()) ** 2)
                )
                detrended = starts(ys, np.rint(residual).astype(np.int64).tolist())
                summary[k] = [
                    ys[0],
                    ys[-1],
                    len(ys),
                    ys[SIDE],
                    ys[-SIDE],
                    dates[0] if dates else "",
                    len(dates),
                    max(abs(u)),
                    fixed(mean(x[candidates[0] :]) - mean(x[: candidates[0]]))
                    if dates
                    else "",
                    min(omit, default=""),
                    max(omit, default=""),
                    len(omit),
                    next(iter(starts(ys, x, 4)), ""),
                    next(iter(detrended), ""),
                ]
            else:
                summary[k].append(ys[candidates[0]] if candidates else "")
    adjusted = {key: holm(d) for key, d in families.items()}
    tests = []
    for k, plan, info, p in stats:
        adj = adjusted[plan][k]
        tests.append([k, *plan, *info, f"{p:.10f}", f"{adj:.10f}", int(adj <= 0.05)])
    write(
        out, NAMES[0], "series year storm_years reports storm report included", annual
    )
    write(
        out,
        NAMES[1],
        "series weight year n_left n_right u maximum before after delta",
        profiles,
    )
    write(
        out,
        NAMES[2],
        "series weight block fixed_end groups remainder method draws exceed p holm pass_05",
        tests,
    )
    return summary


def compare(out, summary):
    events = json.loads((DATA / "regime_events.json").read_text(encoding="utf8"))
    if {r["series"] for r in events} != set(summary):
        raise ValueError("event coverage")
    rows = []
    for r in events:
        k = r["series"]
        v = summary[k]
        a, b = r["start"], r["end"]
        y = v[5]
        status = (
            "outside"
            if b < v[3] or a > v[4]
            else "partial"
            if a < v[3] or b > v[4]
            else "inside"
        )
        distance = "" if status != "inside" or y == "" else y - min(max(y, a), b)
        rows.append([k, *v, a, b, status, distance])
    write(
        out,
        NAMES[3],
        "series first last years earliest latest split maxima statistic delta omit_first omit_last omit_count side4 detrended report_split anchor_start anchor_end anchor_status offset",
        rows,
    )


def native(out):
    groups = defaultdict(dict)
    for r in read(DATA, "regime_radii"):
        n = int(r["paired"])
        if n:
            groups[r["series"]][int(r["year"])] = (
                n,
                int(r["both"]) + int(r["archive_only"]),
                int(r["both"]) + int(r["native_only"]),
            )
    for r in read(DATA, "regime_hko"):
        groups["hko"][int(r["year"])] = (int(r["reports"]), None, int(r["marked"]))
    records = []
    for k, d in sorted(groups.items()):
        ys = longest(sorted(d))
        for col, name in [(1, "paired_archive"), (2, "native")]:
            if col == 1 and k == "hko":
                continue
            x = [ticks(100 * d[y][col] / d[y][0]) for y in ys]
            candidates = starts(ys, x)
            edge = starts(ys, x, 4)
            records.append(
                [
                    k,
                    name,
                    ys[0],
                    ys[-1],
                    sum(d[y][0] for y in ys),
                    next(iter(candidates), ""),
                    len(candidates),
                    next(iter(edge), ""),
                    int(max(abs(profile(x)))),
                ]
            )
    write(
        out,
        NAMES[4],
        "series source first last reports split maxima side4 statistic",
        records,
    )


def support(cells, out):
    rows = []
    for key, data in sorted(cells.items()):
        for minimum in (1, 3, 5, 10):
            valid = sorted(y for y, r in data.items() if r[0] >= minimum)
            ys = longest(valid)
            dates = starts(ys, [data[y][2] for y in ys]) if len(ys) >= 18 else []
            status = "short" if len(ys) < 18 else ("ok" if dates else "flat")
            rows.append(
                [
                    key,
                    minimum,
                    len(valid),
                    ys[0] if ys else "",
                    ys[-1] if ys else "",
                    len(ys),
                    status,
                    dates[0] if dates else "",
                    len(dates),
                ]
            )
    write(
        out,
        NAMES[5],
        "series minimum eligible first last years status split maxima",
        rows,
    )


def build(out):
    cells = series_data()
    summary = scan(cells, out)
    support(cells, out)
    native(out)
    compare(out, summary)
    payload = {k: read(out, k) for k in NAMES}
    (out / "breaks.js").write_text(
        "window.BREAKS=" + json.dumps(payload, separators=(",", ":")) + ";\n",
        newline="\n",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--audit", action="store_true", help="also run Rust and DuckDB checks"
    )
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        build(out)
        for k in NAMES:
            if (out / (k + ".csv")).read_bytes() != (DATA / (k + ".csv")).read_bytes():
                raise ValueError(k)
        if (out / "breaks.js").read_bytes() != (
            root / "public/assets/breaks.js"
        ).read_bytes():
            raise ValueError("breaks payload")
        if args.audit:
            from break_audit import verify

            dest = out / "rust.csv"
            subprocess.run(
                [
                    "cargo",
                    "run",
                    "--release",
                    "--locked",
                    "--offline",
                    "--",
                    "breaks",
                    str(DATA / "regime_annual.csv"),
                    str(dest),
                ],
                cwd=root,
                check=True,
            )
            verify(out, dest)
        print("PASS break profiles, randomizations, evidence comparison and explorer")


if __name__ == "__main__":
    main()
