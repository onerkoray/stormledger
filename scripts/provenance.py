"""An independent source-format check, without fuzzy matching or distance-based joins."""

import csv
import hashlib
import json
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from source import check, root, sha

LOCK = root / "data/jma.json"


def timestamp(s):
    yy = int(s[:2])
    return datetime.strptime(
        str(1900 + yy if yy >= 51 else 2000 + yy) + s[2:], "%Y%m%d%H"
    ).isoformat(" ")


def parse_jma(lines):
    remaining = 0
    for line in lines:
        if len(line) != 80:
            raise ValueError("unexpected record width")
        if line.startswith("66666 "):
            if remaining:
                raise ValueError("short JMA block")
            remaining = int(line[12:15])
            if remaining <= 0:
                raise ValueError("nonpositive block size")
            continue
        if not remaining or line[9:12] != "002":
            raise ValueError("invalid JMA block")
        remaining -= 1
        utc = timestamp(line[:8])
        if not "1980" <= utc[:4] <= "2024":
            continue
        point = (
            utc,
            int(line[15:18]),
            int(line[19:23]) % 3600,
            int(line[13]),
            int(line[24:28]),
            int(line[33:36].strip() or 0),
        )
        yield point
    if remaining:
        raise ValueError("truncated JMA file")


def load_jma(p):
    with zipfile.ZipFile(p) as z:
        entry = z.getinfo("bst_all.txt")
        if entry.file_size > 15000000:
            raise ValueError("unexpected archive size")
        reports = sorted(parse_jma(z.read(entry).decode("ascii").splitlines()))
    digest = hashlib.sha256(
        "".join(",".join(map(str, row)) + "\n" for row in reports).encode()
    ).hexdigest()
    return reports, digest


def locked_jma(p):
    meta = json.loads(LOCK.read_text())
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=p.parent) as t:
            f = Path(t) / "jma.zip"
            with (
                urllib.request.urlopen(meta["url"], timeout=120) as r,
                f.open("wb") as w,
            ):
                shutil.copyfileobj(r, w)
            rows, digest = load_jma(f)
            if digest != meta["canonical_sha256"]:
                raise ValueError("JMA historical fields changed")
            f.rename(p)
    rows, digest = load_jma(p)
    if digest != meta["canonical_sha256"] or len(rows) != meta["records"]:
        raise ValueError("unexpected JMA sample")
    print(
        "JMA check",
        "identical ZIP"
        if sha(p) == meta["sha256"]
        else "different container, identical analysis fields",
    )
    return rows


def tenths(x):
    v = Decimal(x) * 10
    if v != int(v):
        raise ValueError("unexpected sub-grid precision")
    return int(v)


def read_noaa(p):
    check(p)
    with p.open() as f:
        keys = f.readline().strip().split(",")
        wanted = [
            "SID",
            "ISO_TIME",
            "SEASON",
            "BASIN",
            "NATURE",
            "TRACK_TYPE",
            "IFLAG",
            "TOKYO_LAT",
            "TOKYO_LON",
            "TOKYO_GRADE",
            "TOKYO_PRES",
            "TOKYO_WIND",
        ]
        indices = [keys.index(k) for k in wanted]
        next(f)
        for line in f:
            r = line.split(",")
            sid, t, y, b, n, k, flags, lat, lon, g, pres, wind = (
                r[i].strip() for i in indices
            )
            if flags[1] not in "OVI":
                continue
            pos = (
                t,
                tenths(lat),
                tenths(lon) % 3600,
                int(g),
                int(pres or 0),
                int(wind or 0),
            )
            case = k == "main" and b == "WP" and n == "TS" and 1980 <= int(y) <= 2024
            yield pos, sid, int(y), k, case, case and flags[3] in "OVI"


def compare(native, archive):
    # Sets would silently drop multiplicity when two storms share a fix.
    a = Counter(native)
    b = Counter(archive)
    result = [sum(a.values()), sum(b.values())]
    for cols in [(0,), (0, 1, 2), (0, 1, 2, 3), (0, 1, 2, 3, 4), (0, 1, 2, 3, 4, 5)]:

        def project(data, cols=cols):
            return Counter(tuple(r[i] for i in cols) for r in data)

        result.append(sum((project(native) & project(archive)).values()))
    # No reuse of a position or intensity as a joining variable in this diagnostic.
    u = defaultdict(list)
    v = defaultdict(list)
    for x in native:
        u[x[0]].append(x)
    for x in archive:
        v[x[0]].append(x)
    solo = [
        (u[t][0], v[t][0]) for t in u.keys() & v.keys() if len(u[t]) == len(v[t]) == 1
    ]
    return [
        *result,
        len(solo),
        sum(x == y for x, y in solo),
        sum(x[1:3] != y[1:3] for x, y in solo),
        sum(x[4] != y[4] for x, y in solo),
        sum(x[5] != y[5] for x, y in solo),
    ]


def audit(ib, jma, folder):
    data = locked_jma(jma)
    noaa = list(read_noaa(ib))
    native = defaultdict(list)
    samples = defaultdict(list)
    for row in data:
        native[row[0][:4]].append(row)
    for row, _, _, track, _, paired in noaa:
        year = row[0][:4]
        if not "1980" <= year <= "2024":
            continue
        samples["all_tracks", year].append(row)
        if track == "main":
            samples["main", year].append(row)
        if paired:
            samples["case", year].append(row)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "source_agreement.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "scope",
                "year",
                "native",
                "archive",
                "utc",
                "position",
                "grade",
                "pressure",
                "full_match",
                "single",
                "single_full",
                "single_position_diff",
                "single_pressure_diff",
                "single_wind_diff",
            ]
        )
        for scope in ("all_tracks", "main", "case"):
            for y in map(str, range(1980, 2025)):
                w.writerow([scope, y, *compare(native[y], samples[scope, y])])
    return noaa


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
