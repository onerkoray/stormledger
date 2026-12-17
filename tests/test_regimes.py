"""Study 10 contracts on synthetic cells and released aggregates."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from regimes import (
    DATA,
    EVENTS,
    NAMES,
    YEARS,
    bounds,
    estimate,
    read,
    replay,
    validate,
    window,
)


class Regimes(unittest.TestCase):
    def test_event_ledger(self):
        validate(EVENTS)
        self.assertEqual(len({r["agency"] for r in EVENTS}), 8)
        for a in (
            EVENTS[:-1],
            EVENTS + [EVENTS[0]],
            [dict(EVENTS[0], url="file:///bad"), *EVENTS[1:]],
        ):
            with self.assertRaises(ValueError):
                validate(a)

    def test_spanning(self):
        pre, post = bounds({"start": 1999, "end": 2000}, 5)
        self.assertEqual(
            (list(pre), list(post)), (list(range(1994, 1999)), list(range(2001, 2006)))
        )

    def test_weights(self):
        a = [{"sum_means": 1, "storm_years": 2, "total": 1, "reports": 10}]
        self.assertEqual(estimate(a, "storm", 100), 50)
        self.assertEqual(estimate(a, "report", 100), 10)

    def synthetic(self, start=2000, drop=()):
        a = {
            ("demo", y): {
                "storm_years": 0 if y in drop else 5,
                "reports": 0 if y in drop else 10,
                "total": 10 if y > start else 0,
                "sum_means": 5 if y > start else 0,
            }
            for y in YEARS
        }
        return next(
            iter(
                window(
                    {"series": "demo", "start": start, "end": start, "unit": "%"}, 3, a
                )
            )
        )

    def test_influence(self):
        self.assertEqual(
            list(map(float, self.synthetic()[-5:])), [0, 100, 100, 100, 100]
        )

    def test_sparse(self):
        row = self.synthetic(drop=[1999])
        self.assertEqual(row[3], "sparse")
        self.assertEqual(row[-5:], [""] * 5)

    def test_outside(self):
        self.assertEqual(self.synthetic(1982)[3], "outside")
        self.assertEqual(self.synthetic(2021)[3], "ok")

    def test_year_keys(self):
        rows = read(DATA, "regime_annual")
        self.assertEqual(len(rows), 495)
        self.assertEqual(len({(r["series"], r["year"]) for r in rows}), 495)

    def test_early_labels(self):
        h = {r["series"]: r for r in read(DATA, "regime_history")}
        self.assertEqual(
            (h["hko"]["native_positive"], h["hko"]["check_n"]), ("1965", "16526")
        )
        self.assertEqual(h["imd"]["prior_positive"], "1")
        self.assertEqual(h["tokyo"]["first_positive"], "")

    def test_paired(self):
        r = [
            v
            for v in read(DATA, "regime_radii")
            if v["series"] == "atlrmw" and int(v["year"]) < 2021
        ]
        self.assertEqual(
            [
                sum(int(v[k]) for v in r)
                for k in ["paired", "both", "archive_only", "native_only"]
            ],
            [10460, 96, 5493, 0],
        )

    def test_sign(self):
        rs = read(DATA, "regime_windows")
        self.assertEqual(len(rs), 66)
        for r in rs:
            if r["series"] == "reu":
                self.assertGreater(float(r["omit_min"]), 0)
            if r["series"] == "nadi":
                self.assertEqual(r["status"], "sparse")
            if r["status"] == "ok":
                self.assertAlmostEqual(
                    float(r["after"]) - float(r["before"]), float(r["delta"]), places=5
                )

    def test_offline_replay(self):
        with tempfile.TemporaryDirectory() as d:
            replay(DATA, Path(d))
            for k in NAMES[3:]:
                self.assertEqual(read(Path(d), k), read(DATA, k))

    def test_bad_partition(self):
        with tempfile.TemporaryDirectory() as d:
            for k in NAMES[:3]:
                p = DATA / (k + ".csv")
                (Path(d) / p.name).write_text(
                    p.read_text().replace("atl34,1980,240,", "atl34,1980,239,")
                )
            with self.assertRaises(ValueError):
                replay(Path(d), Path(d))


if __name__ == "__main__":
    unittest.main()
