"""Fixed-pair, fixed-basin sensitivity of centre separation to archive period."""

import csv
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def annual(pairs):
    tracks = defaultdict(list)
    with pairs.open() as f:
        for r in csv.DictReader(f):
            if (r["basin"], r["left"], r["right"]) == ("WP", "TOKYO", "HKO"):
                tracks[int(r["season"]), r["sid"]].append(float(r["position"]))
    seasons = defaultdict(list)
    for (year, _), values in tracks.items():
        seasons[year].append(statistics.fmean(values))
    if sorted(seasons) != list(range(1980, 2025)):
        raise ValueError("All 45 seasons required")
    return [(y, len(v), round(sum(v), 8)) for y, v in sorted(seasons.items())]


def ratio(group):
    return sum(x[2] for x in group) / sum(x[1] for x in group)


def contrast(series):
    early, late = series[:15], series[30:]
    rng = random.Random(6045)
    reps = sorted(
        ratio(rng.choices(late, k=15)) - ratio(rng.choices(early, k=15))
        for _ in range(20000)
    )
    drop = [
        ratio([s for s in late if s != row]) - ratio([s for s in early if s != row])
        for row in early + late
    ]
    equal = statistics.fmean(x[2] / x[1] for x in late) - statistics.fmean(
        x[2] / x[1] for x in early
    )
    return [
        f"{n:.4f}"
        for n in (
            ratio(early),
            ratio(series[15:30]),
            ratio(late),
            ratio(late) - ratio(early),
            equal,
            min(drop),
            max(drop),
            reps[499],
            reps[19499],
        )
    ]


def write(pairs, target):
    series = annual(pairs)
    with (target / "atlas_seasons.csv").open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["season", "storms", "sum_storm_means_km"])
        w.writerows(series)
    with (target / "atlas_contrast.csv").open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "basin",
                "pair",
                "early_km",
                "middle_km",
                "late_km",
                "delta_km",
                "equal_seasons_delta",
                "omit_min",
                "omit_max",
                "resample_p025",
                "resample_p975",
            ]
        )
        w.writerow(["WP", "TOKYO~HKO", *contrast(series)])


if __name__ == "__main__":
    write(*map(Path, sys.argv[1:]))
