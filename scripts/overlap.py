"""WP matched support analysis, paired at the same clock within each SID."""

from pathlib import Path
from collections import defaultdict
from statistics import fmean
from build import cluster
import csv, sys
from source import root


def overlap(source):
    keys = [("TOKYO", "CMA"), ("TOKYO", "HKO"), ("CMA", "HKO")]
    times = defaultdict(dict)
    with source.open() as f:
        for r in csv.DictReader(f):
            pair = r["left"], r["right"]
            if r["basin"] == "WP" and pair in keys:
                cell = times[r["sid"], r["utc"]]
                if pair in cell:
                    raise ValueError("duplicate")
                cell[pair] = r
    result = []
    for mode in ("all", "strict"):
        storms = defaultdict(list)
        for (sid, t), cell in times.items():
            if len(cell) != 3:
                continue
            if mode == "strict" and any(
                x["flags"] != "OO" or float(x["km"]) > 100 for x in cell.values()
            ):
                continue
            a, b, c = [int(cell[k]["delta_hpa"]) for k in keys]
            if b != a + c:
                raise ValueError((sid, t, "triangle fails to close"))
            storms[sid].append((abs(a), abs(b), abs(c), abs(b) - abs(a)))
        for i, label in enumerate(
            ["Tokyo_CMA", "Tokyo_HKO", "CMA_HKO", "Tokyo_HKO_minus_Tokyo_CMA"]
        ):
            values = [fmean(x[i] for x in storms[s]) for s in sorted(storms)]
            result.append(
                [
                    mode,
                    label,
                    len(values),
                    sum(map(len, storms.values())),
                    round(fmean(values), 4),
                    *cluster(values),
                ]
            )
    return result


if __name__ == "__main__":
    rows = overlap(Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data/pairs.csv")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        "mode,measure,storms,matched_times,estimate_hpa,boot_low,boot_high".split(",")
    )
    out.writerows(rows)
