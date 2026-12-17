"""Independent profile, block-order and multiplicity checks for Study 11."""

from itertools import permutations

import duckdb
import numpy as np
from agencies import read
from source import root


def direct_scores(values):
    x = np.array(values)
    return np.sign(x[:, None] - x).sum(axis=1)


def recount(x, row):
    # Reconstruct annual index vectors, including all fixed positions. Same RNG stream.
    n = len(x)
    b = int(row["block"])
    groups, rem = divmod(n, b)
    left = rem if row["fixed_end"] == "head" else 0
    if groups <= 8:
        index = np.asarray(list(permutations(range(groups))))
    else:
        rng = np.random.Generator(np.random.PCG64(20261216 + groups))
        index = rng.permuted(
            np.tile(np.arange(groups, dtype=np.int16), (49999, 1)), axis=1
        )
    v = direct_scores(x)
    obs = max(abs(v.cumsum()[5 : n - 6]))
    count = 0
    for start in range(0, len(index), 2500):
        ids = index[start : start + 2500]
        order = np.tile(np.arange(n), (len(ids), 1))
        for j in range(b):
            order[:, left + j : left + b * groups : b] = left + ids * b + j
        # A suffix scan reverses the sign but leaves the absolute maximum unchanged.
        u = np.cumsum(v[order[:, ::-1]], axis=1)[:, 5 : n - 6]
        count += int((np.max(np.abs(u), axis=1) >= obs).sum())
    if count != int(row["exceed"]) or len(index) != int(row["draws"]):
        raise ValueError(("permutations", row))


def verify(out, dest):
    with duckdb.connect(config={"threads": "2"}) as db:
        q = db.execute
        for name, file in [
            ("rust", dest),
            ("profile", out / "break_profile.csv"),
            ("annual", out / "break_annual.csv"),
            ("tests", out / "break_tests.csv"),
            ("base", root / "data/regime_annual.csv"),
        ]:
            db.read_csv(str(file), header=True).create(name)
        sql = """select series,weight,year,u from profile"""
        if q(
            f"(from rust except all {sql}) union all ({sql} except all from rust)"
        ).fetchall():
            raise ValueError("rank disagreements")
        diff = q("""with vals as (
          select series,year,100.0 / if(series in ('tokyo','reu'),100,1) * sum_means / storm_years as v, 'storm' w from base where reports>0
          union all select series,year,100.0 / if(series in ('tokyo','reu'),100,1) * total / reports,'report' from base where reports>0),
          calc as (select p.series,p.weight,p.year,avg(v) filter(a.year<p.year) earlier,avg(v) filter(a.year>=p.year) later
          from profile p join vals a on p.series=a.series and p.weight=a.w join annual y on y.year=a.year and y.series=a.series where y.included=1 group by all)
          select count(*) from calc join profile using(series,weight,year) where abs(earlier-"before")>0.0000011 or abs(later-"after")>0.0000011 or abs(later-earlier-delta)>0.0000016""").fetchone()[
            0
        ]
        if diff:
            raise ValueError("mean disagreements")
        errors = q("""with step as (select *, (exceed+(method='mc')::int)/(draws+(method='mc')::int) as prob from tests),
        ranked as (select *,prob*(12-row_number() over (partition by weight,block,fixed_end order by prob,series)) raw from step),
        corrected as (select *,least(1,max(raw) over (partition by weight,block,fixed_end order by prob,series rows unbounded preceding)) adj from ranked)
        select count(*) from corrected where abs(holm-adj)>1e-9 or abs(p-prob)>1e-9 or pass_05!=(adj<=0.05)::int""").fetchone()[
            0
        ]
        if errors:
            raise ValueError("Holm disagreements")
        print(
            "PASS Rust pairwise scores and SQL checks on",
            q("select count(*) from rust").fetchone()[0],
            "candidate splits",
        )
    data = read(out, "break_annual")
    for r in read(out, "break_tests"):
        a = [
            round(float(t[r["weight"]]) * 1e6)
            for t in data
            if t["series"] == r["series"] and t["included"] == "1"
        ]
        recount(a, r)
    print(
        "PASS reversed suffix checks on all permutation counts and SQL Holm adjustments"
    )
