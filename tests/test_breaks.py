"""Study 11. Synthetic failure modes, exact probabilities and release contracts."""

import itertools
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from breaks import (
    DATA,
    holm,
    longest,
    peaks,
    profile,
    randomization,
    read,
    starts,
    ticks,
)


def crossing(v, i):
    return sum(int(a > b) - int(a < b) for a in v[:i] for b in v[i:])


class Breaks(unittest.TestCase):
    def test_exhaustive_tied_vectors(self):
        for x in itertools.product(range(3), repeat=6):
            self.assertEqual(
                profile(x, 2).tolist(), [crossing(x, j) for j in (2, 3, 4)]
            )

    def test_constant_no_candidate(self):
        self.assertEqual(peaks(profile([7] * 20)), [])
        self.assertEqual(randomization([7] * 20, 5, "head")[-1], 1)

    def test_upward_step(self):
        self.assertEqual(starts(list(range(1980, 2000)), [1] * 8 + [2] * 12), [1988])

    def test_reversal(self):
        x = [0, 5, 3, 3, 0, 2, 1] * 3
        self.assertEqual(profile(x).tolist(), (-profile(x[::-1])[::-1]).tolist())

    def test_monotone_transform(self):
        x = list(range(18))
        self.assertTrue(np.array_equal(profile(x), profile([j**3 for j in x])))

    def test_smooth_trend_also_peaks(self):
        self.assertEqual(peaks(profile(list(range(20)))), [10])
        self.assertEqual(
            max(abs(profile(list(range(20))))), max(abs(profile([0] * 10 + [1] * 10)))
        )

    def test_tied_dates(self):
        self.assertEqual(peaks(profile(list(range(19)))), [9, 10])

    def test_six_each_side(self):
        self.assertEqual(len(profile([0] * 12)), 1)
        with self.assertRaises(ValueError):
            profile([1] * 11)

    def test_gaps(self):
        self.assertEqual(longest([1, 2, 5, 6]), [1, 2])
        self.assertEqual(longest([1, 2, 5, 6, 7]), [5, 6, 7])
        self.assertEqual(longest([]), [])

    def test_step_down(self):
        self.assertEqual(
            holm({"a": 0.01, "b": 0.03, "c": 0.04}), {"a": 0.03, "b": 0.06, "c": 0.06}
        )
        self.assertEqual(holm({"a": 0.8, "b": 0.8}), {"a": 1, "b": 1})
        with self.assertRaises(ValueError):
            holm({"bad": -1})

    def test_exact_fixed_ends(self):
        x = list(range(19))
        for pos in ("head", "tail"):
            blocks = [x[i : i + 5] for i in range(4 if pos == "head" else 0, 15, 5)]
            mx = max(abs(profile(x)))
            hits = 0
            for order in itertools.permutations(blocks):
                mid = list(itertools.chain(*order))
                v = x[:4] + mid if pos == "head" else mid + x[-4:]
                hits += int(max(abs(crossing(v, i)) for i in range(6, 14)) >= mx)
            self.assertEqual(randomization(x, 5, pos)[3:], (6, hits, hits / 6))

    def test_mc_includes_observed(self):
        _, _, mode, n, h, p = randomization(list(range(26)), 1, "head")
        self.assertEqual(mode, "mc")
        self.assertGreater(p, 0)
        self.assertEqual(p, (h + 1) / (n + 1))

    def test_grid(self):
        self.assertEqual(ticks(0.99999999999), ticks(1))

    def test_missing_is_not_zero(self):
        d = {r["year"]: r for r in read(DATA, "break_annual") if r["series"] == "imd"}
        self.assertEqual(d["1995"]["storm"], "")
        self.assertEqual(d["1996"]["storm"], "0.000000")
        self.assertEqual(d["1982"]["included"], "0")

    def test_out_of_range_anchor(self):
        s = {r["series"]: r for r in read(DATA, "break_summary")}
        self.assertEqual(s["atlrmw"]["offset"], "")
        self.assertEqual(s["reu"]["offset"], "0")
        self.assertEqual(s["pacrmw"]["maxima"], "2")

    def test_model_sensitivity(self):
        a = read(DATA, "break_tests")
        self.assertEqual(len(a), 55)
        for b, n in [("3", 6), ("5", 4)]:
            self.assertEqual(
                sum(
                    int(r["pass_05"])
                    for r in a
                    if (r["weight"], r["block"], r["fixed_end"]) == ("storm", b, "head")
                ),
                n,
            )

    def test_support_sensitivity(self):
        rows = read(DATA, "break_support")
        self.assertEqual(len(rows), 44)
        self.assertEqual(
            [r["years"] for r in rows if r["series"] == "reu"], ["44", "26", "11", "1"]
        )
        self.assertTrue(all((r["split"] == "") == (int(r["years"]) < 18) for r in rows))
        primary = {r["series"]: r["split"] for r in read(DATA, "break_summary")}
        self.assertTrue(
            all(r["split"] == primary[r["series"]] for r in rows if r["minimum"] == "1")
        )

    def test_paired_sources(self):
        rs = read(DATA, "break_native")
        for k in ("atl34", "pac34"):
            pair = [r for r in rs if r["series"] == k]
            self.assertEqual([r["split"] for r in pair], ["2002", "2004"])
            self.assertEqual(pair[0]["reports"], pair[1]["reports"])


if __name__ == "__main__":
    unittest.main()
