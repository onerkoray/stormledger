"""Independent native readers and a DuckDB replay of all published counts."""

import csv
import json
import sys
import tempfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import duckdb
from check_sources import tokens
from source import check, root, sha


def feeds(folder):
    files = json.loads((root / "data/agency_sources.json").read_text())["inputs"]
    for m in files:
        f = folder / m["file"]
        if sha(f) != m["sha256"]:
            raise ValueError(f)
        name = m["feed"]
        lines = f.read_text(encoding="utf-8-sig").splitlines()
        if name == "HKO":
            for r in lines[4:]:
                values = r.split(",")
                yyyy, mm, day, hh = map(int, values[1:5])
                if 1985 <= yyyy <= 2024:
                    yield (
                        name,
                        datetime(yyyy, mm, day, hh),
                        "_",
                        *map(int, values[6:10]),
                    )
        elif name == "REU":
            for r in lines[1:]:
                a = r.split(";")
                if "1987" <= a[2][:4] <= "2024":
                    yield (
                        name,
                        a[2],
                        "_",
                        round(float(a[4]) * 100),
                        round(float(a[5]) * 100),
                        int(a[11] or -1),
                        int(a[9] or -1),
                    )
        else:
            for r in lines:
                if r[0].isalpha():
                    code = r[:8]
                    continue
                if not "1980" <= r[:4] <= "2024":
                    continue
                t = datetime.fromisoformat(r[:8] + "T" + r[10:14])
                lat, lon, w, p = r[14:].split(",")[3:7]

                def angle(s):
                    s = s.strip()
                    return int(Decimal(s[:-1]) * 100) * (-1 if s[-1] in "SW" else 1)

                yield (
                    name,
                    t,
                    code,
                    angle(lat),
                    angle(lon) % 36000,
                    max(-1, int(p)) if int(p) else -1,
                    max(-1, int(w)),
                )


