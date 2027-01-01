import io
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from datetime import date
from constituents import (
    ROOT, START, END, LEDGER, NAME, aggregates, apply_events, identities, load, members, write_members,
    write_parquet,
)


class ConstituentsTest(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"symbol": "A", "entry_date": "2013-04-30", "exit_date": "2020-01-01"},
            {"symbol": "B", "entry_date": "2020-01-01", "exit_date": None},
            {"symbol": "C", "entry_date": "2013-04-30", "exit_date": None},
        ]

    def test_exits_are_exclusive(self):
        self.assertEqual([i["symbol"] for i in members(self.rows, date(2020, 1, 1))], ["B", "C"])

    def test_no_extrapolation(self):
        for day in (date(2013, 4, 29), date(2027, 1, 1)):
            with self.assertRaises(ValueError):
                members(self.rows, day)

    def test_aggregate(self):
        result = aggregates(self.rows)
        self.assertEqual(result["dates"][0], START.isoformat())
        self.assertEqual(result["dates"][-1], END.isoformat())
        self.assertEqual(result["common"][-1][0], 1)
        self.assertEqual(result["common"][-1][-1], 2)
        self.assertEqual(set(result["sizes"]), {2})

    def test_one_day_export_omits_future_data(self):
        output = io.StringIO()
        write_members(self.rows, date(2019, 12, 31), output)
        self.assertEqual(output.getvalue().splitlines()[0], "symbol,isin,entry_date")
        self.assertNotIn("2020", output.getvalue())

    def test_replay_guards(self):
        event = dict(effective="2026-09-30", reason="review", remove={"B": "old"},
                     add={"D": "new"}, count=2)
        rows = [dict(r, isin="old") for r in self.rows]
        result = apply_events(rows, [event])
        self.assertTrue(all(not r.get("exit_reason") for r in rows))
        self.assertEqual(identities(result, date(2026, 9, 30)), {"C": "old", "D": "new"})
        for bad in [dict(count=1), dict(remove={"B": "wrong"}), dict(add={"C": "new"}),
                    dict(add={"D": None}), dict(effective="2027-01-01")]:
            with self.assertRaises(ValueError):
                apply_events(rows, [{**event, **bad}])
        with self.assertRaises(ValueError):
            apply_events(result, [event])

    def test_ledger_has_sources_and_a_balanced_review(self):
        self.assertEqual(END.isoformat(), "2026-12-31")
        for event in LEDGER["events"]:
            source = LEDGER["sources"][event["source"]]
            self.assertRegex(source["url"], r"^https://(www.niftyindices.com|nsearchives.nseindia.com)/")
            self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        review, = [event for event in LEDGER["events"] if event["effective"] == "2026-09-30"]
        self.assertEqual(len(review["add"]), 27)
        self.assertEqual(len(review["remove"]), 27)


SOURCE = Path(os.environ.get("NIFTY500_BASE", ROOT / "data/db" / NAME))


@unittest.skipUnless(SOURCE.is_file(), "Set NIFTY500_BASE to the verified August Parquet file.")
class ReconstructionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load(SOURCE)

    def day(self, mmdd):
        return identities(self.rows, date.fromisoformat("2026-" + mmdd))

    def test_verified_export(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "members.parquet"
            with patch.dict(LEDGER["parquet"], sha256="0" * 64):
                with self.assertRaisesRegex(ValueError, "pyarrow=="):
                    write_parquet(self.rows, target, SOURCE)
            self.assertFalse(target.exists())
            write_parquet(self.rows, target, SOURCE)
            self.assertEqual(load(target), self.rows)
            with self.assertRaisesRegex(ValueError, "Existing files are preserved"):
                write_parquet(self.rows, target, SOURCE)

    def test_temporary_lines(self):
        self.assertEqual(len(self.day("04-30")), 504)
        self.assertIsNone(self.day("06-14")["DUMMYVEDL1"])
        self.assertIn("VAML", self.day("06-15"))
        self.assertNotIn("VAML", self.day("06-23"))
        self.assertIn("VAML", self.day("09-30"))
        self.assertEqual(len(self.day("06-24")), 500)
        self.assertIsNone(self.day("11-26")["DUMMYHEG"])
        self.assertIn("HEGRAPHITE", self.day("11-27"))
        self.assertNotIn("HEGRAPHITE", self.day("12-07"))

    def test_renames_and_isin_change(self):
        self.assertEqual(self.day("09-21")["HEG"], self.day("09-22")["HEGAM"])
        self.assertEqual(self.day("10-22")["ICICIPRULI"], self.day("10-23")["ICICILIFE"])
        old, new = self.day("12-22"), self.day("12-23")
        self.assertEqual(old.keys(), new.keys())
        self.assertNotEqual(old["BOSCHLTD"], new["BOSCHLTD"])

    def test_actual_replacements(self):
        self.assertIn("JBCHEPHARM", self.day("07-16"))
        self.assertIn("PFOCUS", self.day("07-17"))
        old, new = self.day("09-29"), self.day("09-30")
        self.assertEqual((len(old), len(new), len(old.keys() & new.keys())), (501, 501, 474))
        old, new = self.day("12-30"), self.day("12-31")
        self.assertEqual(old.keys() - new.keys(), {"HEGAM"})
        self.assertEqual(new.keys() - old.keys(), {"DHOOTTRANS"})
        self.assertEqual(len(new), 500)
        self.assertEqual(len(set(new.values())), 500)


if __name__ == "__main__":
    unittest.main()
