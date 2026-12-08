# CityLight Electricity Distribution Company — 2025 Diagnostic & Revised Recovery Plan Report

## 1. Planning, Success Measures & Tool Choice Justification
CityLight supplies 40 feeders across 4 regions (Central, Industrial, Suburban, Rural) serving 64,768 consumers. Faced with falling cash reserves, credit refusal by banks, an emergency budget cut from **Rs 100M to Rs 70M**, a Regulator mandate to fund **at least one feeder in every region**, and a confirmed **1.14× Sep–Dec Rural metering fault**, we defined measurable success criteria across all five stakeholder voices:
- **Financial Recovery (Finance Director & Lenders):** Annual cash recovered (Rs M/yr) and simple payback period ≤ 1.0–1.2 years under midpoint assumptions.
- **Grid Reliability (Chief Engineer & Regulator):** Reduction in overload outage hours/yr at feeders exceeding 95%–100% effective capacity (`kVA × 0.9` power factor).
- **Regional & Consumer Fairness (Consumer Rep & Regulator):** Coverage across all 4 regions, non-stigmatizing metrics (accounting for tariff mix and feeder size), and explicit accounting of who is deferred.
- **Data Integrity (Field Supervisor):** Full audit trail separating fixable errors from genuine operational warnings.

**Tool Choices:**
1. **Python (`pandas`, `numpy`, `scipy`, `matplotlib`):** Re-runnable ETL/audit script, exact statistical hypothesis tests (Pearson, Spearman, Mann-Whitney U, Kruskal-Wallis, paired t-test), and MILP optimization (`scipy.optimize.milp`).
2. **Streamlit + Standalone HTML5 + Relational Excel (`bi_dashboard/`):** Multi-table interactive Boardroom BI with live sensitivity sliders and Company → Region → Feeder drill-down.
3. **Custom Keyed DOM/SVG Data-Join Web App (`web_public/`):** Zero-dependency browser portal controlling element creation, updating, and removal with smooth Current ↔ Expected animations for citizens.

---

## 2. Data Audit: Errors Fixed vs Operational Warnings Preserved
All 5 raw files were audited (`src/citylight_pipeline.py`), producing **23 logged rules** in `data_clean/audit_log.csv`:
- **Structural & Unit Errors Fixed:** Standardized 71–132 raw feeder name variants (including July 2025 renames `Court Road -> Heritage`, `Valley -> New Valley`), converted 6 MVA capacities to kVA, 35 MWh and 18 MW rows to kWh/kW, and 24 raw outage cause labels to 6 standard causes.
- **Duplicates & Sign/Timestamp Errors Fixed:** Removed 12 duplicate `energy_records` rows (492→480), 25 duplicate `billing_records` rows (1,105→1,080), and 60 duplicate `outage_logs` rows (1,880→1,820); corrected 2 negative `energy_supplied` sign errors (`Mango Grove` and `Well Side` Mar 2025); parsed 182 `DD/MM/YYYY` timestamps; swapped 25 inverted `start_time`/`restoration_time` pairs (validating 0.45–3.60h outages).
- **Cross-Table Verification & Imputation:** Cross-checking `amount_billed_rs / energy_billed` revealed 5 rows (`Heritage` Mar & Jul, `Orchard` Aug, `Warehouse` Mar, `Pasture` Mar) where `energy_billed > energy_supplied` and Rs/kWh dropped ~25% — proving `energy_billed` was corrupted while billing rupees were intact. We recomputed those 5 rows plus 1 missing `energy_billed` (`Cement` Sep), imputed 5 missing `energy_supplied`, 4 missing `peak_load`, 18 missing `amount_paid_rs`, and 20 missing `restoration_time` durations using feeder/tariff/cause medians.
- **Memo Fault Correction:** Divided Rural `energy_supplied` in Sep–Dec 2025 (40 rows) by `1.14`, resolving `field_notes.csv` (2025-10-14 Canal Feeder).
- **Warnings Preserved (NOT Altered):** `Old Bazaar` (~35.2% loss, illegal hooks) and `Maple` (~32.3% loss, bypassed meters) are real physical losses; `Cement` Aug (-62% load, plant maintenance) and `Dry Port` May (partial-month meter replacement) are real operational events; `Lakeside` Apr–Dec (9 identical months: 276,157 kWh / 215,724 kWh / 764 kW) is preserved and flagged as a flatlined manual estimate.

---

