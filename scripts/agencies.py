"""Independent public-source reconciliation. Never infer a closest track."""

import csv
import json
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from provenance import locked_jma, read_noaa
from source import download, fetch, root, sha

SOURCES = json.loads((root / "data/agency_sources.json").read_text())["inputs"]
START = {"HKO": 1985, "REU": 1987, "ATL": 1980, "PAC": 1980}
TABLES = ["agency_annual", "agency_totals", "dual_annual", "dual_windows"]
COLUMNS = "native archive shared native_only archive_only exact different same_position same_pressure same_wind comparable complete_exact tenth_exact single single_exact single_location_diff single_pressure_diff single_wind_diff single_missing_diff"
DUAL = "clocks tokyo hko both neither storms storm_sum kept_storms kept_sum"


def get_file(folder, meta):
    p = folder / meta["file"]
    if not p.exists():
        with tempfile.TemporaryDirectory(dir=folder) as td:
            temp = Path(td) / "download"
            download(meta["url"], temp, meta["sha256"])
            temp.rename(p)
    if p.stat().st_size != meta["bytes"] or sha(p) != meta["sha256"]:
        raise ValueError(f"Input changed: {p.name}")
    return p


def hundredths(s):
    x = Decimal(s) * 100
    if not x.is_finite() or int(x) != x:
        raise ValueError("sub-grid value")
    return int(x)


def point(t, code, x, y, p, w):
    if not (-9000 <= x <= 9000 and -18000 <= y <= 36000):
        raise ValueError("coordinate")
    if p != -1 and not 800 <= p <= 1100:
        raise ValueError("pressure")
    if w != -1 and not 0 <= w <= 300:
        raise ValueError("wind")
    return t.isoformat(" "), code, x, y % 36000, p, w


def hko(lines):
    r = csv.reader(lines)
    for _ in range(3):
        next(r)
    header = next(r)
    if len(header) != 12 or "0.01" not in header[6] or "knot" not in header[9]:
        raise ValueError("HKO schema")
    for row in r:
        if len(row) != 12:
            raise ValueError("HKO width")
        yield point(datetime(*map(int, row[1:5])), "_", *map(int, row[6:10]))


def reunion(lines):
    for r in csv.DictReader(lines, delimiter=";"):
        yield point(
            datetime.fromisoformat(r["dat"]),
            "_",
            hundredths(r["lat"]),
            hundredths(r["lon"]),
            int(r["pression"] or -1),
            int(r["ventmax"] or -1),
        )


def hemisphere(s, axis):
    if s[-1] not in axis:
        raise ValueError("hemisphere")
    return hundredths(s[:-1]) * (1 if s[-1] == axis[0] else -1)


def hurdat(lines):
    left = 0
    for row in csv.reader(lines, skipinitialspace=True):
        if len(row) == 4:
            if left:
                raise ValueError("incomplete HURDAT block")
            code = row[0].strip()
            left = int(row[2])
            if (
                code[:2] not in ("AL", "EP", "CP")
                or len(code) != 8
                or not code[2:].isdigit()
                or left <= 0
            ):
                raise ValueError("HURDAT header")
        else:
            if not left or len(row) != 21:
                raise ValueError("HURDAT width or block")
            left -= 1
            if int(row[0][:4]) < 1980:
                continue
            t = datetime.strptime(row[0] + row[1], "%Y%m%d%H%M")
            p, w = int(row[7]), int(row[6])
            yield point(
                t,
                code,
                hemisphere(row[4], "NS"),
                hemisphere(row[5], "EW"),
                -1
                if p == -999
                or (p == 0 and t == datetime(2024, 8, 19, 6) and code == "CP012024")
                else p,
                -1 if w == -99 else w,
            )
    if left:
        raise ValueError("truncated HURDAT file")


def native(folder):
    sources = defaultdict(list)
    for m in SOURCES:
        k = m["feed"]
        with get_file(folder, m).open(encoding="utf-8-sig", newline="") as f:
            for r in {"HKO": hko, "REU": reunion, "ATL": hurdat, "PAC": hurdat}[k](f):
                year = int(r[0][:4])
                if START[k] <= year <= 2024:
                    sources[k, year].append(r)
    return sources


def channels(path):
    sources = defaultdict(list)
    focal = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            t = row["utc"]
            r = (t, row["code"], *[int(row[k]) for k in ("lat", "lon", "p", "w")])
            sources[row["feed"], int(t[:4])].append(r)
            if row["case_km"]:
                key = (row["sid"], t)
                if key in focal:
                    raise ValueError("duplicate case")
                focal[key] = (int(row["season"]), float(row["case_km"]), r)
    return sources, focal


def grid(n):
    return (1 if n >= 0 else -1) * ((abs(n) + 5) // 10)


def intersection(a, b, project):
    return sum((Counter(map(project, a)) & Counter(map(project, b))).values())


def summary(a, b):
    def ids(r):
        return r[:2]

    def complete(r):
        return -1 not in r[4:]

    def rounded(r):
        return (*ids(r), grid(r[2]), grid(r[3]) % 3600, *r[4:])

    shared = intersection(a, b, ids)
    exact = intersection(a, b, tuple)
    ca = [r for r in a if complete(r)]
    cb = [r for r in b if complete(r)]
    na, nb = Counter(map(ids, a)), Counter(map(ids, b))
    singles = {ids(r): r for r in a if na[ids(r)] == nb[ids(r)] == 1}
    pairs = [(singles[ids(r)], r) for r in b if ids(r) in singles]
    return [
        len(a),
        len(b),
        shared,
        len(a) - shared,
        len(b) - shared,
        exact,
        shared - exact,
        intersection(a, b, lambda r: r[:4]),
        intersection(
            [r for r in a if r[4] != -1],
            [r for r in b if r[4] != -1],
            lambda r: (*ids(r), r[4]),
        ),
        intersection(
            [r for r in a if r[5] != -1],
            [r for r in b if r[5] != -1],
            lambda r: (*ids(r), r[5]),
        ),
        intersection(ca, cb, ids),
        intersection(ca, cb, tuple),
        intersection(a, b, rounded),
        len(pairs),
        sum(x == y for x, y in pairs),
        sum(x[2:4] != y[2:4] for x, y in pairs),
        *[sum(x[j] != y[j] and min(x[j], y[j]) >= 0 for x, y in pairs) for j in (4, 5)],
        sum(any((x[j] == -1) != (y[j] == -1) for j in (4, 5)) for x, y in pairs),
    ]


def write(folder, name, head, rows):
    with (folder / (name + ".csv")).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head.split())
        w.writerows(rows)


