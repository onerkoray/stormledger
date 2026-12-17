"""Independent raw CSV replay using DuckDB. No shared Python parsers or Rust extract."""

import csv

import duckdb


def verify(file, raw, out):
    with duckdb.connect(config={"threads": "2", "memory_limit": "550MB"}) as db:
        q = db.execute
        db.read_csv(
            str(file), header=True, delimiter=";", all_varchar=True
        ).create_view("native_csv")
        db.read_csv(str(raw), header=True, all_varchar=True).create_view("arc_csv")
        q("""create table obs as
          with unioned as (
          select dat::timestamp t, 1 side_id, lat,lon,pression p,ventmax w from native_csv
            where left(dat,4) between '1987' and '2024'
          union all
          select iso_time::timestamp,2,reunion_lat,reunion_lon,reunion_pres,reunion_wind from arc_csv
            where left(iso_time,4) between '1987' and '2024' and iflag[7] in ('V','O')),
          parsed as (select t,side_id,cast(lat as decimal(9,2)) x,(cast(lon as decimal(9,2))+360)%360 y,
                 coalesce(try_cast(p as integer),-1) p,coalesce(try_cast(w as integer),-1) w
                 from unioned)
          select *, round(x,1) a,round(y,1)%360 b, round_even(x*100/10,0) ex,round_even(y*100/10,0)%3600 ey,
                count(*) over(partition by t,side_id) n from parsed""")

        def check(stem, sql):
            with (out / ("reunion_" + stem + ".csv")).open() as f:
                data = csv.reader(f)
                next(data)
                expected = [tuple(map(int, r)) for r in data]
            actual = q(sql).fetchall()
            if expected != actual:
                sample = next(
                    ((a, b) for a, b in zip(expected, actual) if a != b), None
                )
                raise ValueError((stem, len(expected), len(actual), sample))

        check(
            "subsets",
            """with dims as (
           select t,m,if(m&1>0,a,0),if(m&1>0,b,0),if(m&2>0,p,0),if(m&4>0,w,0),
              countif(side_id=1) ca,countif(side_id=2) cb,max(n) group_n
           from obs cross join range(8) u(m) group by all),
           clocks as (select t,m,greatest(0,max(ca+cb)-max(group_n)) lo,sum(least(ca,cb)) hi
           from dims group by t,m)
           select year(t),m,sum(lo),sum(hi) from clocks group by all order by 1,2""",
        )
        q("""create table singletons as
             with cases as (select year(l.t) yr,
             l.x=r.x and l.y=r.y and l.p=r.p and l.w=r.w orig,
             (l.a!=r.a or l.b!=r.b)::int
              +2*(l.p!=r.p and least(l.p,r.p)>=0)::int
              +4*(l.w!=r.w and least(l.w,r.w)>=0)::int
              +8*((l.p<0)!=(r.p<0) or (l.w<0)!=(r.w<0))::int m,
             least(l.p,r.p,l.w,r.w)>=0 full_obs,least(l.w,r.w)>=0 paired,
             l.w native_w,r.w archive_w,abs(l.w-r.w)*10 base,abs(l.w*10-r.w*11) scaled,
             abs(l.x*100)%10=5 or abs(r.x*100)%10=5 or l.y*100%10=5 or r.y*100%10=5 mid
             from obs l join obs r using(t) where l.side_id=1 and r.side_id=2 and l.n=1 and r.n=1)
             select *,full_obs and m in (0,4) keep from cases""")
        check(
            "patterns",
            """select yr,m,count(s.orig) from range(1987,2025) y(yr)
             cross join range(16) u(m) left join singletons s using(yr,m)
             group by all order by 1,2""",
        )
        check(
            "sensitivity",
            """with even_counts as (
             select t,ex,ey,p,w,least(countif(side_id=1),countif(side_id=2)) k from obs group by all),
             alt as (select year(t) yr,sum(k) even_grid from even_counts group by all)
             select yr,countif(orig),countif(m=0),countif(full_obs),countif(full_obs and m=0),countif(mid),
              even_grid,countif(keep and native_w<archive_w),countif(keep and native_w=archive_w),
              countif(keep and native_w>archive_w),sum(if(keep,base,0)),sum(if(keep,scaled,0)),
              countif(keep and scaled<base),countif(keep and scaled=base),
              countif(keep and base<=10),countif(keep and scaled<=10),countif(paired),
              sum(if(paired,base,0)),sum(if(paired,scaled,0))
             from singletons join alt using(yr) group by all order by 1""",
        )
        print(
            "PASS independent SQL bounds, masks, tie and wind checks on both source files"
        )
