"""Independent replay of every NOAA match, followed by SQL aggregation checks."""

import csv
import math
import sys
from datetime import datetime, timedelta
from itertools import combinations
from pathlib import Path

import duckdb
from source import check, root


def distance(a, b):
    # atan2 of cross-product length and dot product on the unit sphere
    def xyz(p):
        u, v = map(math.radians, p)
        return math.cos(u) * math.cos(v), math.cos(u) * math.sin(v), math.sin(u)

    x, y, z = xyz(a)
    u, v, w = xyz(b)
    return 6371.0088 * math.atan2(
        math.hypot(y * w - z * v, z * u - x * w, x * v - y * u), x * u + y * v + z * w
    )


def replay(raw, inter):
    check(raw)
    channels = [
        "USA",
        "TOKYO",
        "CMA",
        "HKO",
        "KMA",
        "NEWDELHI",
        "REUNION",
        "BOM",
        "NADI",
        "WELLINGTON",
    ]
    ten = {"TOKYO", "HKO", "KMA", "REUNION", "BOM", "NADI", "WELLINGTON"}
    with raw.open() as f, inter.open() as g, (root / "data/pairs.csv").open() as h:
        keys = f.readline().strip().split(",")
        next(f)
        needed = [
            k
            for k in keys
            if k
            in [
                "SID",
                "SEASON",
                "BASIN",
                "ISO_TIME",
                "NATURE",
                "TRACK_TYPE",
                "LAT",
                "LON",
                "IFLAG",
                "USA_AGENCY",
            ]
            or k.split("_")[0] in channels
            and k.endswith(("_LAT", "_LON", "_PRES", "_WIND"))
        ]
        ids = [keys.index(k) for k in needed]
        inputs = csv.DictReader(g)
        baseline = csv.DictReader(h)
        history = {}
        count = 0
        last = None
        for line in f:
            fields = line.split(",")
            r = dict(zip(needed, (fields[i].strip() for i in ids)))
            if (
                r["TRACK_TYPE"] != "main"
                or r["NATURE"] != "TS"
                or not 1980 <= int(r["SEASON"]) <= 2024
            ):
                continue
            sid, utc, basin = r["SID"], r["ISO_TIME"], r["BASIN"]
            if last != sid:
                history.clear()
            last = sid
            time = datetime.fromisoformat(utc)
            channels_now = {}
            for name, flag in zip(channels, r["IFLAG"]):
                if flag not in "OVI":
                    continue
                pt = float(r[name + "_LAT"]), float(r[name + "_LON"])
                p, w = r[name + "_PRES"], r[name + "_WIND"]
                src = r["USA_AGENCY"] if name == "USA" else name
                channels_now[src] = (
                    pt,
                    int(p) if p and flag != "I" else None,
                    int(w)
                    if name in ten and w and int(w) > 0 and flag != "I"
                    else None,
                )
            for a, b in combinations(channels_now, 2):
                x, p, w = channels_now[a]
                y, q, u = channels_now[b]
                row = next(inputs)
                count += 1
                assert [
                    row[k] for k in ("sid", "season", "basin", "utc", "left", "right")
                ] == [sid, r["SEASON"], basin, utc, a, b]
                assert (float(row["lat"]), float(row["lon"])) == (
                    float(r["LAT"]),
                    float(r["LON"]),
                )
                assert abs(float(row["position"]) - distance(x, y)) < 1e-7
                assert row["pressure"] == (str(p - q) if p and q else "")
                assert row["wind"] == (str(w - u) if w and u else "")
                if p and q:
                    ref = next(baseline)
                    assert (sid, utc, a, b, p - q) == (
                        ref["sid"],
                        ref["utc"],
                        ref["usa_source"] or ref["left"],
                        ref["right"],
                        int(ref["delta_hpa"]),
                    )
                    assert abs(distance(x, y) - float(ref["km"])) < 0.000501
                previous = history.get((time - timedelta(days=1), basin), {})
                if a in previous and b in previous:
                    assert (
                        abs(
                            float(row["motion"])
                            - distance(previous[a][0], x)
                            + distance(previous[b][0], y)
                        )
                        < 1e-7
                    )
                else:
                    assert not row["motion"]
            history[time, basin] = channels_now
        assert not next(inputs, None) and not next(baseline, None)
        print("Verified against NOAA and pressure ledger", count, flush=True)


def audit(inter):
    with duckdb.connect(config={"threads": "2", "memory_limit": "750MB"}) as db:
        db.read_csv(str(inter)).create("reports")
        db.read_parquet(str(root / "data/atlas.parquet")).create("atlas")
        total = 0
        for metric in ("position", "pressure", "wind", "motion"):
            db.execute(f"""create or replace temp table expanded as
                select sid,season,utc,basin,lat,(lon+360)%360 as lng,
                unnest(['all',"left"||'~'||"right"]) as pair_id,
                {metric} as val from reports where {metric} is not null""")
            for area in ["world", "basin", "5", "10"]:
                loc = "basin" if area == "basin" else f"'{area}'"
                col = (
                    f"floor(lng/{area})*{area},floor(lat/{area})*{area}"
                    if area.isnumeric()
                    else "NULL::INT,NULL::INT"
                )
                where = (
                    "area in ('NI','SI','SP','WP','NA','EP','SA')"
                    if area == "basin"
                    else f"area='{area}'"
                )
                query = f"""with clock as (
                   select {loc} as region, {col.split(",")[0]} as x,{col.split(",")[1]} as y,
                   sid,season,utc,pair_id as pair,avg(abs(val)) as gap,avg(val) as signed_gap,
                   sum(abs(val)) as amount,count(*) as k from expanded group by all),
                 storm as (
                   select region,x,y,sid,pair,season,count(*) as ticks,sum(k) as n,
                   avg(gap) as g,avg(signed_gap) as d,sum(amount) as mass from clock group by all),
                 expected as (
                   select region as area,x as west,y as south,pair,
                   unnest_period as period,count(*) as ns,count(distinct season) as ny,sum(ticks) as nt,sum(n) as np,
                   avg(g) as m,stddev_samp(g) as sd,avg(d) as sign_d,sum(mass)/sum(n) as pool from
                   (select *,unnest(['all',case when season<1995 then '1980-1994' when season<2010 then '1995-2009' else '2010-2024' end]) unnest_period from storm)
                   group by all),
                 actual as (from atlas where metric='{metric}' and {where})
                 select ns,ny,nt,np,m,sd,sign_d,pool,storms,seasons,times,comparisons,mean_abs,sd_storm,mean_signed,mean_pooled,expected.pair
                 from expected full join actual on expected.area=actual.area and expected.period=actual.period and expected.pair=actual.pair
                 and expected.west is not distinct from actual.west and expected.south is not distinct from actual.south"""
                for r in db.execute(query).fetchall():
                    assert r[:4] == r[8:12], r
                    for j in range(4):
                        if (
                            r[0] < 10
                            or r[1] < 5
                            or j == 2
                            and (r[-1] == "all" or metric == "position")
                        ):
                            assert r[12 + j] is None
                        else:
                            assert abs(r[4 + j] - r[12 + j]) <= 0.00005001, r
                    total += 1
        print("Verified SQL groups", total)


if __name__ == "__main__":
    assert __debug__
    raw, inter = map(Path, sys.argv[1:])
    replay(raw, inter)
    audit(inter)