def dual(raw, jma, nat, arc, focal, out):
    original = Counter(locked_jma(jma))
    hk = Counter(r for (k, _), rows in nat.items() if k == "HKO" for r in rows)
    copies = Counter(r for (k, _), rows in arc.items() if k == "HKO" for r in rows)
    # A single tuple cannot be assigned arbitrarily to two distinct sample rows.
    by = defaultdict(lambda: defaultdict(list))
    for v, s, y, _, _, paired in read_noaa(raw):
        if not paired or not 1985 <= y <= 2024 or not "1985" <= v[0][:4] <= "2024":
            continue
        sy, km, r = focal.pop((s, v[0]))
        if y != sy:
            raise ValueError("season mismatch")
        by[y][s].append((km, original[v] == 1, copies[r] == hk[r] == 1))
    if focal:
        raise ValueError("unresolved case")
    stats = []
    for year, storms in sorted(by.items()):
        events = [event for values in storms.values() for event in values]

        def sums(strict, storms=storms):
            groups = [
                [x for x, a, b in entries if not strict or (a and b)]
                for entries in storms.values()
            ]
            vals = [sum(g) / len(g) for g in groups if g]
            return [len(vals), f"{sum(vals):.10f}"]

        stats.append(
            [
                year,
                len(events),
                sum(a for _, a, b in events),
                sum(b for _, a, b in events),
                sum(a and b for _, a, b in events),
                sum(not a and not b for _, a, b in events),
                *sums(False),
                *sums(True),
            ]
        )
    write(out, "dual_annual", "year " + DUAL, stats)


def read(folder, name):
    with (folder / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def replay(folder, out):
    rows = read(folder, "agency_annual")
    totals = []
    for k, lo in START.items():
        rs = [r for r in rows if r["feed"] == k]
        if [int(r["year"]) for r in rs] != list(range(lo, 2025)):
            raise ValueError("year coverage")
        totals.append(
            [k, lo, 2024, *[sum(int(r[c]) for r in rs) for c in COLUMNS.split()]]
        )
    write(out, "agency_totals", "feed start end " + COLUMNS, totals)
    annual = read(folder, "dual_annual")
    windows = []
    for lo, hi in [
        (1985, 1994),
        (1995, 2009),
        (2010, 2024),
        (1986, 1998),
        (1999, 2011),
        (2012, 2024),
    ]:
        rs = [r for r in annual if lo <= int(r["year"]) <= hi]
        d = {k: sum(float(r[k]) for r in rs) for k in DUAL.split()}
        windows.append(
            [
                lo,
                hi,
                *[
                    int(d[k])
                    for k in (
                        "clocks",
                        "tokyo",
                        "hko",
                        "both",
                        "neither",
                        "storms",
                        "kept_storms",
                    )
                ],
                f"{d['storm_sum'] / d['storms']:.6f}",
                f"{d['kept_sum'] / d['kept_storms']:.6f}",
            ]
        )
    write(
        out,
        "dual_windows",
        "start end clocks tokyo hko both neither storms kept_storms raw_km kept_km",
        windows,
    )
    payload = {n: read(folder if n.endswith("annual") else out, n) for n in TABLES}
    (out / "agencies.js").write_text(
        "window.AGENCIES=" + json.dumps(payload, separators=(",", ":")) + ";\n"
    )


def build(folder, raw, channel_file, out):
    out.mkdir(exist_ok=True, parents=True)
    nat = native(folder)
    arc, focal = channels(channel_file)
    result = []
    for k, lo in START.items():
        for y in range(lo, 2025):
            result.append([k, y, *summary(nat[k, y], arc[k, y])])
    write(out, "agency_annual", "feed year " + COLUMNS, result)
    dual(raw, folder / "jma.zip", nat, arc, focal, out)
    replay(out, out)


def main():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        if len(sys.argv) == 1:
            replay(root / "data", out)
        elif len(sys.argv) == 3 and sys.argv[1] == "--sources":
            folder = Path(sys.argv[2]).resolve()
            raw = folder / "ibtracs.csv"
            fetch(raw)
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
            build(folder, raw, c, out)
            from agency_audit import verify

            verify(folder, out)
        else:
            raise SystemExit(
                "Usage: python scripts/agencies.py [--sources PRIVATE_CACHE]"
            )
        for file in [*out.glob("*.csv"), out / "agencies.js"]:
            if file.name == "channels.csv":
                continue
            path = (
                root
                / ("data" if file.suffix == ".csv" else "public/assets")
                / file.name
            )
            if file.read_bytes() != path.read_bytes():
                raise ValueError("replay mismatch " + file.name)
        print("PASS agency reconciliation and two-source sensitivity")


if __name__ == "__main__":
    main()
