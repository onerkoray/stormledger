"""Offline validation against published tables and the actual browser payload."""

import base64
import csv
import gzip
import sys
import unittest
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from atlas import areas, reduce_rows, root, summary
from atlas_contrast import contrast


class Atlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = root / "data/atlas.csv"
        with cls.path.open() as f:
            cls.rows = list(csv.DictReader(f))

    def test_grid(self):
        for x, west in [
            (-0.01, 350),
            (-180, 180),
            (180, 180),
            (360, 0),
            (0, 0),
            (9.9999, 0),
            (10, 10),
        ]:
            self.assertIn(("1995-2009", "10", west, -10), areas(1995, "WP", -0.01, x))

    def test_independent_support_rules(self):
        for n, y, shown in [(9, 5, False), (10, 4, False), (10, 5, True)]:
            self.assertEqual(
                bool(
                    summary(
                        ("position", "all", "all"), [n, (1 << y) - 1, n, n, 0, 0, 0, 0]
                    )[10]
                ),
                shown,
            )

    def test_equal_storm_and_clock_weights(self):
        rows = []
        for j in range(10):
            for t, left, right, v in (
                [
                    ("x", "A", "B", 6),
                    ("x", "A", "C", 12),
                    ("x", "B", "C", 6),
                    ("y", "A", "B", 0),
                ]
                if not j
                else [("z", "A", "B", 0)]
            ):
                rows.append(
                    [
                        str(j),
                        str(1980 + j),
                        "WP",
                        t,
                        "1",
                        "179",
                        left,
                        right,
                        str(v),
                        "",
                        "",
                        "",
                    ]
                )
        world = next(r for r in reduce_rows(rows) if r[1:4] == ["all", "all", "world"])
        self.assertEqual(world[6:], [10, 10, 11, 13, "0.4000", "1.2649", "", "1.8462"])

    def test_no_split_storm(self):
        with self.assertRaises(ValueError):
            list(
                reduce_rows(
                    [
                        [sid, "1980", "SI", "t", "0", "0", "A", "B", "0", "", "", ""]
                        for sid in "aba"
                    ]
                )
            )

    def test_parquet(self):
        with duckdb.connect() as db:
            db.read_csv(str(self.path)).create("a")
            db.read_parquet(str(self.path.with_suffix(".parquet"))).create("b")
            self.assertEqual(
                db.sql(
                    "(from a except all from b) union all (from b except all from a)"
                ).fetchall(),
                [],
            )

    def test_browser_payload(self):
        payload = (root / "public/assets/atlas.js").read_text().split('"')
        self.assertEqual(
            gzip.decompress(base64.b64decode(payload[1])), self.path.read_bytes()
        )
        self.assertTrue(payload[3].startswith("M") and payload[3].endswith("Z"))

    def test_exposure_and_unique_keys(self):
        self.assertEqual(len(self.rows), 34841)
        self.assertEqual(
            len({tuple(list(r.values())[:6]) for r in self.rows}), len(self.rows)
        )
        for r in self.rows:
            n, y, t, c = map(
                int, (r["storms"], r["seasons"], r["times"], r["comparisons"])
            )
            self.assertTrue(y <= n <= t <= c)
            ok = n >= 10 and y >= 5
            for k in ["mean_abs", "sd_storm", "mean_pooled"]:
                self.assertEqual(bool(r[k]), ok)
            self.assertEqual(
                bool(r["mean_signed"]),
                ok and r["pair"] != "all" and r["metric"] != "position",
            )
            if r["south"]:
                self.assertTrue(-60 <= int(r["south"]) <= 60 - int(r["area"]))

    def test_closure(self):
        for metric, total in zip(
            ["position", "pressure", "wind", "motion"], [230429, 167928, 37788, 189507]
        ):
            rows = [
                r
                for r in self.rows
                if r["metric"] == metric and r["period"] == r["pair"] == "all"
            ]
            self.assertFalse(any(r["area"] in ("NA", "SA") for r in rows))
            for group in [["5"], ["10"], ["world"], ["WP", "SP", "NI", "SI", "EP"]]:
                self.assertEqual(
                    sum(int(r["comparisons"]) for r in rows if r["area"] in group),
                    total,
                )

    def test_stable_spatial_support(self):
        for pair, g, n, smaller in [
            ("all", "10", 56, 56),
            ("all", "5", 131, 129),
            ("TOKYO~HKO", "10", 22, 20),
            ("TOKYO~HKO", "5", 58, 50),
        ]:
            cells = {}
            for r in self.rows:
                if (
                    r["metric"] == "position"
                    and r["area"] == g
                    and r["pair"] == pair
                    and r["mean_abs"]
                    and r["period"] != "all"
                ):
                    cells.setdefault((r["west"], r["south"]), {})[r["period"]] = float(
                        r["mean_abs"]
                    )
            eligible = [
                list(map(d.get, sorted(d))) for d in cells.values() if len(d) == 3
            ]
            self.assertEqual(
                (len(eligible), sum(v[2] < v[0] for v in eligible)), (n, smaller)
            )

    def test_cluster_replay(self):
        with (root / "data/atlas_seasons.csv").open() as f:
            series = [(int(y), int(n), float(x)) for y, n, x in list(csv.reader(f))[1:]]
        with (root / "data/atlas_contrast.csv").open() as f:
            self.assertEqual(contrast(series), list(csv.reader(f))[1][2:])
        wp = sorted(
            (r["period"], r["mean_abs"])
            for r in self.rows
            if r["metric"] == "position"
            and r["pair"] == "TOKYO~HKO"
            and r["area"] == "WP"
            and r["period"] != "all"
        )
        self.assertEqual([q for _, q in wp], contrast(series)[:3])


if __name__ == "__main__":
    unittest.main()
