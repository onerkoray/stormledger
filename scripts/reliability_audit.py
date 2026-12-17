"""Study 12 source audit. Private inputs stay outside the release."""

import csv
import json
import subprocess
from collections import defaultdict
from datetime import datetime

import duckdb
from agencies import SOURCES, get_file, grid, hundredths, write
from editions import stage
from provenance import locked_jma
from regime_audit import diagnostics, observations
from source import fetch, root

DATA = root / "data"
FLOOR = {"hko": 1985, "tokyo": 1980, "reu": 1987}


def edition(db, raw, table, old=False):
    observations(db, raw)
    parts = []
    for k, j, cond, v in diagnostics():
        slot = j - 1 if old and j >= 6 else j
        parts.append(
            f"""select '{k}' series,y,sid,t,iflag[{slot}] flag,({v})::int val from obs where {cond}"""
        )
    db.execute(f"create table {table} as " + " union all ".join(parts))
    if db.execute(
        f"select count(*)-count(distinct(series,sid,t)) from {table}"
    ).fetchone()[0]:
        raise ValueError("duplicate key")


def compare(db, old, new, raw, out):
    q = db.execute
    edition(db, old, "e0", True)
    edition(db, new, "e1")
    edition(db, raw, "recent")
    db.read_csv(str(out / "reliability_editions.csv"), header=True).create("rust")
    q("""create table diff as
    with a as (select series,y,sid,t,val x from e0 where flag in ('O','V') and y<=2022),
    b as (select series,y,sid,t,val z from e1 where flag in ('O','V') and y<=2022)
    select series,y,count(x+z),countif(coalesce(x<>z,false)),countif(z is null),countif(x is null),
    coalesce(sum(x),0),coalesce(sum(z),0),coalesce(sum(z-x),0),coalesce(sum(abs(z-x)),0)
    from a full outer join b using(series,y,sid,t) group by series,y""")
    if q(
        "(from rust except all from diff) union all (from diff except all from rust)"
    ).fetchall():
        raise ValueError(q("from diff except all from rust limit 3").fetchall())
    flags = q("""with u as (select 'v04r00' edition,* from e0 union all select 'v04r01',* from e1)
        select series,y,edition,countif(flag in ('O','V')),countif(flag='I'),countif(flag='P'),countif(flag='_'),count(*)
        from u where y<=2022 group by all order by 1,2,3""").fetchall()
    write(
        out,
        "reliability_flags",
        "series year edition original intensity_filled position_filled missing_flag total",
        flags,
    )
    scope = q("""with a as (select series,y,sid,t,val x from e1 where flag in ('O','V') and y<=2022),
    b as (select series,y,sid,t,val z from recent where flag in ('O','V') and y<=2022)
    select series,y,count(x+z),countif(coalesce(x<>z,false)),countif(z is null),countif(x is null) from a full outer join b using(series,y,sid,t)
    group by series,y order by 1,2""").fetchall()
    write(
        out,
        "reliability_scope",
        "series year shared changed all_only subset_only",
        scope,
    )
    print(
        "PASS independent edition audit",
        len(scope),
        "populated scope cells",
        flush=True,
    )


def locations(folder):
    for t, x, y, _, p, w in locked_jma(folder / "jma.zip"):
        yield "tokyo", t, x, y, p if w == 50 and 850 <= p <= 1050 else None
    for m in SOURCES:
        if m["feed"] not in ("HKO", "REU"):
            continue
        path = get_file(folder, m)
        with path.open(encoding="utf-8-sig") as f:
            if m["feed"] == "HKO":
                for r in list(csv.reader(f))[4:]:
                    t = datetime(*map(int, r[1:5])).isoformat(" ")
                    yield (
                        "hko",
                        t,
                        grid(int(r[6])),
                        grid(int(r[7]) % 36000) % 3600,
                        int(r[5] in ("ST", "SuperT")) if r[5] else None,
                    )
            else:
                for r in csv.DictReader(f, delimiter=";"):
                    w = int(r["ventmax"] or -1)
                    yield (
                        "reu",
                        r["dat"],
                        grid(hundredths(r["lat"])),
                        grid(hundredths(r["lon"]) % 36000) % 3600,
                        w if r["ci"] == "40" and 1 <= w <= 300 else None,
                    )


