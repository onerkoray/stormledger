"""Build storm-balanced cells, basin panels and a local-only map bundle."""

import base64
import csv
import gzip
import json
import math
import struct
import sys
import zipfile
from collections import defaultdict
from itertools import groupby, pairwise
from operator import itemgetter
from pathlib import Path

from source import download, root, sha

METRICS = ("position", "pressure", "wind", "motion")
HEADER = "metric,period,pair,area,west,south,storms,seasons,times,comparisons,mean_abs,sd_storm,mean_signed,mean_pooled"
LAND = json.loads((root / "data/land.json").read_text())


def areas(year, basin, lat, lon):
    start = 1980 + (int(year) - 1980) // 15 * 15
    grids = [("world", "", ""), (basin, "", "")]
    for step in (5, 10):
        grids.append(
            (
                str(step),
                math.floor(float(lon) % 360 / step) * step,
                min(90 - step, math.floor(float(lat) / step) * step),
            )
        )
    return [
        (period, *grid) for period in ("all", f"{start}-{start + 14}") for grid in grids
    ]


def summary(key, v):
    n, years, times, pairs, total, squares, signed, pooled = v
    count = years.bit_count()
    values = [""] * 4
    if n >= 10 and count >= 5:
        sd = math.sqrt(max(0, (squares - total * total / n) / (n - 1)))
        values = [f"{z:.4f}" for z in (total / n, sd, signed / n, pooled / pairs)]
        if key[2] == "all" or key[0] == "position":
            values[2] = ""
    return [*key, n, count, times, pairs, *values]


def reduce_rows(rows):
    # All summaries for one SID are finalized before the next SID enters the panel.
    totals = defaultdict(lambda: [0] * 8)
    seen = set()
    for sid, storm in groupby(rows, itemgetter(0)):
        if sid in seen:
            raise ValueError("split storm")
        seen.add(sid)
        buckets = defaultdict(lambda: [0] * 5)
        season = None
        for _, clock in groupby(storm, itemgetter(3)):
            event = list(clock)
            _, yr, basin, _, lat, lon = event[0][:6]
            if season and season != yr:
                raise ValueError("inconsistent season")
            season = yr
            scope = areas(yr, basin, lat, lon)
            for i, m in enumerate(METRICS, 8):
                pairs = [(r[6] + "~" + r[7], float(r[i])) for r in event if r[i]]
                if not pairs:
                    continue
                pooled = sum(abs(x) for _, x in pairs)
                records = [(pair, abs(x), x, 1, abs(x)) for pair, x in pairs]
                records.append(("all", pooled / len(pairs), 0, len(pairs), pooled))
                for period, area, west, south in scope:
                    for pair, absolute, signed, k, mass in records:
                        sub = buckets[m, period, pair, area, west, south]
                        sub[0] += 1
                        sub[1] += k
                        sub[2] += absolute
                        sub[3] += signed
                        sub[4] += mass
        for key, (times, k, absolute, raw, mass) in buckets.items():
            row = totals[key]
            value = absolute / times
            row[0] += 1
            row[1] |= 1 << (int(season) - 1980)
            row[2] += times
            row[3] += k
            row[4] += value
            row[5] += value**2
            row[6] += raw / times
            row[7] += mass
    for key in sorted(totals):
        yield summary(key, totals[key])


def land(archive):
    if not archive.exists():
        download(LAND["url"], archive, LAND["sha256"])
    if sha(archive) != LAND["sha256"]:
        raise ValueError("Land source mismatch")
    with zipfile.ZipFile(archive) as z:
        data = z.read(LAND["member"])
    parts = []
    off = 100
    while off < len(data):
        length = struct.unpack_from(">I", data, off + 4)[0] * 2
        rec = data[off + 8 : off + 8 + length]
        off += 8 + length
        if struct.unpack_from("<I", rec)[0] != 5:
            raise ValueError("polygon expected")
        n, k = struct.unpack_from("<II", rec, 36)
        indices = (*struct.unpack_from(f"<{n}I", rec, 44), k)
        xy = list(struct.iter_unpack("<dd", rec[44 + 4 * n :]))
        for a, b in pairwise(indices):
            parts.append("M" + " ".join(f"{x:.2f},{-y:.2f}" for x, y in xy[a:b]) + "Z")
    return "".join(parts)


def bundle(data, coast):
    payload = base64.b64encode(gzip.compress(data, compresslevel=6, mtime=0)).decode()
    return f'window.ATLAS="{payload}";\nwindow.COAST="{coast}";\n'


def build(pairs, archive, dest):
    import duckdb

    dest.mkdir(exist_ok=True, parents=True)
    csvfile = dest / "atlas.csv"
    with pairs.open() as f, csvfile.open("w", newline="") as w:
        w.write(HEADER + "\n")
        reader = csv.reader(f)
        next(reader)
        csv.writer(w, lineterminator="\n").writerows(reduce_rows(reader))
    (dest / "atlas.js").write_text(bundle(csvfile.read_bytes(), land(archive)))
    with duckdb.connect(config={"threads": "1"}) as db:
        db.read_csv(str(csvfile), header=True).write_parquet(
            str(dest / "atlas.parquet"), compression="zstd"
        )
    print(csvfile, sha(csvfile))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
