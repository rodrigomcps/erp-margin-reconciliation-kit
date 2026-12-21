#!/usr/bin/env python3
"""Deterministic Multi-ERP Invoice & Gross Margin Reconciliation Engine.

Zero-dependency Python (stdlib only) reference implementation for European
operating groups and private equity portfolio companies running multiple ERPs
(SAP, NetSuite, Dynamics 365, Sage, Primavera, PHC, Moloni).

Separates deterministic financial math (code) from human approval boundaries
(structured exception queues) with full source-line traceability.

Maintained by Douren Systems: https://dourensystems.com/erp-invoice-reconciliation-europe
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import date, timedelta
from pathlib import Path
from math import isfinite


@dataclass(frozen=True)
class ReconciledLine:
    entity: str
    invoice_id: str
    sku: str
    qty: float
    net_sales_eur: float
    unit_cost_eur: float | None
    landed_freight_eur: float
    gross_margin_eur: float | None
    gross_margin_pct: float | None
    status: str  # MATCHED | MISSING_COST | NEGATIVE_MARGIN | VARIANCE_ALERT
    reason: str


def normalize_sku(raw: str) -> str:
    sku = "".join(ch for ch in raw.strip().upper() if ch.isalnum())
    if not sku:
        raise ValueError("SKU must contain a letter or digit")
    return sku


def load_costs(path: Path) -> dict[str, float]:
    costs: dict[str, float] = {}
    with path.open(newline="", encoding="utf-8") as f:
        first_row: dict[str, int] = {}
        for number, row in enumerate(csv.DictReader(f), start=2):
            sku = normalize_sku(row["sku"])
            cost = float(row["unit_cost_eur"])
            if not isfinite(cost):
                raise ValueError(f"Invalid cost for {sku} on row {number}")
            if sku in costs and costs[sku] != cost:
                raise ValueError(
                    f"Conflicting unit costs for normalised SKU {sku} "
                    f"on rows {first_row[sku]} and {number}. Resolve before reconciling."
                )
            first_row.setdefault(sku, number)
            costs[sku] = cost
    return costs


def reconcile_sales(
    sales_csv: Path,
    costs_csv: Path,
    min_margin_pct: float = 5.0,
) -> dict:
    costs = load_costs(costs_csv)
    lines: list[ReconciledLine] = []
    exceptions: list[ReconciledLine] = []
    by_entity: dict[str, dict[str, float]] = defaultdict(lambda: {"sales_eur": 0.0, "cost_eur": 0.0, "matched": 0, "exceptions": 0})

    with sales_csv.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entity = row["entity"].strip()
            inv_id = row["invoice_id"].strip()
            sku_raw = row["sku"].strip()
            sku = normalize_sku(sku_raw)
            qty = float(row["qty"])
            sales = float(row["net_sales_eur"])
            freight = float(row.get("landed_freight_eur") or 0.0)
            unit_cost = costs.get(sku)

            if unit_cost is None:
                rec = ReconciledLine(entity, inv_id, sku_raw, qty, round(sales, 2), None, round(freight, 2), None, None, "MISSING_COST", "SKU not present in active supplier cost table")
                exceptions.append(rec)
                by_entity[entity]["exceptions"] += 1
            else:
                total_cost = unit_cost * qty + freight
                margin = sales - total_cost
                margin_pct = (margin / sales * 100.0) if sales > 0 else 0.0
                if margin < 0:
                    status, reason = "NEGATIVE_MARGIN", f"Gross margin {margin_pct:.1f}% is below zero"
                elif margin_pct < min_margin_pct:
                    status, reason = "VARIANCE_ALERT", f"Gross margin {margin_pct:.1f}% below threshold ({min_margin_pct:.1f}%)"
                else:
                    status, reason = "MATCHED", "Within tolerance"
                rec = ReconciledLine(entity, inv_id, sku_raw, qty, round(sales, 2), round(unit_cost, 4), round(freight, 2), round(margin, 2), round(margin_pct, 2), status, reason)
                if status != "MATCHED":
                    exceptions.append(rec)
                    by_entity[entity]["exceptions"] += 1
                else:
                    by_entity[entity]["matched"] += 1
                by_entity[entity]["cost_eur"] += total_cost

            by_entity[entity]["sales_eur"] += sales
            lines.append(rec)

    matched_sales = sum(x.net_sales_eur for x in lines if x.gross_margin_eur is not None)
    matched_margin = sum(x.gross_margin_eur for x in lines if x.gross_margin_eur is not None)
    return {
        "summary": {
            "total_lines": len(lines),
            "matched_ok": sum(1 for x in lines if x.status == "MATCHED"),
            "exception_count": len(exceptions),
            "reconciled_sales_eur": round(matched_sales, 2),
            "reconciled_gross_margin_eur": round(matched_margin, 2),
            "blended_gross_margin_pct": round((matched_margin / matched_sales * 100.0), 2) if matched_sales else 0.0,
        },
        "by_entity": {k: {**v, "sales_eur": round(v["sales_eur"], 2), "cost_eur": round(v["cost_eur"], 2)} for k, v in by_entity.items()},
        "exceptions": [asdict(e) for e in exceptions],
    }


def forecast_13_week_cash(open_ar_csv: Path, as_of: date | None = None) -> dict:
    """Project 13-week incoming cash adjusted by observed customer payment lag."""
    today = as_of or date.today()
    buckets: dict[str, dict[str, float]] = {f"W{w:02d}": {"expected_eur": 0.0, "uncertain_eur": 0.0} for w in range(1, 14)}
    overdue_flagged = []

    with open_ar_csv.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            customer = row["customer"].strip()
            inv_id = row["invoice_id"].strip()
            amount = float(row["amount_eur"])
            due = date.fromisoformat(row["due_date"].strip())
            avg_lag_days = int(float(row.get("historical_lag_days") or 0))
            dispute = str(row.get("disputed", "")).strip().lower() in ("1", "true", "yes")
            expected_date = due + timedelta(days=avg_lag_days)
            delta_days = (expected_date - today).days
            if delta_days < 0:
                overdue_flagged.append({"customer": customer, "invoice_id": inv_id, "amount_eur": round(amount, 2), "expected_date": expected_date.isoformat(), "reason": "Past adjusted collection date"})
                continue
            week_idx = (delta_days // 7) + 1
            if 1 <= week_idx <= 13:
                key = f"W{week_idx:02d}"
                if dispute or avg_lag_days >= 21:
                    buckets[key]["uncertain_eur"] = round(buckets[key]["uncertain_eur"] + amount, 2)
                else:
                    buckets[key]["expected_eur"] = round(buckets[key]["expected_eur"] + amount, 2)

    return {"as_of": today.isoformat(), "weeks": buckets, "overdue_review_queue": overdue_flagged}


def main() -> None:
    ap = argparse.ArgumentParser(description="Multi-ERP margin reconciliation and 13-week cash forecast")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("reconcile")
    p1.add_argument("--sales", type=Path, required=True)
    p1.add_argument("--costs", type=Path, required=True)
    p1.add_argument("--min-margin-pct", type=float, default=5.0)
    p2 = sub.add_parser("cash13w")
    p2.add_argument("--ar", type=Path, required=True)
    p2.add_argument("--as-of", type=str, default=None)
    args = ap.parse_args()
    if args.cmd == "reconcile":
        try:
            out = reconcile_sales(args.sales, args.costs, args.min_margin_pct)
        except ValueError as error:
            ap.error(str(error))
    else:
        out = forecast_13_week_cash(args.ar, date.fromisoformat(args.as_of) if args.as_of else None)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
