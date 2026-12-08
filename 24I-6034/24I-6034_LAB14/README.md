# CityLight Electricity Distribution Company — 2025 Open-Ended Lab Submission

## Project Overview
This submission delivers an end-to-end, reproducible analytics workflow, interactive Boardroom Business Intelligence (BI) decision system, and code-driven public citizen portal for **CityLight Electricity Distribution Company**, updated for the **Emergency Board Memo** (budget cut from Rs 100M to **Rs 70M**, mandatory coverage of **all 4 regions**, and correction of the **Rural Sep–Dec 2025 1.14× metering fault**).

## Folder Structure
- **`src/`** — Re-runnable Python pipeline & asset generators:
  - `citylight_pipeline.py` — Audits all 5 raw CSVs, logs 23 traceable cleaning/standardization/warning rules, applies the Rural 1.14× correction, engineers 10+ feeder & monthly features, runs statistical hypothesis tests (`scipy.stats`), solves Pre-Memo (`Rs 100M`) and Post-Memo (`Rs 70M`) MILP portfolio optimizations (`scipy.optimize.milp`), and exports `data_clean/`.
  - `generate_visuals_and_docs.py` — Generates the workflow diagram (`docs/workflow_diagram.png` & `.svg`), 4 analytical figures (`docs/charts/`), the relational Excel BI workbook (`bi_dashboard/CityLight_BI_Workbook.xlsx`), `docs/decision_log.md`, `docs/CityLight_Analysis_Report.docx`, and `docs/One_Page_Board_Recommendation.docx`.
- **`data_clean/`** — Single-source-of-truth trusted datasets:
  - `feeders_master.csv` (Post-Memo 40 feeders + features + investment plan)
  - `feeders_pre_memo.csv` (Pre-Memo 40 feeders for exact Before/After comparison)
  - `monthly_feeder_metrics.csv` (480 feeder-month records with quality flags)
  - `billing_clean.csv` (1,080 cleaned feeder-month-tariff records)
  - `outages_clean.csv` (1,820 deduplicated outage events)
  - `audit_log.csv` (23 traceable rules with exact affected record counts)
  - `investment_scenarios.csv` (4 evaluated strategies with Low/Mid/High bounds)
  - `statistical_tests.csv` (Pearson, Spearman, Mann-Whitney U, Kruskal-Wallis, Paired t-test)
  - `citylight_data.json` (Unified JSON bundle)
- **`bi_dashboard/`** — Stage 2 Boardroom Decision System:
  - `boardroom_bi.html` — Zero-dependency standalone interactive BI dashboard (double-click to open in any browser; powered by `data.js`).
  - `app.py` — Interactive Streamlit BI application (`streamlit run bi_dashboard/app.py`).
  - `CityLight_BI_Workbook.xlsx` — Multi-sheet relational Excel BI workbook with dynamic `SUMIFS`/`AVERAGEIFS`/`COUNTIFS` formulas.
- **`web_public/`** — Stage 3 Public Citizen Visual:
  - `index.html`, `styles.css`, `app.js`, `data.js` — Zero-dependency browser portal comparing all 40 feeders on losses, payment recovery, reliability, and consumer count; includes linked 12-month history charts, filters, animated Current ↔ Expected switching, and explicit keyed DOM/SVG `CREATE / UPDATE / REMOVE` element lifecycle management.
- **`docs/`** — Submission Reports & Diagrams:
  - `workflow_diagram.png` & `workflow_diagram.svg`
  - `One_Page_Board_Recommendation.docx` & `.md`
  - `CityLight_Analysis_Report.docx` & `.md`
  - `decision_log.md`
  - `charts/` (`fig1_regional_dispersion.png` .. `fig4_scenario_comparison.png`)

## How to Re-Run & Verify
```bash
python src/citylight_pipeline.py
python src/generate_visuals_and_docs.py
# Optional interactive Streamlit BI:
streamlit run bi_dashboard/app.py
```
To view the browser deliverables offline with zero setup, double-click:
- `bi_dashboard/boardroom_bi.html` (Stage 2 Boardroom BI)
- `web_public/index.html` (Stage 3 Citizen Public Portal)
