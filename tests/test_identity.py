import sys, unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from identity import read, root, passes, decide


class Identity(unittest.TestCase):
    def test_threshold(self):
        x = dict(common=6, old_n=20, new_n=10, median_km=50, p90_km=125)
        self.assertTrue(passes(x, "central"))
        for k, v in [("common", 5), ("median_km", 50.0001), ("p90_km", 125.0001)]:
            self.assertFalse(passes({**x, k: v}, "central"))

    def test_nested(self):
        for n in range(1, 17):
            for d in [0, 25, 50, 75, 100, 125, 200, 201]:
                x = dict(common=n, old_n=16, new_n=24, median_km=d, p90_km=2 * d)
                b = [passes(x, k) for k in ("strict", "central", "wide")]
                self.assertEqual(sorted(b), b)

    def test_split_and_merge(self):
        d = Counter(a=1, b=2), Counter(a=1, b=2)
        e = dict(grade="central", atcf="same")
        self.assertEqual(decide("a", "b", e, d, d, False), "merge")
        self.assertEqual(decide("b", "a", e, d, d, False), "split")
        self.assertEqual(decide("a", "a", e, d, d, False), "same_sid")

    def test_do_not_force(self):
        single = Counter(a=1), Counter(b=1)
        rival = Counter(a=2), Counter(b=1)
        for atcf, result in [
            ("missing", "geometry"),
            ("same", "corroborated"),
            ("partial", "code_review"),
            ("conflict", "code_review"),
        ]:
            e = dict(grade="strict", atcf=atcf)
            self.assertEqual(decide("a", "b", e, single, single, False), result)
            self.assertEqual(decide("a", "b", e, single, rival, False), "rival")
            self.assertEqual(decide("a", "b", e, single, single, True), "reserved")

    def test_real_branches(self):
        edges = list(read(root / "data", "edges"))
        self.assertEqual(
            sorted(int(x["common"]) for x in edges if x["old_sid"] == "2018136N11054"),
            [19, 25],
        )
        self.assertEqual(
            sorted(int(x["common"]) for x in edges if x["new_sid"] == "2021025S14138"),
            [7, 11, 25],
        )

    def test_accounting(self):
        cases = list(read(root / "data", "cases"))
        self.assertEqual(
            Counter(r["side"] for r in cases), {"earlier": 145, "later": 263}
        )
        self.assertEqual(len(set(r["sid"] for r in cases)), 408)
        self.assertEqual(sum(int(r["pressure"]) + int(r["wind"]) for r in cases), 33613)

    def test_scenarios(self):
        a = list(read(root / "data", "replay"))
        roles = {r["sid"] for r in read(root / "data", "cases") if r["other_role"]}
        b = [r for r in a if r["status"] == "corroborated"]
        c = [
            r
            for r in b
            if r["grade"] == "strict" and not {r["old_sid"], r["new_sid"]} & roles
        ]
        for rows, n, m, d in [
            (a, 105, 9015, 889),
            (b, 94, 8494, 831),
            (c, 77, 6742, 823),
        ]:
            self.assertEqual(len(set(r["old_sid"] for r in rows)), n)
            self.assertEqual(len(set(r["new_sid"] for r in rows)), n)
            self.assertEqual(sum(int(r["matched"]) for r in rows), m)
            self.assertEqual(sum(int(r["changed"]) for r in rows), d)

    def test_controls(self):
        checks = {r["cohort"]: r for r in read(root / "data", "checks")}
        self.assertEqual(
            [int(checks["same_sid"][k]) for k in ("strict", "central", "wide")],
            [12063, 12413, 12474],
        )
        self.assertEqual(
            [int(checks["different_sid"][k]) for k in ("strict", "central", "wide")],
            [108, 117, 122],
        )


if __name__ == "__main__":
    unittest.main()
