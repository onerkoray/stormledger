"""Study 10. Temporal evidence, not an automated breakpoint detector."""

import argparse
import csv
import json
import math
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from agencies import read, write
from source import fetch, root

DATA = root / "data"
YEARS = range(1980, 2025)
EVENTS = json.loads((DATA / "regime_events.json").read_text(encoding="utf8"))
NAMES = ["regime_annual", "regime_hko", "regime_radii", "regime_windows", "regime_history"]
RADIUS = ["atl34", "atlrmw", "pac34", "pacrmw"]


def validate(events):
    ids = set()
    for r in events:
        k = r["series"]
        if (
            not k.isalnum()
            or k in ids
            or not 1980 <= r["start"] <= r["end"] <= 2024
            or r["unit"] not in ("%", "kt", "hPa")
            or not r["url"].startswith("https://")
            or not r["citation"].strip()
        ):
            raise ValueError(k)
        ids.add(k)
    if ids != set(RADIUS + ["cma", "hko", "imd", "nadi", "reu", "bom", "tokyo"]):
        raise ValueError("wrong series")


def aggregate(path, out):
    annual = defaultdict(list)
    with path.open() as f:
        for k, y, _sid, n, x in list(csv.reader(f))[1:]:
            annual[k, int(y)].append((int(n), int(x)))
    rows = []
    for e in EVENTS:
        for y in YEARS:
            k = e["series"]
            a = annual.pop((k, y), [])
            rows.append(
                [
                    k,
                    y,
                    len(a),
                    sum(n for n, _ in a),
                    sum(x for _, x in a),
                    f"{math.fsum(x / n for n, x in a):.12f}",
                ]
            )
    if annual:
        raise ValueError("unexpected series or years")
    write(out, NAMES[0], "series year storm_years reports total sum_means", rows)


def group(data, name, keys):
    rows = read(data, name)
    if [(r.get("series", "hko"), int(r["year"])) for r in rows] != keys:
        raise ValueError("key mismatch " + name)
    return {
        (k, y): {
            col: int(v) if col != "sum_means" else float(v)
            for col, v in r.items()
            if col not in ("series", "year")
        }
        for (k, y), r in zip(keys, rows, strict=True)
    }


def bounds(e, w):
    return range(e["start"] - w, e["start"]), range(e["end"] + 1, e["end"] + 1 + w)


def sums(a, field):
    return math.fsum(r[field] for r in a)


def estimate(a, weight, mult):
    if weight == "storm":
        return mult * sums(a, "sum_means") / sums(a, "storm_years")
    return mult * sums(a, "total") / sums(a, "reports")


def window(e, w, annual):
    k = e["series"]
    before, after = bounds(e, w)
    periods = [
        [annual[k, y] for y in ys if y in YEARS and annual[k, y]["reports"]]
        for ys in (before, after)
    ]
    pre, post = periods
    support = [
        len(pre),
        len(post),
        *[int(sums(rows, "storm_years")) for rows in periods],
    ]
    status = "ok"
    if before.start < 1980 or after.stop > 2025:
        status = "outside"
    elif min(support[:2]) < 3 or min(support[2:]) < 10:
        status = "sparse"
    mult = 100 if e["unit"] == "%" else 1
    for weight in ("storm", "report"):
        row = [k, w, weight, status, *support]
        if status != "ok":
            yield row + [""] * 5
            continue

        def mean(rows, weight=weight):
            return estimate(rows, weight, mult)

        x, y = mean(pre), mean(post)
        ds = [y - mean(pre[:i] + pre[i + 1 :]) for i in range(len(pre))] + [
            mean(post[:i] + post[i + 1 :]) - x for i in range(len(post))
        ]
        yield row + [f"{z:.6f}" for z in (x, y, y - x, min(ds), max(ds))]


