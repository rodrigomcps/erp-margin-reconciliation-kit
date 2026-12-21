import unittest
from tempfile import TemporaryDirectory
from datetime import date
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reconcile import reconcile_sales, forecast_13_week_cash

EX = Path(__file__).resolve().parents[1] / "examples"

class TestReconcile(unittest.TestCase):
    def run_costs(self, rows, sku="X-10"):
        with TemporaryDirectory() as folder:
            sales = Path(folder) / "sales.csv"
            costs = Path(folder) / "costs.csv"
            sales.write_text(f"entity,invoice_id,sku,qty,net_sales_eur\nA,1,{sku},1,100\n")
            costs.write_text("sku,unit_cost_eur\n" + rows + "\n")
            return reconcile_sales(sales, costs)

    def test_conflicting_costs_never_produce_a_margin(self):
        for rows in ("X-10,30\nX10,80", "X10,80\nX-10,30", "X10,30\nX10,80"):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "X10 on rows 2 and 3"):
                self.run_costs(rows)

    def test_same_cost_aliases_are_allowed(self):
        report = self.run_costs("x_10,30.00\nX10,30")
        self.assertEqual(report["summary"]["reconciled_gross_margin_eur"], 70)

    def test_empty_keys_and_non_finite_costs_are_rejected(self):
        for rows, sku in (("---,30", "X10"), ("X10,30", "  "), ("X10,nan", "X10"), ("X10,inf", "X10")):
            with self.subTest(rows=rows, sku=sku), self.assertRaises(ValueError):
                self.run_costs(rows, sku)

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