def verify(folder, out):
    raw = folder / "ibtracs.csv"
    check(raw)
    with (
        duckdb.connect(config={"threads": "2", "memory_limit": "680MB"}) as db,
        tempfile.TemporaryDirectory() as d,
    ):
        q = db.execute

        def staged(name, header, rows):
            p = Path(d) / (name + ".csv")
            with p.open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow(header.split())
                w.writerows(rows)
            db.read_csv(str(p), header=True).create(name)

        staged("orig", "feed t code x y p w", feeds(folder))
        staged("jp", "stamp a b g h k", tokens(folder / "jma.zip"))
        db.read_csv(str(raw), header=True, all_varchar=True).create_view("raw")
        q("""create table r as select * exclude(iso_time),iso_time::timestamp t
                from raw where left(iso_time,4) between '1980' and '2024' """)
        parts = []
        for k, idx, field, yr, src in [
            ("ATL", 1, "USA", 1980, "hurdat_atl"),
            ("PAC", 1, "USA", 1980, "hurdat_epa"),
            ("HKO", 4, "HKO", 1985, ""),
            ("REU", 7, "REUNION", 1987, ""),
        ]:
            code = "usa_atcf_id" if src else "'_'"
            filt = f" and usa_agency='{src}'" if src else ""
            parts.append(f"""select '{k}' feed,t,{code} code,round(100*{field}_lat::double)::int x,
                        (round(100*{field}_lon::double)::int+36000)%36000 y,
                        coalesce(try_cast({field}_pres as int),-1) p,coalesce(try_cast({field}_wind as int),-1) w
                        from r where year(t)>={yr} and iflag[{idx}] in ('O','V'){filt}""")
        q("create table arc as " + " union all ".join(parts))
        db.read_csv(str(out / "agency_annual.csv"), header=True).create("report")
        for table, field in [("orig", "native"), ("arc", "archive")]:
            diff = q(
                f"""select feed,year(t),count(*) from {table} group by all except all select feed,year,{field} from report"""
            ).fetchall()
            if diff:
                raise ValueError((table, diff[:2]))
        for metric, extra, cond in [
            ("shared", "", "true"),
            ("exact", ",x,y,p,w", "true"),
            ("same_position", ",x,y", "true"),
            ("same_pressure", ",p", "p>0"),
            ("same_wind", ",w", "w>=0"),
            ("comparable", "", "p>0 and w>=0"),
            ("complete_exact", ",x,y,p,w", "p>0 and w>=0"),
            ("tenth_exact", ",round(x/10),round(y/10)%3600,p,w", "true"),
        ]:
            result = q(f"""with common as
                (select feed,t,code{extra} from orig where {cond} intersect all
                 select feed,t,code{extra} from arc where {cond}),
                counts as (select feed,year(t) as year,count(*) n from common group by all)
                select feed,year,n,{metric} from report full join counts using(feed,year)
                where coalesce(n,0) is distinct from {metric}""").fetchall()
            if result:
                raise ValueError((metric, result[:2]))
        singles = q("""with a as (from orig qualify count(*) over(partition by feed,t,code)=1),
            b as (from arc qualify count(*) over(partition by feed,t,code)=1)
            select feed,year(t),count(*),count(*) filter((a.x,a.y,a.p,a.w)=(b.x,b.y,b.p,b.w)),
            count(*) filter((a.x,a.y)!=(b.x,b.y)),
            count(*) filter(a.p!=b.p and least(a.p,b.p)>=0),
            count(*) filter(a.w!=b.w and least(a.w,b.w)>=0),
            count(*) filter((a.p=-1)!=(b.p=-1) or (a.w=-1)!=(b.w=-1))
            from a join b using(feed,t,code) group by all order by 1,2""").fetchall()
        expected = q(
            "select feed,year,single,single_exact,single_location_diff,single_pressure_diff,single_wind_diff,single_missing_diff from report where single>0 order by 1,2"
        ).fetchall()
        if singles != expected:
            raise ValueError("singletons")
        # Independent native matching and spherical distance via the chord length.
        joined = q("""with sel as (select sid,season::int as sy,t, strftime(t,'%Y%m%d%H')::bigint stamp,
        round(tokyo_lat::double*10)::int a,(3600+round(tokyo_lon::double*10)::int)%3600 b,
        tokyo_grade::int g,tokyo_pres::int h,coalesce(try_cast(tokyo_wind as int),0) k,
        round(hko_lat::double*100)::int x,(36000+round(hko_lon::double*100)::int)%36000 y,
        hko_pres::int p,hko_wind::int w
        from r where year(t)>=1985 and season::int between 1985 and 2024 and basin='WP' and nature='TS' and track_type='main'
        and iflag[2] in ('O','I','V') and iflag[4] in ('O','V')),
        valid as (select t,x,y,p,w from orig where feed='HKO' group by all having count(*)=1
        intersect select t,x,y,p,w from arc where feed='HKO' group by all having count(*)=1),
        labels as (select sel.*, jp.stamp is not null ok1, valid.t is not null ok2,
        radians(a/10) u,radians(b/10) v,radians(x/100) z,radians(y/100) l
        from sel left join jp using(stamp,a,b,g,h,k) left join valid using(t,x,y,p,w)),
        dist as (select *,12742.0176*asin(sqrt((cos(u)*cos(v)-cos(z)*cos(l))^2+
        (cos(u)*sin(v)-cos(z)*sin(l))^2+(sin(u)-sin(z))^2)/2) km from labels),
        storm as (select sy,sid,count(*) n,sum(ok1::int) j,sum(ok2::int) h,sum((ok1 and ok2)::int) joint,
        sum((not ok1 and not ok2)::int) absent,avg(km) m,avg(km) filter(ok1 and ok2) kept
        from dist group by all)
        select sy,sum(n),sum(j),sum(h),sum(joint),sum(absent),count(*),sum(m),count(kept),sum(kept)
        from storm group by sy order by sy""").fetchall()
        with (out / "dual_annual.csv").open() as f:
            for a, b in zip(joined, list(csv.reader(f))[1:], strict=True):
                if any(abs(x - float(y)) > 0.000001 for x, y in zip(a, b, strict=True)):
                    raise ValueError(("case", a, b))
        print("PASS independent SQL multiset, singleton and dual-source checks")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
