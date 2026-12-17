"""Offline checks using only public derived data."""

import csv, base64, gzip, statistics, math
from collections import defaultdict
from source import root
from wind import rank, bounds, tau, strategies


def check(condition, tag):
    if not condition:
        raise ValueError(tag)


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verify_wind():
    data = root / "data"
    raw = (root / "public/assets/wind.js").read_text()
    payload = gzip.decompress(
        base64.b64decode(
            raw.removeprefix('window.WIND="').removesuffix('";\n'), validate=True
        )
    )
    check(
        payload
        == b"\n".join(
            (data / f"wind_{key}.csv").read_bytes()
            for key in ["scope", "estimates", "ranks"]
        ),
        "browser wind data",
    )
    scope = rows(data / "wind_scope.csv")
    check(
        len(scope) == 156
        and sum(int(r["matches"]) for r in scope if r["sample"] == "all") == 211501,
        "scope",
    )

    def key(r):
        return tuple(r[k] for k in ["sample", "basin", "left", "right"])

    expected = {key(r): r for r in scope if int(r["storms"]) >= 30}
    groups = defaultdict(list)
    for r in rows(data / "wind_ranks.csv"):
        groups[key(r)].append(r)
    est = {(key(r), r["scenario"]): r for r in rows(data / "wind_estimates.csv")}
    check(set(groups) == set(expected) and len(est) == 76, "missing group")
    for k, items in groups.items():
        s = expected[k]
        n = len(items)
        check(
            len({r["sid"] for r in items}) == n == int(s["storms"])
            and sum(int(r["n"]) for r in items) == int(s["matches"]),
            k,
        )
        x, y = ([-float(r[name]) for r in items] for name in ["rank_a", "rank_b"])
        rx, sx = rank(x)
        ry, sy = rank(y)
        check(rx == [-v for v in x] and ry == [-v for v in y], k)
        lo, hi = bounds(sx, sy)
        metrics = [
            tau(rx, ry),
            statistics.correlation(rx, ry),
            sum(map(min, sx, sy)) / 10,
            statistics.median(abs(a - b) for a, b in zip(rx, ry)),
            lo,
            hi,
        ]
        for mode, factor in strategies(k[0], int(s["left_min"]), int(s["right_min"])):
            cell = est.pop((k, mode))
            check((cell["storms"], cell["matches"]) == (s["storms"], s["matches"]), k)
            for col, v in zip(
                "tau_b spearman top10_overlap median_rank_gap min_shared10 max_shared10".split(),
                metrics,
            ):
                check(abs(float(cell[col]) - v) < 0.000000501, (k, col))
            if factor is None:
                check(
                    all(
                        cell[c] == ""
                        for c in "mean_gap_kt mae_kt boot_low boot_high left_only_64 right_only_64".split()
                    ),
                    k,
                )
            else:
                check(
                    float(cell["mae_kt"]) >= abs(float(cell["mean_gap_kt"]))
                    and float(cell["boot_low"]) <= float(cell["boot_high"]),
                    k,
                )
                check(
                    0 <= int(cell["left_only_64"]) + int(cell["right_only_64"]) <= n, k
                )
    check(not est, "unexpected estimates")
    print(
        "PASS all wind rank rows, ties, summary scope, scenarios and local browser data"
    )


if __name__ == "__main__":
    verify_wind()
