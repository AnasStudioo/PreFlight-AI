# Domain Profile: Data, Analytics & ML (`data`)

Load this profile for SQL queries, BI/analytics, spreadsheets, ETL pipelines, notebooks, data science, or scientific datasets.

## 1. Schema-Only Read (Privacy First)
- Inspect table schemas, column names, data types, row counts, and summary statistics ONLY.
- NEVER dump raw sensitive rows, PII (emails, phone numbers, IDs, financial records), or full customer tables into context or logs unless the user explicitly provides synthetic/public sample rows.

## 2. Formula & Metric Audit
- Before finalizing any KPI, aggregation, or spreadsheet formula:
  1. Confirm grain (what one row represents) and join cardinality (prevent silent fan-out/double-counting).
  2. Check NULL handling, division-by-zero guards, timezone alignment, and filter precedence.
  3. State exact metric definitions in plain language alongside the query/formula.

## 3. Reproducibility & Performance
- Pin query limits during exploration (`LIMIT 20` on non-sensitive aggregates) and avoid full-table scans on partitioned warehouses.
- Document input sources, transformations, and output verification checks in `CONTEXT.md`.
