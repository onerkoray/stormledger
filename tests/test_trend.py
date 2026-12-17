from pathlib import Path
import unittest, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from trend import regression, hinge, screen, rows, fits
from source import root


class Trends(unittest.TestCase):
    def test_calendar(self):
        t = [1980, 1981, 1983, 1990, 1999]
        for v in regression(t, [(y - 1980) * 0.75 for y in t]):
            self.assertAlmostEqual(v, 7.5)

    def test_constant(self):
        t = list(range(45))
        self.assertEqual(regression(t, [7] * 45), (0,) * 6)
        self.assertEqual(hinge(t, [7] * 45), ("",) * 4)

    def test_invalid(self):
        for t in [[1, 2, 3], [1, 2, 2, 4], [1, 3, 2, 4]]:
            with self.assertRaises(ValueError):
                regression(t, t)

    def test_lags(self):
        t = [1980, 1983, 1986, 1990, 1995]
        y = [1, 4, 2, 8, 1]
        self.assertEqual(regression(t, y, 0), regression(t, y, 2))
        self.assertNotEqual(regression(t, y, 0), regression(t, y, 4))

    def test_hinge(self):
        t = list(range(1980, 2025))
        y = [a - 2 * max(0, a - 1998) for a in t]
        for b, c in zip(hinge(t, y), [1998, 10, -10, 1]):
            self.assertAlmostEqual(b, c)

    def test_gate(self):
        self.assertEqual(screen([], 2000), "sparse")
        self.assertEqual(screen(list(range(2005, 2025)), 2000), "edge")
        self.assertEqual(screen(list(range(2002, 2022)), 2000), "edge")
        self.assertEqual(screen(list(range(2002, 2022)) + [2024], 2000), "ok")

    def test_duplicate(self):
        a = next(rows(root / "data/trend_annual.csv"))
        with self.assertRaises(ValueError):
            list(fits([a, a]))

    def test_published(self):
        data = list(rows(root / "data/trend_fits.csv"))
        self.assertEqual(len(data), 168)
        self.assertEqual(sum(r["status"] == "ok" for r in data), 104)
        for r in data:
            if r["status"] != "ok":
                self.assertFalse(any(list(r.values())[11:]))
                continue
            self.assertAlmostEqual(
                float(r["a_slope"]) - float(r["b_slope"]),
                float(r["gap_slope"]),
                places=7,
            )
            if r["scale"] == "sea93":
                other = next(
                    s
                    for s in data
                    if s["scale"] == "legacy88"
                    and tuple(s.values())[:5] == tuple(r.values())[:5]
                    and s["start"] == r["start"]
                )
                self.assertAlmostEqual(
                    float(other["a_slope"]) * 93 / 88, float(r["a_slope"]), places=7
                )
                self.assertEqual(other["b_slope"], r["b_slope"])

    def test_start_scan(self):
        grid = list(rows(root / "data/trend_fits.csv")) + list(
            rows(root / "data/trend_starts.csv")
        )
        sample = [
            r
            for r in grid
            if r["basin"] == "WP" and r["left"] == "jtwc_wp" and r["right"] == "TOKYO"
        ]
        self.assertEqual(len(sample), 168)
        for start in range(1980, 2001):
            cell = [r for r in sample if r["start"] == str(start)]
            self.assertEqual(
                len({(r["clock"], r["sample"], r["scale"]) for r in cell}), 8
            )
            for r in cell:
                self.assertEqual(r["status"], "ok")
                self.assertEqual(float(r["gap_slope"]) > 0, start < 1984)
                if start in (1983, 1984):
                    self.assertLess(float(r["gap_lo"]), 0)
                    self.assertGreater(float(r["gap_hi"]), 0)

    def test_closure(self):
        for name, quantity, k in [
            ("annual", "gap_kt", "season"),
            ("fits", "gap_slope", "start"),
        ]:
            g = {}
            for r in rows(root / f"data/trend_{name}.csv"):
                if r["clock"] == "triple" and r["scale"] != "legacy88":
                    g.setdefault((r["sample"], r[k]), {})[r["left"], r["right"]] = r
            for block in g.values():
                a, b, c = (
                    block[x]
                    for x in [
                        ("jtwc_wp", "TOKYO"),
                        ("TOKYO", "HKO"),
                        ("jtwc_wp", "HKO"),
                    ]
                )
                self.assertEqual(len(set(s["storms"] for s in (a, b, c))), 1)
                if name == "annual":
                    self.assertEqual(len(set(s["times"] for s in (a, b, c))), 1)
                self.assertAlmostEqual(
                    float(a[quantity]) + float(b[quantity]),
                    float(c[quantity]),
                    places=7,
                )


if __name__ == "__main__":
    unittest.main()
