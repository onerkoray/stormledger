"""Offline identity consistency checks. All failures remain active under python -O."""

from identity import read, derive, bundle, key
from source import root
from pathlib import Path
from collections import Counter
import tempfile, csv, json, gzip, base64


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def check():
    data = root / "data"
    with tempfile.TemporaryDirectory() as tmp:
        cases, edges = derive(data, Path(tmp))
        for t in ("cases", "edges", "checks"):
            name = f"identity_{t}.csv"
            need((Path(tmp) / name).read_bytes() == (data / name).read_bytes(), name)
    ledger = Counter()
    for r in cases:
        for m in ["wind", "pressure"]:
            ledger[r["side"], m] += int(r[m])
    support = Counter()
    with (data / "revision_support.csv").open() as f:
        for r in csv.DictReader(f):
            if r["transition"] == "modern" and r["unmatched_at"] == "sid":
                support[r["side"], r["metric"]] += int(r["reports"])
    need(ledger == support and sum(ledger.values()) == 33613, "unbalanced SID ledger")
    ids = {r["sid"]: r for r in cases if r["status"] in ("corroborated", "geometry")}
    allowed = {
        key(r): r
        for r in edges
        if r["status"] in ("corroborated", "geometry") and set(key(r)) <= set(ids)
    }
    need(len(ids) == 2 * len(allowed) == 210, "non-bijective replay")
    seen = set()
    counts = Counter()
    for r in read(data, "replay"):
        a, b = key(r)
        m = r["metric"]
        need((a, b, m) not in seen and (a, b) in allowed, r)
        seen.add((a, b, m))
        need(
            (r["status"], r["grade"])
            == (allowed[a, b]["status"], allowed[a, b]["grade"]),
            r,
        )
        old, new, matched, changed, net, total = [
            int(r[k])
            for k in ("earlier", "later", "matched", "changed", "net", "absolute")
        ]
        need(
            (old, new) == (ids[a][m], ids[b][m])
            and 0 <= changed <= matched <= min(old, new),
            r,
        )
        need(abs(net) <= total and changed <= total and (total - net) % 2 == 0, r)
        counts["matched"] += matched
        counts["changed"] += changed
    need(counts == dict(matched=9015, changed=889), "replay counts")

    sums = Counter()
    for r in read(data, "geometry"):
        if r["old_sid"] == r["new_sid"] or key(r) in allowed:
            group = "same_sid" if r["old_sid"] == r["new_sid"] else "candidate"
            sums[group, "all"] += int(r["common"])
            sums[group, "delta"] += int(r["nature_changes"])
    for r in read(data, "nature"):
        sums[r["cohort"], "all"] -= int(r["clocks"])
        if r["old_label"] != r["new_label"]:
            sums[r["cohort"], "delta"] -= int(r["clocks"])
    need(not any(sums.values()), "nature totals")

    def decode(s):
        return gzip.decompress(
            base64.b64decode(
                json.loads(s.removeprefix("window.IDENTITIES=").rstrip(";\n"))
            )
        )

    need(
        decode((root / "public/assets/identity.js").read_text())
        == decode(bundle(data).decode()),
        "browser mismatch",
    )
    print(
        "PASS linkage graph, audit against Phase 4, one-to-one replay and browser payload"
    )


if __name__ == "__main__":
    check()
