"""Use only released inputs and small synthetic reports."""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from provenance import compare, parse_jma, root, tenths, timestamp
from validation import circular_indices, read, resample, split_change, timeshift


def table(name):
    return read(root / "data", name)


class Validation(unittest.TestCase):
    def test_century(self):
        self.assertEqual(timestamp("80010100"), "1980-01-01 00:00:00")
        self.assertEqual(timestamp("00022912"), "2000-02-29 12:00:00")
        with self.assertRaises(ValueError):
            timestamp("01022912")

    def test_native_profile(self):
        a = "66666 9001    1".ljust(80)
        b = "90050612 002 3 060 1200 1001     035".ljust(80)
        self.assertEqual(
            list(parse_jma([a, b])), [("1990-05-06 12:00:00", 60, 1200, 3, 1001, 35)]
        )
        for lines in [[a], [b], [a, a], [a, b + "x"], [a, b, b]]:
            with self.assertRaises(ValueError):
                list(parse_jma(lines))

    def test_grid(self):
        self.assertEqual(tenths("-178.100") % 3600, 1819)
        with self.assertRaises(ValueError):
            tenths("12.05")

    def test_multiset(self):
        a = ("t", 10, 100, 2, 1001, 0)
        b = ("t", 10, 100, 3, 1001, 20)
        values = compare([a, a], [a, b])
        self.assertEqual(values[:7], [2, 2, 2, 2, 1, 1, 1])
        self.assertEqual(values[7], 0)
        self.assertEqual(compare([a], [b])[7:], [1, 0, 0, 0, 1])

    def test_ambiguous_shift(self):
        row = ("2000-03-01 00:00:00", 1, 2)
        self.assertEqual(
            timeshift(
                row, {("2000-02-29 18:00:00", 1, 2), ("2000-03-01 06:00:00", 1, 2)}
            ),
            [-6, 6],
        )

    def test_support(self):
        rows = table("pair_screen")
        self.assertEqual(len(rows), 62)
        self.assertEqual(sum(int(r["included"]) for r in rows), 10)
        for r in rows:
            ok = all(
                int(r["n_" + k]) >= 30 and int(r["years_" + k]) >= 10
                for k in ("early", "middle", "late")
            )
            self.assertEqual(ok, r["included"] == "1")

    def test_repeated_blocks(self):
        k = circular_indices(3, 100, 7)
        self.assertEqual(k.shape, (100, 2, 15))
        self.assertTrue((np.diff(k.reshape(-1, 3), axis=1) % 15 == 1).all())
        self.assertTrue((np.diff(k.reshape(-1, 3), axis=1) < 0).any())
        with self.assertRaises(ValueError):
            circular_indices(4, 5, 2)

    def test_constant_effect(self):
        a = np.ones((2, 15, 2))
        a[0, :, 1] = 10
        a[1, :, 1] = 3
        for k in (1, 3, 5):
            self.assertEqual(
                resample(a, circular_indices(k, 100, 73100 + k)),
                [100, "-7.000000", "-7.000000"],
            )
        self.assertEqual(resample(a * 0, circular_indices(1, 5, 6)), [0, "", ""])

    def test_decomposition(self):
        a = np.array([[10, 20], [14, 56]], float)
        for b in [a, np.array([[4, 11], [19, 19]]), a[::-1]]:
            u, v, x, y, d, m = split_change(a, b)
            self.assertAlmostEqual(v @ y - u @ x, d.sum() + m.sum())
            self.assertTrue(np.allclose(split_change(b, a)[4], -d))
            self.assertTrue(np.allclose(split_change(b, a)[5], -m))

    def test_grade_mass(self):
        for a in table("atlas_seasons"):
            rows = [r for r in table("case_strata") if r["season"] == a["season"]]
            self.assertAlmostEqual(
                sum(float(r["mass"]) for r in rows), float(a["storms"]), 8
            )
            self.assertAlmostEqual(
                sum(float(r["distance_mass"]) for r in rows),
                float(a["sum_storm_means_km"]),
                6,
            )

    def test_flagged_scope(self):
        flags = table("source_exceptions")
        self.assertEqual(len(flags), 79)
        self.assertEqual(len({r["sid"] for r in flags}), 7)
        self.assertEqual(
            sum(abs(int(r["single_offset_hours"] or 0)) == 6 for r in flags), 75
        )
        self.assertEqual(
            [(r["sid"], r["utc"]) for r in flags],
            [
                (r["sid"], r["utc"])
                for r in table("prior_trace")
                if r["prior_main_hits"] == r["prior_identical"] == "1"
            ],
        )

    def test_source_hierarchy(self):
        data = table("source_agreement")
        self.assertEqual(len(data), 135)
        for r in data:
            counts = [
                min(int(r["native"]), int(r["archive"])),
                *[
                    int(r[k])
                    for k in ["utc", "position", "grade", "pressure", "full_match"]
                ],
            ]
            self.assertEqual(counts, sorted(counts, reverse=True))
        case = [r for r in data if r["scope"] == "case"]
        self.assertEqual(sum(int(r["full_match"]) for r in case), 26901)
        self.assertEqual(sum(int(r["archive"]) for r in case), 26980)

    def test_atlas_consistency(self):
        levels = {
            (r["area"], r["pair"], r["period"]): float(r["mean_abs"])
            for r in table("atlas")
            if r["metric"] == "position"
            and r["mean_abs"]
            and r["area"] in ("WP", "SP", "SI")
        }
        for r in table("pair_sensitivity"):
            for col, period in zip(
                ["early", "middle", "late"], ["1980-1994", "1995-2009", "2010-2024"]
            ):
                self.assertLess(
                    abs(float(r[col]) - levels[r["basin"], r["pair"], period]), 0.000051
                )
            self.assertLess(
                abs(float(r["late"]) - float(r["early"]) - float(r["delta"])), 0.000002
            )

    def test_clock_reference(self):
        a, b = table("clock_reference")
        for r in [a, b]:
            self.assertEqual(
                int(r["total"]), sum(int(r[k]) for k in ("none", "single", "multiple"))
            )
        self.assertEqual((a["unique_six"], b["unique_six"]), ("44", "75"))

    def test_clock_closure(self):
        records = table("storm_checks")
        self.assertEqual(sum(int(r["clocks"]) for r in records), 230429)
        self.assertEqual(sum(int(r["exact_clocks"] or 0) for r in records), 26901)
        self.assertTrue(
            all(
                0 <= float(r["capped_km"]) <= min(float(r["mean_km"]), 100)
                for r in records
            )
        )
        self.assertTrue(all(math.isfinite(float(r["mean_km"])) for r in records))


if __name__ == "__main__":
    unittest.main()
