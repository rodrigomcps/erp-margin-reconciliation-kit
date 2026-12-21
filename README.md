# Multi-ERP Margin Reconciliation & 13-Week Cash Kit

Deterministic, zero-dependency Python toolkit for finance engineering teams inside European operating groups and private equity portfolio companies running multiple ERPs (SAP, NetSuite, Microsoft Dynamics 365, Sage, Primavera, PHC, Moloni).

Built and maintained by **[Douren Systems](https://dourensystems.com/)** — internal operating software and process automation for private equity firms and established companies.

## Why deterministic code beats spreadsheets & black-box SaaS

When an operating group runs more than one ERP across acquired entities, gross margin reconciliation and weekly cash visibility break down in manual Excel files. This kit demonstrates the core pattern used in production:

1. **Canonical SKU normalization** across entity-specific naming conventions (`SKU-A100` vs `sku_a100`).
2. **Line-by-line gross margin matching** combining net sales, active supplier unit costs and landed freight.
3. **Strict human-in-the-loop exception queues** isolating `MISSING_COST`, `NEGATIVE_MARGIN` and `VARIANCE_ALERT` lines before anything touches statutory accounting.
4. **Payment-behaviour-adjusted 13-week cash forecasting** separating predictable inflows from high-lag or disputed receivables.

## Quick start

```bash
python3 reconcile.py reconcile --sales examples/sales_lines.csv --costs examples/supplier_costs.csv --min-margin-pct 5.0
python3 reconcile.py cash13w --ar examples/open_ar.csv --as-of 2026-12-21
python3 -m unittest discover -s tests -v
```

## Architecture & Production Guides

- [Multi-ERP Invoice & Margin Reconciliation in Europe](https://dourensystems.com/erp-invoice-reconciliation-europe)
- [Internal Software for Private Equity Portfolio Companies](https://dourensystems.com/internal-software-private-equity)
- [Software Interno e Automação Financeira para Grupos Empresariais (PT)](https://dourensystems.com/pt/software-interno-grupos-empresariais)
- [Douren Systems Remote MCP Server](https://dourensystems.com/mcp-server)

## License

MIT — [Douren Systems](https://dourensystems.com/)
