"""Second implementation. Read whitespace tokens, then use multiset SQL and a prior-edition trace."""

import csv
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import duckdb
from editions import stage
from source import check, root, sha


def tokens(path):
    with zipfile.ZipFile(path) as z:
        for line in z.read("bst_all.txt").decode("ascii").splitlines():
            if line.startswith("66666"):
                continue
            utc, _mode, grade, lat, lon, p = line[:29].split()
            year = int(utc[:2])
            if 25 <= year < 80:
                continue
            when = ("19" if year >= 80 else "20") + utc
            wind = int(line[29:40].strip() or 0)
            yield (when, int(lat), int(lon) % 3600, int(grade), int(p), wind)


def verify(raw, jma, prior, out):
    check(raw)
    ref = json.loads((root / "data/editions.json").read_text())["v04r00"]
    if not prior.exists():
        prior.parent.mkdir(exist_ok=True, parents=True)
        if prior.name != "r00.csv":
            raise ValueError("Use the filename r00.csv for automatic staging")
        stage(prior.parent, "v04r00", ref)
    if sha(prior) != ref["sha256"]:
        raise ValueError("old file changed")
    db = duckdb.connect(config={"threads": "2", "memory_limit": "512MB"})
    db.execute(
        "create temp table native_obs (t varchar, lat int, lon int, grade int, p int, wind int)"
    )
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "parsed.csv"
        with path.open("w", newline="") as f:
            csv.writer(f).writerows(tokens(jma))
        db.read_csv(str(path), header=False, all_varchar=True).insert_into("native_obs")
    for name, file in [("recent", raw), ("prior", prior)]:
        db.read_csv(str(file), header=True, all_varchar=True).create_view("src_" + name)
        db.execute(f"""create temp table {name} as
        select sid, iso_time as utc,track_type as role_name,
         basin='WP' and nature='TS' and track_type='main' and try_cast(season as int) between 1980 and 2024 and iflag[4] in ('O','I','V') as paired,
         strftime(iso_time::timestamp,'%Y%m%d%H') t,
         (tokyo_lat::decimal(8,4)*10)::int lat, ((tokyo_lon::decimal(8,4)*10)::int+3600)%3600 lon,
         tokyo_grade::int grade,tokyo_pres::int p,coalesce(try_cast(tokyo_wind as int),0) wind
         from src_{name} where iflag[2] in ('O','V','I') and left(iso_time,4) between '1980' and '2024'""")
    db.read_csv(str(out / "source_agreement.csv"), header=True).create_view("published")
    for scope, cond in [
        ("all_tracks", "true"),
        ("main", "role_name='main'"),
        ("case", "paired"),
    ]:
        for keys, metric in [
            ("t", "utc"),
            ("t,lat,lon", "position"),
            ("t,lat,lon,grade", "grade"),
            ("t,lat,lon,grade,p", "pressure"),
            ("t,lat,lon,grade,p,wind", "full_match"),
        ]:
            diff = db.execute(f"""with joint as (select {keys} from native_obs intersect all select {keys} from recent where {cond}),
             measured as (select left(t,4)::int yr,count(*) n from joint group by yr)
             select year from published full join measured on yr=year and scope='{scope}' where (scope='{scope}' or scope is null) and "{metric}" is distinct from n""").fetchall()
            if diff:
                raise ValueError((scope, metric, diff[:3]))
    result = db.execute("""with unmatched as (
        select * from recent anti join native_obs using(t,lat,lon,grade,p,wind) where paired
        )
        select u.sid,u.utc,count(b.sid),count(b.sid) filter(where (u.lat,u.lon,u.grade,u.p,u.wind)=(b.lat,b.lon,b.grade,b.p,b.wind))
        from unmatched u left join prior b on b.sid=u.sid and u.utc=b.utc and b.role_name='main'
        group by all order by u.sid,u.utc""").fetchall()
    with (out / "source_exceptions.csv").open() as f:
        expected = [(r["sid"], r["utc"]) for r in csv.DictReader(f)]
    if [row[:2] for row in result] != expected:
        raise ValueError("exception mismatch")
    with (out / "prior_trace.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["sid", "utc", "prior_main_hits", "prior_identical"])
        w.writerows(result)
    print(
        "PASS SQL source check",
        len(result),
        "exceptions,",
        sum(v[-1] == 1 for v in result),
        "identical in v04r00",
    )
    # Independent lag audit. Retain every eligible clock including those with no neighbours.
    ref = db.execute("""with checks as (
       select r.sid,r.utc,
          bool_or(n.t=r.t) as hit,
          count(n.t) filter (where n.t<>r.t) as alts,
          min(abs(date_diff('hour',strptime(r.t,'%Y%m%d%H'),strptime(n.t,'%Y%m%d%H')))) filter (where n.t<>r.t) as nearest
       from recent r left join native_obs n on
         r.lat=n.lat and r.lon=n.lon and r.grade=n.grade and r.p=n.p and r.wind=n.wind
         and abs(date_diff('hour',strptime(r.t,'%Y%m%d%H'),strptime(n.t,'%Y%m%d%H'))) in (0,3,6,9,12)
       where r.paired group by r.sid,r.utc)
       select case when hit then 'matched' else 'unmatched' end as status, count(*),
         count(*) filter(alts=0),count(*) filter(alts=1),count(*) filter(alts>1),
         count(*) filter(alts=1 and nearest=6) from checks group by 1 order by 1""").fetchall()
    with (out / "clock_reference.csv").open() as f:
        if [list(map(str, r)) for r in ref] != list(csv.reader(f))[1:]:
            raise ValueError("clock audit failed")
    print("PASS independent offset check", ref)
    db.close()


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
