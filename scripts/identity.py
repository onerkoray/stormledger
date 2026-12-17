"""Frozen SID audit. Never modify the Phase 4 matching key or estimates."""

from pathlib import Path
from collections import Counter, defaultdict
import csv, sys, base64, gzip, json, subprocess, tempfile
from source import root, sha
from editions import stage, checked

LEVELS = {
    "strict": (6, 25, 75, 75),
    "central": (4, 50, 125, 60),
    "wide": (3, 100, 200, 40),
}
PUBLIC = ("edges", "cases", "replay", "checks")
SIDES = ("earlier", "later")


def read(folder, stem):
    with (folder / ("identity_" + stem + ".csv")).open(encoding="ascii") as f:
        yield from csv.DictReader(f)


def save(folder, stem, rows):
    with (folder / ("identity_" + stem + ".csv")).open(
        "w", encoding="ascii", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def passes(r, level):
    n, med, tail, pct = LEVELS[level]
    return (
        int(r["common"]) >= n
        and 100 * int(r["common"]) >= pct * min(int(r["old_n"]), int(r["new_n"]))
        and float(r["median_km"]) <= med
        and float(r["p90_km"]) <= tail
    )


def key(r):
    return r["old_sid"], r["new_sid"]


def decide(a, b, r, central, wide, retained):
    if a == b:
        return "same_sid"
    if r["grade"] == "wide":
        return "wide_only"
    if central[0][a] > 1 and central[1][b] > 1:
        return "complex"
    if central[0][a] > 1:
        return "split"
    if central[1][b] > 1:
        return "merge"
    if retained:
        return "reserved"
    if wide[0][a] > 1 or wide[1][b] > 1:
        return "rival"
    return {"same": "corroborated", "missing": "geometry"}.get(r["atcf"], "code_review")


def classify(folder, tracks):
    degrees = {s: (Counter(), Counter()) for s in LEVELS}
    keep = []
    stats = Counter()
    for r in read(folder, "geometry"):
        a, b = key(r)
        l, h = tracks["earlier", a], tracks["later", b]
        r.update(
            old_n=l["points"],
            new_n=h["points"],
            old_name=l["name"],
            new_name=h["name"],
            old_area=l["basins"],
            new_area=h["basins"],
            season=h["season"],
        )
        r["grade"] = "outside"
        cohort = "same_sid" if a == b else "different_sid"
        stats[cohort, "all"] += 1
        for level, (left, right) in degrees.items():
            if passes(r, level):
                left[a] += 1
                right[b] += 1
                stats[cohort, level] += 1
                if r["grade"] == "outside":
                    r["grade"] = level
        if r["grade"] != "outside" or a == b:
            keep.append(r)
    left = {r["old_sid"] for r in keep if r["old_sid"] != r["new_sid"]}
    right = {r["new_sid"] for r in keep if r["old_sid"] != r["new_sid"]}
    edges = []
    for r in keep:
        a, b = key(r)
        if a == b and a not in left and b not in right:
            continue
        status = decide(
            a,
            b,
            r,
            degrees["central"],
            degrees["wide"],
            ("later", a) in tracks or ("earlier", b) in tracks,
        )
        r.update(
            status=status,
            out_degree=degrees["central"][0][a],
            in_degree=degrees["central"][1][b],
        )
        edges.append(r)
    checks = [
        dict(cohort=c, **{s: stats[c, s] for s in ["all", *LEVELS]})
        for c in ["same_sid", "different_sid"]
    ]
    return edges, checks


def exposure():
    counts = defaultdict(Counter)
    with (root / "data/revision_panel.csv").open() as f:
        for r in csv.DictReader(f):
            if r["transition"] != "modern":
                continue
            for side, field in (("earlier", "old_only"), ("later", "new_only")):
                counts[side, r["sid"]][r["metric"]] += int(r[field]) + int(r["matched"])
    return {k: v for k, v in counts.items() if sum(v.values())}


def assign(edges, tracks, counts):
    linked = defaultdict(list)
    for r in edges:
        a, b = key(r)
        if a != b:
            linked["earlier", a].append(r)
            linked["later", b].append(r)
    cases = []
    for (s, sid), values in sorted(counts.items()):
        other = "earlier" if s == "later" else "later"
        if (other, sid) in counts:
            continue
        t = tracks[s, sid]
        matches = linked[s, sid]
        active = [r for r in matches if r["grade"] != "wide"]
        if (other, sid) in tracks:
            st = "eligibility"
        elif len(active) > 1:
            st = "complex"
        elif active:
            edge = active[0]
            st = edge["status"]
            opposite = edge["new_sid" if s == "earlier" else "old_sid"]
            if st in ("corroborated", "geometry") and (other, opposite) not in counts:
                st = "no_reports"
        elif matches:
            st = "wide_only"
        else:
            st = "role_only" if t["other_role"] else "unresolved"
        cases.append(
            dict(
                side=s,
                sid=sid,
                season=t["season"],
                basins=t["basins"],
                name=t["name"],
                status=st,
                other_role=t["other_role"],
                wind=values["wind"],
                pressure=values["pressure"],
                candidates=len(matches),
            )
        )
    return cases


def derive(folder, out):
    tracks = {(r["side"], r["sid"]): r for r in read(folder, "tracks")}
    edges, checks = classify(folder, tracks)
    cases = assign(edges, tracks, exposure())
    for name, rs in [("checks", checks), ("cases", cases), ("edges", edges)]:
        save(out, name, rs)
    return cases, edges


def samples(path, targets):
    sets = defaultdict(dict)
    with path.open() as f:
        for r in csv.DictReader(f):
            sid = r["sid"]
            if sid not in targets or int(r["season"]) > 2022:
                continue
            for metric in ("wind", "pressure"):
                if not r[metric]:
                    continue
                k = r["season"], r["basin"], r["utc"], r["provider"]
                d = sets[sid, metric]
                if k in d:
                    raise ValueError(("duplicate", k))
                d[k] = int(r[metric])
    return sets


def replay(src, cases, edges):
    ids = {r["sid"] for r in cases if r["status"] in ("corroborated", "geometry")}
    old, new = [samples(src / (tag + ".csv"), ids) for tag in ("v04r00", "v04r01")]
    for edge in edges:
        a, b = key(edge)
        if edge["status"] not in ("corroborated", "geometry") or not {a, b} <= ids:
            continue
        for m in ("wind", "pressure"):
            x, y = old[a, m], new[b, m]
            common = x.keys() & y.keys()
            if not (x or y):
                continue
            delta = [y[t] - x[t] for t in common]
            yield dict(
                old_sid=a,
                new_sid=b,
                status=edge["status"],
                grade=edge["grade"],
                metric=m,
                earlier=len(x),
                later=len(y),
                matched=len(delta),
                changed=sum(i != 0 for i in delta),
                net=sum(delta),
                absolute=sum(map(abs, delta)),
            )


def bundle(folder):
    parts = [
        (folder / ("identity_" + s + ".csv")).read_bytes()
        for s in (*PUBLIC[:3], "nature")
    ]
    return (
        b'window.IDENTITIES="'
        + base64.b64encode(gzip.compress(b"\n".join(parts), mtime=0))
        + b'";\n'
    )


def nature(src, out):
    """Compare the aggregate NATURE label on all identical synoptic clocks."""

    def labels(path):
        by_sid = defaultdict(dict)
        with path.open() as f:
            next(f)
            next(f)
            for line in f:
                row = line.split(",", 14)
                if (
                    row[13] == "main"
                    and "1851" <= row[1] <= "2022"
                    and row[6][11:] in ("00:00:00", "06:00:00", "12:00:00", "18:00:00")
                ):
                    by_sid[row[0]][row[6]] = row[7].strip()
        return by_sid

    a, b = [labels(src / f"r0{i}.csv") for i in range(2)]
    matrix = Counter()
    candidates = {key(r) for r in read(out, "replay")}
    for cohort, links in [
        ("same_sid", [(sid, sid) for sid in a.keys() & b.keys()]),
        ("candidate", candidates),
    ]:
        for l, h in links:
            for t in a[l].keys() & b[h].keys():
                matrix[cohort, a[l][t], b[h][t]] += 1
    save(
        out,
        "nature",
        [
            dict(cohort=k, old_label=x, new_label=y, clocks=n)
            for (k, x, y), n in sorted(matrix.items())
        ],
    )


def build(src, out):
    cases, edges = derive(out, out)
    save(out, "replay", list(replay(src, cases, edges)))
    nature(src, out)
    (out / "identity.js").write_bytes(bundle(out))
    print("Cases", Counter(r["status"] for r in cases))
    print("Edges", Counter(r["status"] for r in edges))


def run(src):
    src = src.resolve()
    src.mkdir(exist_ok=True, parents=True)
    refs = json.loads((root / "data/editions.json").read_text())
    inputs = []
    for tag in ["v04r00", "v04r01"]:
        raw = stage(src, tag, refs[tag])
        inputs.append(str(raw))
        dest = src / (tag + ".csv")
        if not dest.exists():
            subprocess.run(
                [
                    "cargo",
                    "run",
                    "--locked",
                    "--offline",
                    "--release",
                    "--",
                    "normalize",
                    tag,
                    str(raw),
                    str(dest),
                ],
                cwd=root,
                check=True,
            )
        checked(dest, refs[tag]["normalized_sha256"])
    with tempfile.TemporaryDirectory(dir=src) as tmp:
        geo = Path(tmp) / "identity"
        subprocess.run(
            [
                "cargo",
                "run",
                "--locked",
                "--offline",
                "--release",
                "--",
                "identity",
                *inputs,
                str(geo),
            ],
            cwd=root,
            check=True,
        )
        build(src, geo)
        out = src / "identity"
        out.mkdir(exist_ok=True)
        for f in geo.glob("identity_*.csv"):
            checked(f, sha(root / "data" / f.name))
            f.replace(out / f.name)
        (geo / "identity.js").replace(out / "identity.js")
    print("PASS seven identity tables reproduced")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else root / "local/editions")
