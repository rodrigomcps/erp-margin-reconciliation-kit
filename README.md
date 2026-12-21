# Gross margin reconciliation and a 13-week receipts forecast

These Python examples from [Douren Systems](https://dourensystems.com/) use CSV exports and the standard library. The sample data is fictional. The scripts do not connect to a live ERP or post accounting entries.

## What to check before using your own exports

Each sales line needs a product reference, quantity and net sales in euros. Supply one active unit cost per product. The example uses a shared cost table. If costs differ by company, supplier or date, split the inputs by cost basis before running it.

The script treats `X-10` and `X10` as the same reference. If they cost €30 and €80, a €100 sale could appear to earn either €70 or €20. The script now stops and reports the conflicting rows in either order. Identical costs are accepted. If punctuation distinguishes products in your catalogue, map them to unique identifiers first.

Missing costs, negative margins and margins below the threshold appear in the exceptions list. Margin totals exclude lines without costs. Entity sales include all lines. The example uses floating-point arithmetic for estimates.

The forecast shifts each due date by the customer's historical payment delay. It separates disputes and delays of at least 21 days from other expected receipts. Overdue items go to a review list. Receipts beyond 13 weeks fall outside the forecast.

## Quick start

```bash
python3 reconcile.py reconcile --sales examples/sales_lines.csv --costs examples/supplier_costs.csv --min-margin-pct 5.0
python3 reconcile.py cash13w --ar examples/open_ar.csv --as-of 2026-12-21
python3 -m unittest discover -s tests -v
```

## Related guides

- [Multi-ERP Invoice & Margin Reconciliation in Europe](https://dourensystems.com/erp-invoice-reconciliation-europe)
- [Internal Software for Private Equity Portfolio Companies](https://dourensystems.com/internal-software-private-equity)
- [Software Interno e Automação Financeira para Grupos Empresariais (PT)](https://dourensystems.com/pt/software-interno-grupos-empresariais)
- [Douren Systems Remote MCP Server](https://dourensystems.com/mcp-server)

## License

MIT — [Douren Systems](https://dourensystems.com/)
