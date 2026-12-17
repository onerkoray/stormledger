"""Contract tests with invented storms and a checked release benchmark."""

import sys, unittest, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from revisions import build, read, verify, root
from revision_audit import coverage


class RevisionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.src = Path(temp.name)

    def write(self, name, lines):
        (self.src / (name + ".csv")).write_text(
            "sid,season,basin,utc,name,provider,wind,pressure\n"
            + "".join(
                f"2000001S11111,2000,SI,2000-01-01 {hour:02}:00:00,TEST,{provider},{wind},{p}\n"
                for hour, provider, wind, p in lines
            )
        )

    def compare(self, a, b, left="v04r00"):
        self.write(left, a)
        self.write("v04r01", b)
        tag = "modern" if left == "v04r00" else "legacy"
        build(self.src, self.src, [(tag, left, "v04r01", 2015)])
        verify(self.src, self.src / "revision.js")
        return list(read(self.src, "revision_panel")), list(
            read(self.src, "revision_events")
        )

    def test_coverage_reverses_direction(self):
        p, e = self.compare(
            [(0, "BOM", 60, 955), (6, "BOM", 100, 900)], [(0, "BOM", 65, 950)]
        )
        wind = next(r for r in p if r["metric"] == "wind")
        self.assertEqual(
            [wind[x] for x in ["common_extreme", "support", "total_extreme"]],
            ["5", "-40", "-35"],
        )
        self.assertEqual([r["crossing"] for r in e], ["1", "1"])

    def test_shifted_clock(self):
        p, e = self.compare([(0, "HKO", 90, 970)], [(1, "HKO", 60, 1000)])
        self.assertEqual(e, [])
        self.assertTrue(all(r["matched"] == "0" and r["support"] == "" for r in p))

    def test_switched_source(self):
        p, e = self.compare([(0, "atcf", 60, 950)], [(0, "hurdat_atl", 100, 930)])
        self.assertEqual(len(p), 4)
        self.assertFalse(e)
        self.assertTrue(all(r["total_extreme"] == "" for r in p))

    def test_duplicate_fails_closed(self):
        x = (0, "CMA", 60, 1000)
        with self.assertRaises(ValueError):
            self.compare([x, x], [x])

    def test_duplicate_legacy_quarantine(self):
        x = (0, "CMA", 60, 1000)
        p, e = self.compare([x, x], [x], "v03r09")
        self.assertTrue(all(r["new_only"] == "1" and r["matched"] == "0" for r in p))

    def test_legacy_precision(self):
        p, e = self.compare([(0, "CMA", 63.5, 950)], [(0, "CMA", 64, 951)], "v03r09")
        self.assertEqual(sum(int(r["grid_equal"]) for r in p), 1)
        self.assertEqual(
            [(r["metric"], r["crossing"]) for r in e], [("pressure", "-1")]
        )

    def test_hierarchy(self):
        first = {("SID", "1995", "SI", "BOM"): {"t": (60, 950), "u": (55, 0)}}
        second = {("SID", "1995", "SI", "BOM"): {"t": (60, 0)}}
        c = coverage("modern", "earlier", first, second, 2000)
        self.assertEqual({k[-1] for k in c}, {"field", "utc"})

    def test_real_kenanga(self):
        r = next(
            r
            for r in read(root / "data", "revision_panel")
            if r["sid"] == "2018348S08093"
            and r["metric"] == "wind"
            and r["provider"] == "BOM"
        )
        self.assertEqual(
            [
                int(r[k])
                for k in [
                    "matched",
                    "old_only",
                    "changed",
                    "common_extreme",
                    "support",
                    "total_extreme",
                ]
            ],
            [12, 37, 4, 5, -55, -50],
        )


if __name__ == "__main__":
    unittest.main()
