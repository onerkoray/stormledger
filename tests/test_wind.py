import sys, random, unittest, itertools
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from wind import rank, tau, period, strategies, diffstats, bounds


class Tests(unittest.TestCase):
    def test_period(self):
        self.assertEqual(
            [period(c) for c in ["TOKYO", "CMA", "NEWDELHI", "jtwc_wp"]], [10, 2, 3, 1]
        )
        with self.assertRaises(ValueError):
            period("OTHER")

    def test_modes(self):
        for m in [(2, 10), (1, 3), (1, 2)]:
            self.assertEqual(strategies("d100", *m), [("ranks", None)])
        self.assertEqual(strategies("all", 1, 10), [("ranks", None)])
        self.assertEqual(strategies("d200", 10, 10), [("native10", 100)])

    def test_boundary(self):
        self.assertEqual(diffstats([64, 63, 65], [63, 64, 64], 100)[-2:], [1, 1])
        self.assertEqual(diffstats([68, 69], [63, 63], 93)[-2:], [1, 0])
        self.assertEqual(diffstats([72, 73], [63, 63], 88)[-2:], [1, 0])

    def test_midrank(self):
        ranks, votes = rank([100] * 4 + [80] * 8 + [10] * 2)
        self.assertEqual(ranks, [2.5] * 4 + [8.5] * 8 + [13.5] * 2)
        self.assertEqual(votes, [1] * 4 + [0.75] * 8 + [0] * 2)

    def test_identical_and_reversed(self):
        self.assertEqual(tau([1, 1, 2], [1, 1, 2]), 1)
        self.assertEqual(tau([1, 1, 2], [2, 2, 1]), -1)
        self.assertIsNone(tau([1, 1, 1], [1, 2, 3]))

    def test_positive_scale(self):
        x = [20, 43, 55, 55, 75, 110, 124, 140, 144, 155, 172]
        self.assertEqual(rank(x), rank([i * 0.93 for i in x]))

    def test_bounds_against_all_lists(self):
        # Small exact oracle with severe ties.
        def sets(v):
            threshold = sorted(v)[-3]
            required = {i for i, z in enumerate(v) if z > threshold}
            ties = [i for i, z in enumerate(v) if z == threshold]
            return [
                required | set(t)
                for t in itertools.combinations(ties, 3 - len(required))
            ]

        def weights(v):
            choices = sets(v)
            return [sum(i in s for s in choices) / len(choices) for i in range(len(v))]

        rnd = random.Random(20261215)
        for _ in range(100):
            a, b = [rnd.choices(range(3), k=7) for _ in range(2)]
            sizes = [len(i & j) for i in sets(a) for j in sets(b)]
            self.assertEqual(
                bounds(weights(a), weights(b), 3), (min(sizes), max(sizes))
            )


if __name__ == "__main__":
    unittest.main()
