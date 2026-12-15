import unittest
from zoneinfo import ZoneInfo

from forecast import FIRST_ORIGIN, forecast_day, mae, synthetic, validate

class ProtocolTests(unittest.TestCase):
    def test_mae(self):
        self.assertEqual(mae([100, 102], [99, 105]), 2)
        with self.assertRaises(ValueError):
            mae([100], [99, 105])

    def test_grid_rejects_missing_duplicate_and_invalid_values(self):
        rows = synthetic()
        for bad in (rows[:8] + rows[9:], rows[:8] + rows[7:],
                    [(rows[0][0], float("nan")), *rows[1:]]):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                validate(bad)

    def test_unavailable_load_cannot_change_predictions(self):
        # Mutate every observation after the availability cutoff, including targets.
        rows = synthetic()
        first = FIRST_ORIGIN
        changed = [(t, y + 99999 if i >= first - 3 else y)
                   for i, (t, y) in enumerate(rows)]
        zone = ZoneInfo("America/New_York")
        baseline = forecast_day(rows, first, zone)
        self.assertEqual(baseline, forecast_day(changed, first, zone))
        self.assertEqual(baseline["weekly"], [rows[i - 168][1]
                                             for i in range(first, first + 24)])

if __name__ == "__main__":
    unittest.main()
