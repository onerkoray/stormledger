"""Offline release integrity and consistency checks. Optional DuckDB comparison."""

import csv, base64, gzip, io, json, sys, tempfile
from pathlib import Path
from source import root, sha
from build import build
from overlap import overlap
from check_wind import verify_wind


def ensure(ok, detail):
    if not ok:
        raise ValueError(detail)


# Local build products, caches and private source copies, never part of a release.
UNLISTED = {".git", "target", "node_modules", "__pycache__", ".venv", "local"}


def manifest():
    items = (root / "SHA256SUMS").read_text().splitlines()
    listed = set()
    for line in items:
        digest, path = line.split("  ", 1)
        target = (root / path).resolve()
        ensure(target.is_relative_to(root) and sha(target) == digest, path)
        listed.add(path)
    ignored = [l.strip() for l in (root / ".gitignore").read_text().splitlines() if l.strip()]
    extra = sorted(
        rel
        for p in root.rglob("*")
        if p.is_file()
        and not UNLISTED.intersection(p.relative_to(root).parts)
        and (rel := p.relative_to(root).as_posix()) != "SHA256SUMS"
        and rel not in listed
        and not any(p.match(g.rstrip("/")) for g in ignored)
    )
    ensure(not extra, "not in SHA256SUMS: " + ", ".join(extra[:10]))
    print("PASS", len(items), "release hashes, no unlisted file")


def verify():
    data = root / "data"
    path = data / "pairs.csv"
    with path.open() as f:
        seen = set()
        ticks = set()
        sids = set()
        n = 0
        for r in csv.DictReader(f):
            n += 1
            k = (r["sid"], r["utc"], r["left"], r["right"])
            ensure(k not in seen and set(r["flags"]) <= set("OV"), k)
            seen.add(k)
            ticks.add(k[:2])
            sids.add(k[0])
            if (
                k[0] == "2013306N07162"
                and k[1] == "2013-11-07 18:00:00"
                and k[2:] == ("TOKYO", "HKO")
            ):
                ensure(int(r["delta_hpa"]) == 5 and float(r["km"]) == 0, "Haiyan")
    ensure(
        ("2013306N07162", "2013-11-07 18:00:00", "TOKYO", "HKO") in seen, "missing case"
    )
    ensure((n, len(ticks), len(sids)) == (167928, 48542, 2041), "coverage")
    with (data / "coverage.csv").open() as f:
        cov = list(csv.DictReader(f))
    ensure(sum(int(r["times"]) for r in cov) == 227916, "denominator")
    ensure(
        all(
            int(r["times"]) == sum(int(r[k]) for k in ("zero", "one", "paired_times"))
            for r in cov
        ),
        "partition",
    )
    with tempfile.TemporaryDirectory() as t:
        build(data, Path(t))
        ensure(
            (Path(t) / "estimates.csv").read_bytes()
            == (data / "estimates.csv").read_bytes(),
            "pair estimates",
        )

        def payload(p):
            data = json.loads(
                p.read_text(encoding="utf-8")
                .removeprefix("window.STORM=")
                .rstrip(";\n")
            )
            ensure(
                gzip.decompress(base64.b64decode(data.pop("csv"))) == path.read_bytes(),
                "CSV mismatch",
            )
            return data

        ensure(
            payload(Path(t) / "snapshot.js")
            == payload(root / "public/assets/snapshot.js"),
            "browser data",
        )
    rows = overlap(path)
    with (data / "overlap.csv").open() as f:
        stored = list(csv.reader(f))[1:]
    ensure(stored == [list(map(str, row)) for row in rows], "paired contrast")
    print(
        "PASS exact event identities, scope, summaries, browser payload and three-way comparisons"
    )


def query():
    import duckdb, os

    os.chdir(root)
    db = duckdb.connect()
    for name in [
        "trend_annual",
        "trend_starts",
        "trend_fits",
        "revision_panel",
        "revision_events",
    ]:
        for a, b in [("csv", "parquet"), ("parquet", "csv")]:
            ensure(
                db.execute(
                    f"from 'data/{name}.{a}' except all from 'data/{name}.{b}' limit 1"
                ).fetchone()
                is None,
                name,
            )
    print("PASS trend and revision Parquet tables")
    db.execute("create view p as from 'data/pairs.parquet'")
    db.execute(
        """create view t as from read_csv('data/pairs.csv',header=true,types={'season':'SMALLINT','utc':'TIMESTAMP','delta_hpa':'SMALLINT','km':'DECIMAL(10,3)','split_950':'UTINYINT'})"""
    )
    for a, b in [("p", "t"), ("t", "p")]:
        ensure(
            db.execute(
                f"select * from {a} except all select * from {b} limit 1"
            ).fetchone()
            is None,
            "Parquet difference",
        )
    db.execute("create view wp as from 'data/wind_ranks.parquet'")
    db.execute("create view wt as from read_csv('data/wind_ranks.csv',header=true)")
    for a, b in [("wp", "wt"), ("wt", "wp")]:
        ensure(
            db.execute(
                f"select * from {a} except all select * from {b} limit 1"
            ).fetchone()
            is None,
            "Wind parquet difference",
        )
    with (root / "data/wind_estimates.csv").open() as f:
        rows = {
            (r["sample"], r["basin"], r["left"], r["right"]): r
            for r in csv.DictReader(f)
        }
    for *group, n, t, rho, gap in db.execute(
        (root / "scripts/wind.sql").read_text()
    ).fetchall():
        entry = rows.pop(tuple(group))
        ensure(
            (n, t, gap)
            == (
                int(entry["storms"]),
                int(entry["matches"]),
                float(entry["median_rank_gap"]),
            )
            and abs(rho - float(entry["spearman"])) <= 0.000000501,
            "rank mismatch",
        )
    ensure(not rows, "incomplete rank checks")
    print("PASS wind Parquet, SQL Spearman and median rank gaps")
    # Independent SQL calculation of the matched-sample point contrast.
    result = db.execute((root / "scripts/contrast.sql").read_text()).fetchone()
    ensure(result[:2] == (1134, 26653) and round(result[2], 4) == 0.2887, result)
    print("PASS lossless Parquet and independent SQL contrast", result)


if __name__ == "__main__":
    if "--tables-only" not in sys.argv:
        manifest()
    if "--hashes-only" in sys.argv:
        sys.exit(0)
    verify()
    verify_wind()
    from check_identity import check as check_identity

    check_identity()
    from revisions import verify as verify_revisions, verify_support

    verify_support(root / "data")
    verify_revisions(root / "data", root / "public/assets/revision.js")
    from trend import derive

    with tempfile.TemporaryDirectory() as temp:
        derive(root / "data", Path(temp))
        for target in [
            "data/trend_fits.csv",
            "data/trend_starts.csv",
            "public/assets/trend.js",
        ]:
            ensure(
                (Path(temp) / Path(target).name).read_bytes()
                == (root / target).read_bytes(),
                target,
            )
    print("PASS trend estimates rebuilt from annual cells and checked against explorer")
    if "--duckdb" in sys.argv:
        query()