def direct(db, folder, out):
    # Keep every source report through uniqueness checks, even if ineligible.
    p = out / "private_locations.csv"
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["series", "t", "x", "y", "v"])
        w.writerows(locations(folder))
    db.read_csv(str(p), header=True, all_varchar=True).create("native")
    p.unlink()
    q = db.execute
    q("""create table fixes as select sid,iso_time t,iflag,
    hko_lat,hko_lon,tokyo_lat,tokyo_lon,reunion_lat,reunion_lon from archive where left(iso_time,4) between '1980' and '2024'""")
    parts = []
    for k, channel, j in [
        ("hko", "hko", 4),
        ("tokyo", "tokyo", 2),
        ("reu", "reunion", 7),
    ]:
        parts.append(f"""select '{k}' series,t,sid,round(10*{channel}_lat::decimal(9,2))::int x,
        round(10*(({channel}_lon::decimal(9,2)+360)%360))::int%3600 y from fixes
        where iflag[{j}] in ('O','V') qualify count(*) over(partition by t)=1""")
    q("create table single as " + " union all ".join(parts))
    checks = q("""with n as (select series,t,x::int nx,y::int ny,v::int v from native
      qualify count(*) over(partition by series,t)=1),
    joined as (select s.series, r.y yr, s.x=nx and s.y=ny ok, val,v
    from single s join recent r using(series,sid,t) join n using(series,t)
    where r.flag in ('O','V') and v is not null)
    select series,yr,count(*),countif(val=v),countif(ok),countif(ok and val=v),
    coalesce(sum(abs(val-v)) filter(ok),0),coalesce(sum(val-v) filter(ok),0)
    from joined group by all order by 1,2""").fetchall()
    result = {(k, y): values for k, y, *values in checks}
    # A second pairing calculation uses Python bags and integer coordinates.
    native = defaultdict(list)
    for k, t, x, y, v in locations(folder):
        native[k, t].append((x, y, v))
    tally = defaultdict(lambda: [0] * 6)
    for k, j, pref in [("tokyo", 2, "tokyo"), ("reu", 7, "reunion"), ("hko", 4, "hko")]:
        archive = defaultdict(list)
        for sid, t, lat, lon in q(
            f"select sid,t,{pref}_lat,{pref}_lon from fixes where iflag[{j}] in ('O','V')"
        ).fetchall():
            archive[t].append((sid, lat, lon))
        for sid, t, v in q(
            "select sid,t,val from recent where series=? and flag in ('O','V')", [k]
        ).fetchall():
            if len(archive[t]) != 1 or len(native[k, t]) != 1:
                continue
            _, lat, lon = archive[t][0]
            x, y, a = native[k, t][0]
            if a is None:
                continue
            ok = (x, y) == (grid(hundredths(lat)), grid(hundredths(lon) % 36000) % 3600)
            bucket = tally[k, int(t[:4])]
            for i, z in enumerate(
                (1, v == a, ok, ok and v == a, abs(v - a) * ok, (v - a) * ok)
            ):
                bucket[i] += int(z)
    if dict(tally) != result:
        raise ValueError("native matches")
    write(
        out,
        "reliability_native",
        "series year unique_utc same_utc paired same absolute signed",
        (
            [k, y, *result.get((k, y), [0] * 6)]
            for k in sorted(FLOOR)
            for y in range(FLOOR[k], 2025)
        ),
    )
    print(
        "PASS unique UTC and rounded position pairings for Tokyo, Hong Kong and La Réunion"
    )


def build(folder, out):
    folder.mkdir(exist_ok=True, parents=True)
    meta = json.loads((DATA / "editions.json").read_text())
    old, new = [stage(folder, k, meta[k]) for k in ("v04r00", "v04r01")]
    raw = folder / "ibtracs.csv"
    fetch(raw)
    subprocess.run(
        [
            "cargo",
            "run",
            "--release",
            "--locked",
            "--offline",
            "--",
            "reliability",
            str(old),
            str(new),
            str(out / "reliability_editions.csv"),
        ],
        check=True,
        cwd=root,
    )
    audit(old, new, raw, folder, out)


def audit(old, new, raw, folder, out):
    with duckdb.connect(config={"threads": "2", "memory_limit": "520MB"}) as db:
        compare(db, old, new, raw, out)
        direct(db, folder, out)
