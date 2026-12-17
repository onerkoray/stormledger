"""Independent Python reference for the SQL panel, including direct CSV decoding."""

from collections import Counter, defaultdict
import csv, math, json, sys
from pathlib import Path
from source import root, sha


def require(test, key):
    if not test:
        raise ValueError(key)


def direct(path, new):
    sources = "USA TOKYO CMA HKO NEWDELHI REUNION BOM NADI WELLINGTON".split()
    if new:
        sources.insert(4, "KMA")
    with path.open(encoding="ascii") as f:
        h = f.readline().rstrip().split(",")
        next(f)
        cols = [(k, h.index(k + "_WIND"), h.index(k + "_PRES")) for k in sources]
        for line in f:
            row = line.rstrip("\n").split(",")
            if row[13] != "main" or not 1851 <= int(row[1]) <= 2022:
                continue
            for flag, (code, i, j) in zip(row[16], cols):
                if flag not in "OV":
                    continue
                a, b = (int(row[idx].strip() or 0) for idx in (i, j))
                if code == "CMA" and a == 17:
                    a = 0
                if max(a, b) <= 0:
                    continue
                yield (
                    (row[0], row[1], row[3], row[17] if code == "USA" else code),
                    row[6],
                    (max(a, 0), max(b, 0)),
                )


def earlier(path):
    with path.open() as f:
        counts = Counter((r[0], r[3], r[5]) for r in csv.reader(f))
    with path.open() as f:
        next(f)
        for sid, y, basin, t, _, code, a, b in csv.reader(f):
            if counts[(sid, t, code)] != 1:
                continue
            yield (sid, y, basin, code), t, (float(a or 0), float(b or 0))


def group(it):
    data = defaultdict(dict)
    for k, t, v in it:
        require(t not in data[k], (k, t))
        data[k][t] = v
    return data


def coverage(tag, side, left, right, stop):
    # Decide which successive key requirement first prevents a match.
    scope = defaultdict(set)
    seasons = set()
    sids = set()
    for (sid, y, area, code), reports in right.items():
        if int(y) > stop:
            continue
        sids.add(sid)
        seasons.add((sid, y))
        scope[sid, y, area].update(reports)
    counts = Counter()
    for k, reports in left.items():
        sid, y, area, code = k
        if int(y) > stop:
            continue
        for t, val in reports.items():
            other = right.get(k, {}).get(t)
            for j, metric in enumerate(["wind", "pressure"]):
                if not val[j] or (other and other[j]):
                    continue
                if sid not in sids:
                    why = "sid"
                elif (sid, y) not in seasons:
                    why = "season"
                elif (sid, y, area) not in scope:
                    why = "basin"
                elif t not in scope[sid, y, area]:
                    why = "utc"
                elif not other:
                    why = "provider"
                else:
                    why = "field"
                counts[tag, side, metric, area, code, why] += 1
    return counts


def compare(tag, a, b, stop):
    events = {}
    groups = {}
    for k in a.keys() | b.keys():
        if int(k[1]) > stop:
            continue
        for j, m in enumerate(("wind", "pressure")):
            full = (tag, *k, m)
            x = {t: v[j] for t, v in a.get(k, {}).items() if v[j]}
            y = {t: v[j] for t, v in b.get(k, {}).items() if v[j]}
            if not (x or y):
                continue
            shared = x.keys() & y.keys()
            floor = lambda z: math.floor(z + 0.5)

            def cat(z):
                return int(z >= 64 if j == 0 else z <= 950)

            grid = 0
            for t in shared:
                l, r = floor(x[t]), floor(y[t])
                if l != r:
                    events[full + (t,)] = (r - l, cat(r) - cat(l))
                elif x[t] != y[t]:
                    grid += 1
            extreme = min if j else max

            def gap(u, v):
                return (
                    extreme(floor(y[t]) for t in v) - extreme(floor(x[t]) for t in u)
                    if u and v
                    else None
                )

            groups[full] = (
                len(x) - len(shared),
                len(y) - len(shared),
                len(shared),
                grid,
                gap(shared, shared),
                gap(x, y),
            )
    with (root / "data/revision_panel.csv").open() as f:
        for r in csv.DictReader(f):
            if r["transition"] != tag:
                continue
            k = tuple(r.values())[:6]
            require(
                groups.pop(k)
                == tuple(
                    int(r[n]) if r[n] else None
                    for n in (
                        "old_only",
                        "new_only",
                        "matched",
                        "grid_equal",
                        "common_extreme",
                        "total_extreme",
                    )
                ),
                k,
            )
    with (root / "data/revision_events.csv").open() as f:
        for r in csv.DictReader(f):
            if r["transition"] != tag:
                continue
            k = tuple(r.values())[:7]
            require(events.pop(k) == (int(r["delta"]), int(r["crossing"])), k)
    require(not groups and not events, "incomplete tables")
    print(
        "PASS independent matching, support, extreme changes, grid and crossings",
        tag,
        flush=True,
    )

    return coverage(tag, "earlier", a, b, stop) + coverage(tag, "later", b, a, stop)


def audit(src):
    ref = json.loads((root / "data/editions.json").read_text())
    for k, file in [
        ("v04r00", "r00.csv"),
        ("v04r01", "r01.csv"),
        ("v03r09", "v03r09.csv"),
    ]:
        require(
            sha(src / file)
            == ref[k]["normalized_sha256" if k == "v03r09" else "sha256"],
            k,
        )
    middle = group(direct(src / "r00.csv", False))
    counts = compare("modern", middle, group(direct(src / "r01.csv", True)), 2022)
    counts += compare("legacy", group(earlier(src / "v03r09.csv")), middle, 2015)

    target = src / "revision_support.csv"
    with target.open("w", newline="", encoding="ascii") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("transition side metric basin provider unmatched_at reports".split())
        for key in sorted(counts):
            w.writerow([*key, counts[key]])
    published = root / "data" / target.name
    if published.exists():
        require(sha(published) == sha(target), "one-sided audit")
    print("PASS one-sided classification", sum(counts.values()))


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
