"""Independent spherical calculation, direct CSV decoding and one-to-one replay."""

from collections import defaultdict
from itertools import product
from statistics import median
from math import atan2, cos, sin, radians, hypot, ceil
import sys, json
from pathlib import Path
from source import root, sha
from identity import read
from revision_audit import require, direct


def tracks(path):
    coords = defaultdict(dict)
    points = defaultdict(list)
    with path.open() as f:
        next(f)
        next(f)
        for line in f:
            r = line.split(",", 14)
            if r[13] != "main" or not "1851" <= r[1] <= "2022":
                continue
            sid, t = r[0], r[6]
            if t[11:] in ("00:00:00", "06:00:00", "12:00:00", "18:00:00"):
                coords[sid][t] = radians(float(r[8])), radians(float(r[9])), r[7]
                points[t].append(sid)
    return coords, points


def dist(l, r):
    a, b, _ = l
    c, d, _ = r
    x = cos(c) * sin(d - b)
    y = cos(a) * sin(c) - sin(a) * cos(c) * cos(d - b)
    z = sin(a) * sin(c) + cos(a) * cos(c) * cos(d - b)
    return 6371.0088 * atan2(hypot(x, y), z)


def audit(folder):
    folder = Path(folder)
    ref = json.loads((root / "data/editions.json").read_text())
    replay = list(read(root / "data", "replay"))
    positions = []
    values = []
    for i, k in enumerate(["old_sid", "new_sid"]):
        path = folder / f"r0{i}.csv"
        require(sha(path) == ref[f"v04r0{i}"]["sha256"], path)
        positions.append(tracks(path))
        wanted = {r[k] for r in replay}
        reports = defaultdict(dict)
        for (sid, y, basin, provider), t, v in direct(path, bool(i)):
            if sid not in wanted:
                continue
            for j, m in enumerate(["wind", "pressure"]):
                if v[j]:
                    reports[sid, m][y, basin, t, provider] = v[j]
        values.append(reports)
    (a, ta), (b, tb) = positions
    pairs = {pair for t in ta.keys() & tb.keys() for pair in product(ta[t], tb[t])}
    for r in read(root / "data", "geometry"):
        l, h = r["old_sid"], r["new_sid"]
        pairs.remove((l, h))
        x, y = a[l], b[h]
        ts = x.keys() & y.keys()
        vs = sorted(dist(x[t], y[t]) for t in ts)
        require(
            len(ts) == int(r["common"])
            and (min(ts), max(ts)) == (r["first"], r["last"]),
            r,
        )
        require(sum(x[t][2] != y[t][2] for t in ts) == int(r["nature_changes"]), r)
        for key, v in [
            ("median_km", median(vs)),
            ("p90_km", vs[ceil(0.9 * len(vs)) - 1]),
        ]:
            require(abs(v - float(r[key])) <= 0.0000501, r)
    require(not pairs, "missing simultaneous pairs")
    for r in replay:
        x, y = (
            values[0][r["old_sid"], r["metric"]],
            values[1][r["new_sid"], r["metric"]],
        )
        ds = [y[k] - x[k] for k in x.keys() & y.keys()]
        require(
            [
                len(x),
                len(y),
                len(ds),
                sum(d != 0 for d in ds),
                sum(ds),
                sum(map(abs, ds)),
            ]
            == [
                int(r[k])
                for k in ("earlier", "later", "matched", "changed", "net", "absolute")
            ],
            r,
        )
    print(
        "PASS complete clock pairing, independent spherical distances, nature codes and replay values"
    )


if __name__ == "__main__":
    audit(sys.argv[1])
