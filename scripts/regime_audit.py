"""Study 10. Independent SQL verification of private Rust cells and provider checks."""

import csv
from collections import Counter
from datetime import datetime

import duckdb
from agencies import SOURCES, get_file, write


def observations(db, raw):
    q = db.execute
    db.read_csv(str(raw), all_varchar=True, header=True).create_view(
        "archive", replace=True
    )
    q("""create or replace table obs as select sid,iso_time t,left(iso_time,4)::int y,iflag,
    usa_agency src,usa_atcf_id code,try_cast(usa_wind as int) uw,
    greatest(try_cast(usa_r34_ne as int),try_cast(usa_r34_se as int),try_cast(usa_r34_sw as int),try_cast(usa_r34_nw as int),0)>0 q34,
    coalesce(try_cast(usa_rmw as int),0)>0 rmw,
    trim(hko_cat) hk, trim(cma_cat) cm,trim(newdelhi_grade) im,
    try_cast(tokyo_wind as int) tw,try_cast(tokyo_pres as int) tp,
    try_cast(reunion_ci as double) ci,try_cast(reunion_wind as int) rw,
    try_cast(bom_pres as int) bp,trim(bom_pres_method) bm,try_cast(nadi_wind as int) nw,
    try_cast(nadi_cat as int) nc
    from archive where nature='TS' and track_type='main' and left(iso_time,4) between '1980' and '2024'""")


def diagnostics():
    rules = [
        ("cma", 3, "cm!=''", "cm in ('5','6')"),
        ("hko", 4, "hk!=''", "hk in ('ST','SuperT')"),
        ("imd", 6, "im!=''", "im='ESCS'"),
        ("reu", 7, "rw between 1 and 300 and ci=4", "rw"),
        ("bom", 8, "bp between 850 and 1050", "bm='6'"),
        ("tokyo", 2, "tw=50 and tp between 850 and 1050", "tp"),
        ("nadi", 9, "nw between 34 and 300", "coalesce(nc,0) between 1 and 5"),
    ]
    for k, src in [("atl", "hurdat_atl"), ("pac", "hurdat_epa")]:
        for suffix, expr in [("34", "q34"), ("rmw", "rmw")]:
            rules.append(
                (k + suffix, 1, f"src='{src}' and uw between 34 and 300", expr)
            )
    return rules


def verify(raw, extract, folder, out):
    with duckdb.connect(config={"threads": "2", "memory_limit": "640MB"}) as db:
        q = db.execute
        observations(db, raw)
        early = q(
            """select sid,t from obs where im='ESCS' and iflag[6] in ('O','V') and y<2015"""
        ).fetchall()
        if early != [("1982309N12066", "1982-11-08 12:00:00")]:
            raise ValueError("early IMD label")
        rules = diagnostics()
        union = " union all ".join(
            f"""select '{k}' series,y,sid,count(*) n,sum(({v})::int) total from obs where iflag[{j}] in ('O','V') and {cond} group by all"""
            for k, j, cond, v in rules
        )
        db.read_csv(str(extract), header=True).create("rust")
        q("create table audit as " + union)
        if q(
            "(from audit except all from rust) union all (from rust except all from audit)"
        ).fetchall():
            raise ValueError("Rust / SQL mismatch")
        print(
            "PASS independent DuckDB check on",
            q("select count(*) from audit").fetchone()[0],
            "series–SID–year cells",
        )
        files = {
            m["file"]: get_file(folder, m)
            for m in SOURCES
            if m["feed"] in ("ATL", "PAC", "HKO")
        }
        labels = Counter()
        for key, file in files.items():
            if not key.startswith("hko"):
                continue
            with file.open(encoding="utf-8-sig") as f:
                for r in list(csv.reader(f))[4:]:
                    if len(r) != 12 or r[5] not in (
                        "TD",
                        "TS",
                        "STS",
                        "LOW",
                        "T",
                        "ST",
                        "SuperT",
                    ):
                        raise ValueError("HKO label")
                    labels[int(r[1]), int(r[5] in ("ST", "SuperT"))] += 1
        write(
            out,
            "regime_hko",
            "year reports marked",
            [[y, labels[y, 0] + labels[y, 1], labels[y, 1]] for y in range(1985, 2025)],
        )
        native = []
        for src, file in [
            ("hurdat_atl", files["nhc.txt"]),
            ("hurdat_epa", files["ep.txt"]),
        ]:
            with file.open() as f:
                left = 0
                for r in csv.reader(f, skipinitialspace=True):
                    if len(r) == 4:
                        if left:
                            raise ValueError("block")
                        code, left = r[0], int(r[2])
                        continue
                    if len(r) != 21 or not left:
                        raise ValueError("record")
                    left -= 1
                    if 1980 <= int(r[0][:4]) <= 2024 and 34 <= int(r[6]) <= 300:
                        stamp = datetime.strptime(r[0] + r[1], "%Y%m%d%H%M").isoformat(
                            " "
                        )
                        native.append(
                            (
                                src,
                                code,
                                stamp,
                                max(map(int, r[8:12])) > 0,
                                int(r[20]) > 0,
                            )
                        )
                if left:
                    raise ValueError("incomplete file")
        tmp = out / "private_radii.csv"
        with tmp.open("w") as f:
            w = csv.writer(f)
            w.writerow(["src", "code", "t", "r34", "rmax"])
            w.writerows(native)
        db.read_csv(str(tmp), all_varchar=True, header=True).create("direct")
        tmp.unlink()
        q(
            """create table ib as select * from obs where iflag[1] in ('O','V') and src in ('hurdat_atl','hurdat_epa') and uw between 34 and 300"""
        )
        for table in ("direct", "ib"):
            if q(
                f"select count(*)-count(distinct (src,code,t)) from {table}"
            ).fetchone()[0]:
                raise ValueError("ambiguous key")
        rows = []
        for src, prefix in [("hurdat_atl", "atl"), ("hurdat_epa", "pac")]:
            for k, x, z in [("34", "q34", "r34"), ("rmw", "rmw", "rmax")]:
                byyear = {
                    y: a
                    for y, *a in q(
                        f"""select y,count(*), countif({x} and {z}::bool), countif({x} and not {z}::bool),countif(not {x} and {z}::bool),countif(not {x} and not {z}::bool)
                from ib join direct using(src,code,t) where src=? group by y""",
                        [src],
                    ).fetchall()
                }
                for y in range(1980, 2025):
                    rows.append([prefix + k, y, *byyear.get(y, [0] * 5)])
        write(
            out,
            "regime_radii",
            "series year paired both archive_only native_only neither",
            rows,
        )
