"""Generate and verify the public differences. Only rebuilding needs DuckDB."""

import base64, csv, gzip, sys
from collections import defaultdict
from pathlib import Path
from source import root

TRANSITIONS = [
    ("modern", "v04r00", "v04r01", 2022),
    ("legacy", "v03r09", "v04r00", 2015),
]
TABLES = ("revision_panel", "revision_events")
KEY = "transition,sid,season,basin,provider,metric"
EVENT = KEY + ",utc,delta,crossing"
PANEL = (
    KEY
    + ",name,old_only,new_only,matched,changed,grid_equal,large,entered,exited,net,magnitude,largest,common_extreme,total_extreme,support"
)


def read(folder, stem):
    with (folder / (stem + ".csv")).open(encoding="ascii") as f:
        yield from csv.DictReader(f)


def payload(folder):
    data = b"\n".join((folder / (stem + ".csv")).read_bytes() for stem in TABLES)
    return (
        b'window.REVISIONS="' + base64.b64encode(gzip.compress(data, mtime=0)) + b'";\n'
    )


def build(src, out, transitions=TRANSITIONS):
    import duckdb

    db = duckdb.connect(config={"threads": 3, "memory_limit": "1200MB"})
    out.mkdir(exist_ok=True, parents=True)
    db.execute("set preserve_insertion_order=false")
    for tag in sorted({s for _, x, y, z in transitions for s in (x, y)}):
        path = src / (tag + ".csv")
        gate = (
            "qualify count(*) over (partition by sid,utc,provider)=1"
            if tag == "v03r09"
            else ""
        )
        db.execute(
            f"""create table {tag} as
          unpivot (select sid,season::integer season,basin,utc,name,provider,wind::decimal(10,4) wind,pressure::decimal(10,4) pressure
          from read_csv(?,header=true,all_varchar=true) {gate}) on wind,pressure into name metric value v""",
            [str(path)],
        )
        dup = db.execute(
            f"select sid,utc,provider,metric from {tag} group by all having count(*)>1 limit 1"
        ).fetchone()
        if dup:
            raise ValueError((tag, dup))
    for i, (transition, left, right, stop) in enumerate(transitions):
        for name, tag in [("earlier", left), ("later", right)]:
            db.execute(
                f"create or replace view {name} as select * from {tag} where season between 1851 and {stop}"
            )
        db.execute((root / "scripts/revisions.sql").read_text())
        for dest, query in [
            ("groups_out", "select * from panel"),
            (
                "events_out",
                "select sid,season,basin,provider,metric,utc,delta,crossing from diff where delta<>0",
            ),
        ]:
            op = f"insert into {dest}" if i else f"create table {dest} as"
            db.execute(f"{op} select '{transition}' as transition, * from ({query})")
        print(
            transition,
            db.execute(
                "select metric,sum(matched),sum(changed),sum(grid_equal),sum(entered),sum(exited) from panel group by metric order by metric"
            ).fetchall(),
            flush=True,
        )
    for stem, table in zip(TABLES, ["groups_out", "events_out"]):
        query = (
            f"from {table} order by transition desc,season,basin,sid,provider,metric"
            + (",utc" if table == "events_out" else "")
        )
        db.execute(
            f"copy ({query}) to ? (format csv,header true,null '')",
            [str(out / (stem + ".csv"))],
        )
        db.execute(
            f"copy ({query}) to ? (format parquet,compression zstd)",
            [str(out / (stem + ".parquet"))],
        )
    db.close()
    (out / "revision.js").write_bytes(payload(out))


def key(r):
    return tuple(r[c] for c in KEY.split(","))


def ensure(ok, k):
    if not ok:
        raise ValueError(k)


def verify(folder, bundle):
    import json

    text = bundle.read_text().removeprefix("window.REVISIONS=").rstrip(";\n")
    ensure(
        gzip.decompress(base64.b64decode(json.loads(text)))
        == b"\n".join((folder / (s + ".csv")).read_bytes() for s in TABLES),
        "stale explorer",
    )
    changes = defaultdict(dict)
    for r in read(folder, "revision_events"):
        k = key(r)
        ensure(r["utc"] not in changes[k] and int(r["delta"]) != 0, k)
        d, c = int(r["delta"]), int(r["crossing"])
        ensure(
            c in [-1, 0, 1] and (c == 0 or (d * c > 0) == (r["metric"] == "wind")), k
        )
        changes[k][r["utc"]] = (d, c)
    seen = set()
    totals = defaultdict(lambda: [0] * 7)
    for r in read(folder, "revision_panel"):
        k = key(r)
        ensure(k not in seen and r["transition"] in ("modern", "legacy"), k)
        seen.add(k)
        n, old, new = map(int, [r["matched"], r["old_only"], r["new_only"]])
        v = list(changes.pop(k, {}).values())
        ensure(
            n + old + new > 0
            and min(n, old, new) >= 0
            and 0 <= int(r["grid_equal"]) <= n - len(v),
            k,
        )
        if r["transition"] == "modern":
            ensure(int(r["grid_equal"]) == 0, k)
        vals = [
            len(v),
            sum(abs(d) >= 5 for d, c in v),
            sum(c == 1 for d, c in v),
            sum(c == -1 for d, c in v),
        ]
        ensure(
            vals == [int(r[x]) for x in ("changed", "large", "entered", "exited")], k
        )
        if n:
            ensure(
                [
                    sum(d for d, c in v),
                    sum(abs(d) for d, c in v),
                    max([abs(d) for d, c in v] + [0]),
                ]
                == [int(r[x]) for x in ("net", "magnitude", "largest")],
                k,
            )
            ensure(
                int(r["common_extreme"]) + int(r["support"]) == int(r["total_extreme"]),
                k,
            )
            ensure(abs(int(r["common_extreme"])) <= int(r["largest"]), k)
            if not old + new:
                ensure(int(r["support"]) == 0, k)
        else:
            ensure(
                all(
                    r[x] == ""
                    for x in [
                        "net",
                        "magnitude",
                        "largest",
                        "common_extreme",
                        "support",
                    ]
                ),
                k,
            )
        dest = totals[(r["transition"], r["metric"])]
        for i, x in enumerate([n, old, new, *vals]):
            dest[i] += x
    ensure(not changes, "orphan event")
    print(
        "PASS event deltas, one-sided counts, extreme decomposition and browser bundle",
        len(seen),
        dict(totals),
    )


def verify_support(folder):
    from collections import Counter

    expected = Counter()
    for r in read(folder, "revision_panel"):
        for side, k in [("earlier", "old_only"), ("later", "new_only")]:
            if int(r[k]):
                expected[
                    r["transition"], side, r["metric"], r["basin"], r["provider"]
                ] += int(r[k])
    actual = Counter()
    for r in read(folder, "revision_support"):
        ensure(
            r["unmatched_at"] in ["sid", "season", "basin", "utc", "provider", "field"]
            and int(r["reports"]) > 0,
            r,
        )
        actual[tuple(r.values())[:5]] += int(r["reports"])
    ensure(actual == expected, "mismatched eligibility ledger")
    print("PASS coverage audit balances for both release pairs", sum(actual.values()))


if __name__ == "__main__":
    src, out = map(Path, sys.argv[1:3])
    build(src, out)
    verify(out, out / "revision.js")
