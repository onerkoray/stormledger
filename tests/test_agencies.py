"""Offline tests for Study 08. No original agency records are bundled."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from agencies import (
    COLUMNS,
    SOURCES,
    START,
    get_file,
    grid,
    hemisphere,
    hko,
    hundredths,
    hurdat,
    read,
    reunion,
    root,
    summary,
)
from source import sha


def stats(a, b):
    return dict(zip(COLUMNS.split(), summary(a, b), strict=True))


class AgencyAudit(unittest.TestCase):
    def test_int_coordinates(self):
        self.assertEqual(hundredths("-7.80"), -780)
        self.assertEqual(hemisphere("179.9W", "EW"), -17990)
        with self.assertRaises(ValueError):
            hemisphere("10.0W", "NS")
        with self.assertRaises(ValueError):
            hundredths("1.234")

    def test_grid(self):
        for x, q in [(-105, -11), (-104, -10), (104, 10), (105, 11), (35999, 3600)]:
            self.assertEqual(grid(x), q)

    def test_native_hko(self):
        r = list(
            hko(
                [
                    "title",
                    "title",
                    "title",
                    ",,,,,,0.01,0.01,p,knot,a,b",
                    "X,2001,12,1,3,TS,1050,12530,991,40,,",
                ]
            )
        )
        self.assertEqual(r, [("2001-12-01 03:00:00", "_", 1050, 12530, 991, 40)])
        with self.assertRaises(ValueError):
            list(hko(["", "", "", "bad"]))

    def test_reunion(self):
        self.assertEqual(
            next(
                iter(
                    reunion(
                        [
                            "dat;lat;lon;ventmax;pression",
                            "1999-08-01 06:00:00;-14.78;59.03;;",
                        ]
                    )
                )
            )[2:],
            (-1478, 5903, -1, -1),
        )

    def test_hurdat(self):
        header = "AL011990,TEST,1,"
        line = "19900202, 1515, L, TD, 10.0N, 70.0W, -99, -999," + ",".join(["0"] * 13)
        self.assertEqual(
            list(hurdat([header, line])),
            [("1990-02-02 15:15:00", "AL011990", 1000, 29000, -1, -1)],
        )
        for lines in [[header], [line], [header, header], [header, line, line]]:
            with self.assertRaises(ValueError):
                list(hurdat(lines))

    def test_missing_is_not_complete(self):
        r = ("t", "_", 1000, 8000, -1, 30)
        d = stats([r], [r])
        self.assertEqual(
            (d["exact"], d["comparable"], d["complete_exact"], d["same_pressure"]),
            (1, 0, 0, 0),
        )

    def test_collision(self):
        x = ("t", "_", 1, 2, 1000, 30)
        y = ("t", "_", 10, 20, 990, 40)
        d = stats([x, x], [x, y])
        self.assertEqual(
            (d["shared"], d["exact"], d["different"], d["single"]), (2, 1, 1, 0)
        )

    def test_no_key_substitution(self):
        x = ("t", "AL011990", 1, 2, 1001, 30)
        for y in [("t", "AL021990", 1, 2, 1001, 30), ("u", "AL011990", 1, 2, 1001, 30)]:
            d = stats([x], [y])
            self.assertEqual(
                (d["shared"], d["native_only"], d["archive_only"]), (0, 1, 1)
            )

    def test_field_matches_do_not_imply_joint_match(self):
        a = [("t", "_", 1, 2, 1000, 30), ("t", "_", 3, 4, 990, 45)]
        b = [("t", "_", 1, 2, 990, 45), ("t", "_", 3, 4, 1000, 30)]
        d = stats(a, b)
        self.assertEqual(
            [d[k] for k in ("same_position", "same_pressure", "same_wind", "exact")],
            [2, 2, 2, 0],
        )

    def test_canonical_exception(self):
        h = "CP012024,X,1,"
        row = "20240819, 0600, , DB, 10.0N, 70.0W, 20, 0," + ",".join(["0"] * 13)
        self.assertEqual(next(iter(hurdat([h, row])))[4], -1)
        with self.assertRaises(ValueError):
            list(hurdat([h, row.replace("0600", "1200")]))

    def test_release_balance(self):
        a = read(root / "data", "agency_annual")
        self.assertEqual(len(a), 168)
        self.assertEqual(
            {(r["feed"], int(r["year"])) for r in a},
            {(k, y) for k, start in START.items() for y in range(start, 2025)},
        )
        for r in a:
            v = {k: int(r[k]) for k in COLUMNS.split()}
            for side in ["archive", "native"]:
                self.assertEqual(v[side], v["shared"] + v[side + "_only"])
            self.assertEqual(v["shared"], v["exact"] + v["different"])
            self.assertTrue(v["complete_exact"] <= v["comparable"] <= v["shared"])
            self.assertTrue(
                v["complete_exact"] <= v["exact"] <= v["tenth_exact"] <= v["shared"]
            )
            self.assertTrue(v["single_exact"] <= v["single"] <= v["shared"])

    def test_joint(self):
        a = read(root / "data", "dual_annual")
        self.assertEqual([int(r["year"]) for r in a], list(range(1985, 2025)))
        for r in a:
            self.assertEqual(
                int(r["clocks"]),
                int(r["tokyo"]) + int(r["hko"]) - int(r["both"]) + int(r["neither"]),
            )
            self.assertGreaterEqual(int(r["storms"]), int(r["kept_storms"]))
        self.assertEqual(sum(int(r["both"]) for r in a), 23643)
        self.assertEqual(sum(int(r["clocks"]) for r in a), 23863)

    def test_pinned_inputs(self):
        self.assertEqual(len(SOURCES), 43)
        self.assertEqual(len({m["url"] for m in SOURCES}), 43)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x"
            p.write_text("ab")
            m = {"file": "x", "bytes": 2, "sha256": sha(p)}
            self.assertEqual(p, get_file(Path(d), m))
            p.write_text("ac")
            with self.assertRaises(ValueError):
                get_file(Path(d), m)


if __name__ == "__main__":
    unittest.main()