## 3. Engineered Features (10+ Meaningful Metrics)
Beyond raw counts, we engineered: (1) `unbilled_loss_pct` & `unbilled_value_rs`, (2) `collection_efficiency_pct` & `unpaid_amount_rs`, (3) `total_revenue_leakage_rs`, (4) `overload_outage_hours` & `avg_outage_duration_hr`, (5) `peak_loading_pct` & `months_over_95_load`, (6) `consumer_outage_hours`, (7) H2-vs-H1 trends (`loss_trend_h2_vs_h1_pp`, `collection_trend_h2_vs_h1_pp`, `outage_trend_h2_vs_h1_hrs`), and (8) `composite_priority_score` (0–100 weighted index) + `primary_trouble_profile`.

---

## 4. Key Investigative Questions Answered With Evidence
1. **Which feeders are in serious trouble, and are they in trouble for the same reason?**
   No — feeders exhibit distinct failure modes:
   - *High Losses:* `Old Bazaar` (35.2%), `Maple` (32.3%), `Mango Grove` (31.0%), `Stonebridge` (29.3%), `Meadow` (Rs 52.7M unbilled).
   - *Severe Non-Payment:* `Pinewood` (69.0% collection, Rs 26.5M unpaid), `Old Bazaar` (73.8%), `Well Side` (74.6%, Rs 21.3M), `Meadow` (Rs 32.2M unpaid), `Library` (Rs 32.1M unpaid).
   - *Overload & Outage Collapse:* `Brick Kiln` (106.7% load, 65.5h overload, 152.6h total), `Dry Port` (114.7% load, 55.6h overload), `Mango Grove` (101.4% load, 50.0h overload), `Tubewell` (104.9% load, 41.7h overload), `Steel Yard` (108.9% load, 41.1h overload).
2. **Do regional averages hide important differences?**
   Yes (see Figure 1). Industrial averages 10.3% loss and 86.1% peak load, hiding `Dry Port` (114.7% load, 55.6h overload, Rs 31.5M unbilled) and `Steel Yard` (108.9% load). Rural averages 24.0% loss, hiding `Pasture` (8.9% loss, 92.5% collection, 4.6h overload — completely healthy!). Central averages 18.3% loss, hiding `Old Bazaar` (35.2%) vs `Heritage` (12.5%).
3. **Is there a real relationship between overload & outages, or losses & non-payment?**
   Yes, strongly significant (Figure 2 & `statistical_tests.csv`), but **correlation does not establish causation**:
   - `Peak Loading %` vs `Overload Outage Hours` (n=40): **r = 0.8679, ρ = 0.9234 (p = 4.15e-13)**. Feeders ≥95% loading (n=17) suffer **8.16× higher median overload hours** (37.68h vs 4.62h, Mann-Whitney U = 384.0, p = 1.35e-07).
   - `Unbilled Loss %` vs `Non-Payment %` (n=40): **r = 0.8825, ρ = 0.8809 (p = 5.11e-14)** (monthly n=480: r = 0.8485). Both likely reflect shared underlying governance/socioeconomic/tariff factors (e.g., Agricultural collection 80.2% vs Industrial 92.6%), so solving theft alone will not automatically resolve bill non-payment.
4. **Which suspicious readings are errors vs warnings?** Detailed in Section 2 and `audit_log.csv`.

---

## 5. Emergency Memo Revision, Before/After Comparison & Sensitivity Analysis
- **Before vs After Rural 1.14× Correction (Figure 3):** Rural mean loss fell from **27.11% to 23.98%** (-3.13 pp, paired t = 39.74, p = 2.01e-11); Rural unbilled value dropped from Rs 263.5M to Rs 224.3M (-Rs 39.2M).
- **Strategy Comparison (Figure 4):**
  - *Pre-Memo Balanced (Rs 100M, 8 feeders):* Cash Mid Rs 93.47M/yr (Payback 1.07 yr), Overload Cut Mid 98.4h.
  - *Revised Balanced (Rs 70M, 7 feeders, all 4 regions):* Cash Low–High **Rs 48.63M–90.72M/yr (Mid Rs 69.68M, Payback 0.77–1.44 yr / Mid 1.00 yr)**, Overload Cut **54.5–84.8h (Mid 69.6h)**.
  - *Rejected Finance-Only (Rs 70M):* Cash Mid Rs 113.22M (0.62 yr payback), **0.0h** overload cut.
  - *Rejected Reliability-Heavy (Rs 70M):* Overload Cut Mid 98.4h, Cash Mid Rs 44.42M (1.58 yr payback — too slow for banks).
