"""Deterministic study tables, portable browser payload and optional Parquet."""

import base64, csv, gzip, statistics, math, sys, json, random
from collections import defaultdict, Counter
from source import root, sha
from pathlib import Path


def cluster(values):
    # One value per SID. Sorted SID order fixes resampling across files.
    if len(values) < 30:
        return ["", ""]
    rng = random.Random(20261215)
    reps = sorted(
        statistics.fmean(rng.choices(values, k=len(values))) for _ in range(999)
    )
    return [round(reps[k], 4) for k in (24, 974)]


def build(folder, output):
    output.mkdir(exist_ok=True, parents=True)
    groups = defaultdict(lambda: defaultdict(list))
    flags = Counter()
    storms = set()
    dates = set()
    with (folder / "pairs.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            v = int(r["delta_hpa"])
            dis = float(r["km"])
            split = int(r["split_950"])
            flags[r["flags"]] += 1
            left = r["usa_source"] or r["left"]
            key = r["basin"], left, r["right"]
            sid = r["sid"]
            storms.add(sid)
            dates.add((sid, r["utc"]))
            for mode in (
                ["all", "strict"] if r["flags"] == "OO" and dis <= 100 else ["all"]
            ):
                groups[(mode, *key)][sid].append((v, dis, split))
    with (output / "estimates.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "mode,basin,left_source,right,n_storms,n_pairs,signed_mean_hpa,mae_hpa,storm_mae_hpa,boot_low,boot_high,median_km,n_split_950".split(
                ","
            )
        )
        for k, by in sorted(groups.items()):
            rows = [x for seq in by.values() for x in seq]
            mean = statistics.fmean
            vals = [mean(abs(x[0]) for x in by[s]) for s in sorted(by)]
            est = [mean(x[0] for x in rows), mean(abs(x[0]) for x in rows), mean(vals)]
            out.writerow(
                [
                    *k,
                    len(vals),
                    len(rows),
                    *[round(v, 4) for v in est],
                    *cluster(vals),
                    round(statistics.median(x[1] for x in rows), 4),
                    sum(x[2] for x in rows),
                ]
            )
    with (folder / "coverage.csv").open() as f:
        cov = list(csv.DictReader(f))
    overall = {
        "release": "0.12.0",
        "paired_sids": len(storms),
        "paired_times": len(dates),
        "all_times": sum(int(c["times"]) for c in cov),
        "pairs": sum(flags.values()),
        "flags": flags,
        "manifest_sha256": sha(root / "data/source.json"),
    }
    payload = base64.b64encode(
        gzip.compress((folder / "pairs.csv").read_bytes(), compresslevel=6, mtime=0)
    ).decode("ascii")
    with (output / "estimates.csv").open() as f:
        estimates = list(csv.DictReader(f))
    bundle = {"estimates": estimates, "stats": overall, "coverage": cov, "csv": payload}
    (output / "snapshot.js").write_bytes(
        ("window.STORM=" + json.dumps(bundle, separators=(",", ":")) + ";\n").encode()
    )
    print(overall)


def parquet(folder, target):
    import duckdb

    db = duckdb.connect(config={"threads": "1"})
    db.execute(
        "create view ledger as from read_csv('"
        + str((folder / "pairs.csv").resolve()).replace("'", "''")
        + "',header=true,types={'season':'SMALLINT','utc':'TIMESTAMP','delta_hpa':'SMALLINT','km':'DECIMAL(10,3)','split_950':'UTINYINT'})"
    )
    db.execute(
        "copy ledger to '"
        + str(target.resolve()).replace("'", "''")
        + "' (format parquet, compression zstd)"
    )


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "data"
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "local/rebuilt"
    build(source, dest)
    if "--parquet" in sys.argv[3:]:
        parquet(source, dest / "pairs.parquet")
