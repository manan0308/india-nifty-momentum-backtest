import unittest
from datetime import date
from constituents import START, END, aggregates, members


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
        for day in (date(2013, 4, 29), date(2026, 8, 8)):
            with self.assertRaises(ValueError):
                members(self.rows, day)

    def test_aggregate(self):
        result = aggregates(self.rows)
        self.assertEqual(result["dates"][0], START.isoformat())
        self.assertEqual(result["dates"][-1], END.isoformat())
        self.assertEqual(result["common"][-1][0], 1)
        self.assertEqual(result["common"][-1][-1], 2)
        self.assertEqual(set(result["sizes"]), {2})


if __name__ == "__main__":
    unittest.main()
