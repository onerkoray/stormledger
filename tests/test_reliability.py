"""Release tests for Study 12, including corrupt-input and missingness cases."""

import sys
import tempfile
import unittest
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from reliability import BASE, DATA, longest, pct, read, replay


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = read(DATA, "reliability_annual")
        cls.p = read(DATA, "reliability_periods")
        cls.full = {r["series"]: r for r in cls.p if r["years"] == "45"}

    def test_windows(self):
        self.assertEqual((len(self.a), len(self.p), len(self.full)), (495, 55, 11))
        self.assertEqual(len({(r["series"], r["year"]) for r in self.a}), 495)
        for k, row in self.full.items():
            eras = [r for r in self.p if k == r["series"] and r["years"] == "15"]
            for field in (
                "reports",
                "storm_years",
                "shared",
                "changed",
                "observed",
                "supported",
                "old_only",
                "new_only",
            ):
                self.assertEqual(sum(int(r[field]) for r in eras), int(row[field]))

    def test_sql_period_counts(self):
        with duckdb.connect() as db:
            for name in ("annual", "periods"):
                db.read_csv(str(DATA / f"reliability_{name}.csv")).create("sl_" + name)
            rows = db.execute("""select p.series,p.start,p."end" from sl_periods p join sl_annual a on a.series=p.series and a.year between p.start and p."end"
            group by p.series,p.start,p."end",p.overlap_pct,p.changed_pct,p.same_pct,p.paired_pct,p.longest_supported,p.supported
            having round(100*sum(a.shared)/nullif(sum(a.shared+a.old_only+a.new_only),0),4) is distinct from p.overlap_pct
            or round(100*sum(a.changed)/nullif(sum(a.shared),0),4) is distinct from p.changed_pct
            or round(100*sum(a.same)/nullif(sum(a.paired),0),4) is distinct from p.same_pct
            or round(100*sum(a.paired)/nullif(sum(a.reports) filter(where a.direct_window=1),0),4) is distinct from p.paired_pct
            or countif(a.storm_years>=5)<>p.supported""").fetchall()
            self.assertEqual(rows, [])

    def test_zero_and_no_sample(self):
        self.assertEqual(pct(0, 0), "")
        self.assertEqual(pct(0, 8), "0.0000")
        self.assertEqual(self.full["cma"]["same_pct"], "")
        self.assertEqual(self.full["cma"]["changed_pct"], "0.0000")
        self.assertEqual(self.full["nadi"]["changed_pct"], "")
        self.assertEqual(self.full["nadi"]["new_only"], "2630")
        self.assertEqual(self.full["nadi"]["overlap_pct"], "0.0000")

    def test_horizon(self):
        for r in self.a:
            if int(r["year"]) > 2022:
                self.assertEqual(
                    (r["changed"], r["shared"], r["new_only"]), ("", "", "")
                )
        self.assertEqual(self.full["bom"]["all_only"], "1")

    def test_direct(self):
        r = self.full["reu"]
        self.assertEqual(
            [
                r[k]
                for k in ("same", "paired", "direct_reports", "unique_utc", "same_utc")
            ],
            ["358", "433", "1005", "484", "372"],
        )
        self.assertEqual(self.full["tokyo"]["paired"], "1207")
        self.assertEqual(self.full["hko"]["paired"], "13667")
        self.assertEqual(self.full["atlrmw"]["positive_pct"], "20.3451")
        self.assertEqual(sum(bool(r["paired"]) for r in self.full.values()), 7)

    def test_run(self):
        self.assertEqual(longest([1, 0, 1, 1, 0]), 2)
        self.assertEqual(longest([]), 0)
        self.assertEqual(self.full["imd"]["longest_supported"], "17")

    def bad(self, name, edit):
        with tempfile.TemporaryDirectory() as d:
            for k in BASE:
                f = DATA / f"reliability_{k}.csv"
                lines = f.read_text().splitlines()
                if k == name:
                    lines = edit(lines)
                (Path(d) / f.name).write_text("\n".join(lines) + "\n")
            with self.assertRaises(ValueError):
                replay(DATA, Path(d), Path(d))

    def test_duplicate(self):
        self.bad("editions", lambda x: x + [x[1]])

    def test_missing(self):
        self.bad("native", lambda x: x[:-1])

    def test_mismatch(self):
        self.bad("flags", lambda x: x[:1] + x[2:])

    def test_excess(self):
        self.bad("scope", lambda x: x[:1] + ["atl34,1980,240,241,0,0"] + x[2:])


if __name__ == "__main__":
    unittest.main()
