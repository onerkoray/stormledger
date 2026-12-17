"""Independent check by raw row, including omitted observations and distance."""

import math, sys, csv, itertools
from collections import Counter, defaultdict
from pathlib import Path
from datetime import datetime
from source import check, root

channels = "USA TOKYO CMA HKO KMA NEWDELHI REUNION BOM NADI WELLINGTON".split()


def xyz(r, c):
    lat, lon = (math.radians(float(r[c + "_" + d])) for d in ["LAT", "LON"])
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def audit(raw, folder):
    check(raw)
    coverage = defaultdict(Counter)
    sids = defaultdict(set)
    paired = defaultdict(set)
    peak = 0
    n = 0
    with (
        raw.open(newline="", encoding="ascii") as source,
        (folder / "pairs.csv").open(newline="") as result,
    ):
        reader = csv.DictReader(source)
        next(reader)
        rows = csv.DictReader(result)
        for i, r in enumerate(reader, 1):
            if not (
                r["TRACK_TYPE"] == "main"
                and r["NATURE"] == "TS"
                and 1980 <= int(r["SEASON"]) <= 2024
            ):
                continue
            sid, t = r["SID"], r["ISO_TIME"]
            datetime.fromisoformat(t)
            okay = {
                c: int(r[c + "_PRES"])
                for c, flag in zip(channels, r["IFLAG"])
                if flag in ("V", "O") and r[c + "_PRES"].strip()
            }
            k = r["SEASON"], r["BASIN"]
            g = coverage[k]
            g["times"] += 1
            g.update(okay.keys())
            sids[k].add(sid)
            if len(okay) < 2:
                g["one" if okay else "zero"] += 1
                continue
            paired[k].add(sid)
            g["paired_times"] += 1
            for a, b in itertools.combinations(okay, 2):
                row = next(rows, None)
                n += 1
                x, y = okay[a], okay[b]
                d = (
                    2
                    * 6371.0088
                    * math.asin(min(1, math.dist(xyz(r, a), xyz(r, b)) / 2))
                )
                flag = "".join(r["IFLAG"][channels.index(c)] for c in (a, b))
                expected = [
                    sid,
                    k[0],
                    k[1],
                    r["NAME"].strip(),
                    t,
                    a,
                    b,
                    str(x - y),
                    flag,
                    r["USA_AGENCY"].strip() if a == "USA" else "",
                    str(int(min(x, y) <= 950 < max(x, y))),
                ]
                if row is None:
                    raise ValueError("truncated output")
                gap = abs(d - float(row.pop("km")))
                if list(row.values()) != expected or not gap <= 0.000500001:
                    raise ValueError((sid, t, row, expected, d))
                peak = max(peak, gap)
        if next(rows, None) is not None:
            raise ValueError("unexpected comparisons")
    with (folder / "coverage.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            key = row.pop("season"), row.pop("basin")
            g = coverage.pop(key)
            g["storms"] = len(sids[key])
            g["paired_storms"] = len(paired[key])
            if set(row) != set(
                channels
                + ["times", "zero", "one", "paired_times", "storms", "paired_storms"]
            ) or any(int(x) != g[name] for name, x in row.items()):
                raise ValueError((key, row, g))
    if coverage or (i, n) != (312595, 167928):
        raise ValueError("edition coverage mismatch")
    print(
        f"PASS {i:,} source rows, {n:,} pair rows and all coverage cells. Max distance discrepancy {peak:.10f} km."
    )


if __name__ == "__main__":
    audit(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else root / "data")
