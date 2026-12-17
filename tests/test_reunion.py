"""Study 09. Exhaustive small matchings, synthetic observations and release checks."""

import sys
import tempfile
import unittest
from itertools import combinations_with_replacement, permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from reunion import (
    DATA,
    METRICS,
    NAMES,
    annual,
    bounds,
    contributions,
    even,
    pattern,
    read,
    replay,
)


def obs(x, p, w, t="t"):
    return (t, "_", x, 1230, p, w)


class Reunion(unittest.TestCase):
    def test_all_injections(self):
        bags = [
            list(t)
            for n in range(5)
            for t in combinations_with_replacement(range(3), n)
        ]
        for a in bags:
            for b in bags:
                if len(a) > len(b):
                    continue
                possible = [
                    sum(x == y for x, y in zip(a, r, strict=True))
                    for r in permutations(b, len(a))
                ]
                expected = (min(possible), max(possible))
                self.assertEqual(bounds(a, b), expected)
                self.assertEqual(bounds(b, a), expected)

    def test_additive(self):
        self.assertEqual(contributions([10, 8, 7, 5, 9, 7, 6, 4]), [12, 18, 6])

    def test_one_joint_loss(self):
        self.assertEqual(contributions([1, 0, 0, 0, 0, 0, 0, 0]), [2, 2, 2])

    def test_invalid_lattice(self):
        with self.assertRaises(ValueError):
            contributions([1, 1, 1, 1, 0, 1, 1, 0])

    def test_round_half_even(self):
        self.assertEqual(
            list(map(even, [-115, -105, -95, 95, 105, 115])),
            [-12, -10, -10, 10, 10, 12],
        )

    def test_missing(self):
        self.assertEqual(pattern(((0, 1), -1, 24), ((0, 1), -1, 24)), 0)
        self.assertEqual(pattern(((0, 1), -1, 24), ((0, 2), 980, 28)), 13)
        self.assertEqual(pattern(((0, 1), -1, 24), ((0, 1), 980, -1)), 8)

    def test_matched_tie(self):
        l, h, p, s = annual([obs(-105, 970, 55)], [obs(-110, 970, 50)])
        self.assertEqual(l, h)
        self.assertEqual(p[4], 1)
        f = dict(zip(METRICS.split(), s))
        self.assertEqual(
            (f["closer_110"], f["abs_100"], f["abs_110"], f["ties"]), (1, 50, 0, 1)
        )
        _, _, _, s = annual([obs(-105, 970, 50)], [obs(-110, 970, 50)])
        f = dict(zip(METRICS.split(), s))
        self.assertEqual((f["single_grid"], f["even_grid"]), (1, 0))

    def test_timing_and_counts(self):
        a = obs(-100, 980, 45)
        b = obs(-101, 980, 45, "later")
        l, h, p, _s = annual([a, a, b], [a, a, a])
        self.assertEqual(l, h)
        self.assertEqual(h, [2] * 8)
        self.assertEqual(sum(p), 0)

    def test_ambiguous_pairing(self):
        a = obs(-100, 980, 45)
        b = obs(-200, 970, 50)
        l, h, p, _s = annual([a, b], [b, a])
        self.assertEqual((l[7], h[7], sum(p)), (0, 2, 0))

    def test_incomplete_wind(self):
        _, _, p, s = annual([obs(-100, -1, 30)], [obs(-100, -1, 32)])
        f = dict(zip(METRICS.split(), s))
        self.assertEqual(
            (p[4], f["wind_lower"], f["wind_pairs"], f["all_abs_100"]), (1, 0, 1, 20)
        )

    def test_release(self):
        with tempfile.TemporaryDirectory() as d:
            replay(DATA, Path(d))
            self.assertEqual(
                (Path(d) / "reunion_results.csv").read_bytes(),
                (DATA / "reunion_results.csv").read_bytes(),
            )
        r = read(DATA, NAMES[3])[-1]
        self.assertEqual(
            [int(r[k]) for k in ("shared", "rounded", "residual", "even_grid")],
            [15552, 9599, 5953, 8782],
        )

    def test_corrupt_data(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for name in NAMES[:3]:
                path = DATA / (name + ".csv")
                (folder / path.name).write_bytes(path.read_bytes())
            file = folder / "reunion_patterns.csv"
            file.write_text(file.read_text().replace("1987,0,8", "1987,0,9"))
            with self.assertRaises(ValueError):
                replay(folder, folder)

    def test_excluding_one_year(self):
        data = read(DATA, NAMES[3])[:-1]
        for span, direction in ((data[:12], -1), (data[14:], 1)):
            for prefix in ("", "all_"):
                gains = [
                    int(r[prefix + "abs_110"]) - int(r[prefix + "abs_100"])
                    for r in span
                ]
                for g in gains:
                    self.assertGreater(direction * (sum(gains) - g), 0)


if __name__ == "__main__":
    unittest.main()