def replay(folder, out):
    validate(EVENTS)
    annual = group(folder, NAMES[0], [(e["series"], y) for e in EVENTS for y in YEARS])
    hk = group(folder, NAMES[1], [("hko", y) for y in range(1985, 2025)])
    radii = group(folder, NAMES[2], [(k, y) for k in RADIUS for y in YEARS])
    baseline = {
        int(r["year"]): int(r["native"])
        for r in read(DATA, "agency_annual")
        if r["feed"] == "HKO"
    }
    for (_, y), r in hk.items():
        if not 0 <= r["marked"] <= r["reports"] == baseline[y]:
            raise ValueError("HKO counts")
    for key, r in radii.items():
        if (
            min(r.values()) < 0
            or sum(r.values()) != 2 * r["paired"]
            or r["paired"] > annual[key]["reports"]
            or r["both"] + r["archive_only"] > annual[key]["total"]
        ):
            raise ValueError("invalid paired counts")
    history = []
    for e in EVENTS:
        k = e["series"]
        mult = {"%": 1, "kt": 300, "hPa": 1050}[e["unit"]]
        for y in YEARS:
            a = annual[k, y]
            n, t = a["storm_years"], a["reports"]
            if not (
                0 <= n <= t
                and bool(n) == bool(t)
                and 0 <= a["total"] <= mult * t
                and 0 <= a["sum_means"] <= mult * n
                and bool(a["total"]) == bool(a["sum_means"])
            ):
                raise ValueError("annual counts")

        def first(col, k=k):
            return next((y for y in YEARS if annual[k, y][col] > 0), "")

        prev = [annual[k, y] for y in YEARS if y < e["start"]]
        row = [
            k,
            first("reports"),
            first("total") if mult == 1 else "",
            int(sums(prev, "reports")),
            int(sums(prev, "total")) if mult == 1 else "",
        ]
        if k == "hko":
            p = [v for (_, y), v in hk.items() if y < e["start"]]
            row += ["native", int(sums(p, "reports")), int(sums(p, "marked")), "", ""]
        elif k in RADIUS:
            p = [v for (key, y), v in radii.items() if key == k and y < e["start"]]
            row += [
                "paired",
                int(sums(p, "paired")),
                int(sums(p, "both") + sums(p, "native_only")),
                int(sums(p, "archive_only")),
                int(sums(p, "native_only")),
            ]
        else:
            row += [""] * 5
        history.append(row)
    write(
        out,
        NAMES[4],
        "series first_report first_positive prior_reports prior_positive check_type check_n native_positive archive_only native_only",
        history,
    )
    write(
        out,
        NAMES[3],
        "series width weight status years_before years_after storms_before storms_after before after delta omit_min omit_max",
        (r for e in EVENTS for w in (3, 5, 10) for r in window(e, w, annual)),
    )
    tables = {k: read(folder if k in NAMES[:3] else out, k) for k in NAMES}
    tables["events"] = EVENTS
    (out / "regimes.js").write_text(
        "window.REGIMES=" + json.dumps(tables, separators=(",", ":")) + ";\n"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources", type=Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        if args.sources:
            from regime_audit import verify

            folder = args.sources.resolve()
            raw = folder / "ibtracs.csv"
            fetch(raw)
            extract = out / "private.csv"
            subprocess.run(
                [
                    "cargo",
                    "run",
                    "--release",
                    "--locked",
                    "--offline",
                    "--",
                    "regimes",
                    str(raw),
                    str(extract),
                ],
                cwd=root,
                check=True,
            )
            verify(raw, extract, folder, out)
            aggregate(extract, out)
        replay(out if args.sources else DATA, out)
        for k in NAMES if args.sources else NAMES[3:]:
            if (out / (k + ".csv")).read_bytes() != (DATA / (k + ".csv")).read_bytes():
                raise ValueError(k)
        if (out / "regimes.js").read_bytes() != (
            root / "public/assets/regimes.js"
        ).read_bytes():
            raise ValueError("payload")
        print(
            "PASS regime atlas, period eligibility, provider checks and offline payload"
        )


if __name__ == "__main__":
    main()
