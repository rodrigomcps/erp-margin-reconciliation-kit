import unittest
from datetime import date
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reconcile import reconcile_sales, forecast_13_week_cash

EX = Path(__file__).resolve().parents[1] / "examples"

class TestReconcile(unittest.TestCase):
    def test_margin_reconciliation_flags_all_exception_classes(self):
        res = reconcile_sales(EX / "sales_lines.csv", EX / "supplier_costs.csv", min_margin_pct=5.0)
        self.assertEqual(res["summary"]["total_lines"], 4)
        self.assertEqual(res["summary"]["matched_ok"], 1)
        self.assertEqual(res["summary"]["exception_count"], 3)
        statuses = {e["status"] for e in res["exceptions"]}
        self.assertEqual(statuses, {"MISSING_COST", "NEGATIVE_MARGIN", "VARIANCE_ALERT"})

    def test_cash_13w_separates_expected_uncertain_and_overdue(self):
        res = forecast_13_week_cash(EX / "open_ar.csv", as_of=date(2026, 12, 21))
        self.assertEqual(len(res["overdue_review_queue"]), 1)
        total_exp = sum(v["expected_eur"] for v in res["weeks"].values())
        total_unc = sum(v["uncertain_eur"] for v in res["weeks"].values())
        self.assertAlmostEqual(total_exp, 18500.0)
        self.assertAlmostEqual(total_unc, 21600.0)

if __name__ == "__main__":
    unittest.main()
