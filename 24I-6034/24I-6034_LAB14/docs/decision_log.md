# CityLight Data Audit & Investment Decision Log

## 1. Data Cleaning & Audit Rules (23 Traceable Actions)

| Table | Issue Type | Classification | Rule Applied | Records Affected | Justification / Notes |
|---|---|---|---|---:|---|
| feeder_register | Renamed feeders (July 2025) | Standardization | Canonicalized Court Road Feeder -> Heritage Feeder, Valley Feeder -> New Valley Feeder (preserved former_name) | 2 | Per field_notes.csv (2025-07-01) |
| feeder_register | Mixed capacity units (kVA vs MVA) | Unit Error / Standardization | Converted MVA values x 1000 to uniform capacity_kva; computed effective_capacity_kw = capacity_kva * 0.9 | 6 | Per data_dictionary.txt PF=0.9 rule |
| energy_records | Inconsistent feeder names / casing / abbreviations / renames | Name Standardization | Trimmed spaces, replaced hyphens, expanded 'Fdr'->'Feeder', applied July renames | 44 | 71 raw variants -> 40 canonical feeders |
| energy_records | Mixed energy/load units (MWh vs kWh, MW vs kW) | Unit Standardization | Converted MWh->kWh (x1000) and MW->kW (x1000) | 53 | 35 MWh energy rows, 18 MW peak load rows |
| energy_records | Duplicate feeder-month records | Data Error | Dropped exact duplicate (feeder_name_clean, month) rows keeping first occurrence | 12 | Reduced 492 rows -> 480 unique feeder-month rows |
| energy_records | Negative energy_supplied values | Data Error | Took absolute value (sign-entry error confirmed against adjacent months & billed kWh) | 2 | Mango Grove 2025-03 (-207,584) and Well Side 2025-03 (-268,721) |
| billing_records | Inconsistent feeder names & tariff labels | Standardization | Canonicalized feeder names and tariff categories (Dom./domestic->Domestic, Ind.->Industrial, etc.) | 106 | 113 feeder variants; 23 tariff label variants normalized |
| billing_records | Duplicate billing rows | Data Error | Dropped exact duplicate (feeder_name_clean, month, tariff_clean) rows | 25 | Reduced 1,105 rows -> 1,080 unique feeder-month-tariff rows |
| billing_records | Missing amount_paid_rs | Data Error (Missing) | Imputed using feeder-tariff median collection ratio * amount_billed_rs | 18 | Prevents undercounting cash paid in affected feeder-months (e.g. Canal 2025-03) |
| energy_records | Corrupted energy_billed > energy_supplied | Data Error | Cross-verified against billing_records (Rs/kWh dropped ~25%); recomputed energy_billed = amount_billed_rs / feeder median Rs/kWh | 5 | Heritage (Mar, Jul), Orchard (Aug), Warehouse (Mar), Pasture (Mar) |
| energy_records | Missing energy_billed | Data Error (Missing) | Recomputed from billing_records: amount_billed_rs / feeder median Rs/kWh | 1 | Cement Feeder 2025-09 |
| energy_records | Missing energy_supplied | Data Error (Missing) | Imputed via clean energy_billed / feeder median (billed/supplied ratio) | 5 | Orchard Jan, Dry Port Jan, Assembly Dec, Harvest Aug, Clocktower Aug |
| energy_records | Missing peak_load | Data Error (Missing) | Imputed via supplied_kwh * feeder median (peak_kW / supplied_kWh ratio) | 4 | Station Sep, Canal Feb & Jun, Mango Grove Feb |
| outage_logs | Inconsistent feeder names & cause casing | Standardization | Canonicalized feeder names and 24 raw cause strings into 6 standard causes | 142 | 132 feeder variants; 104 cause strings normalized |
| outage_logs | Duplicate outage_id rows | Data Error | Dropped exact duplicate outage_id rows keeping first occurrence | 60 | Reduced 1,880 rows -> 1,820 unique outage events |
| outage_logs | Mixed timestamp formats (DD/MM/YYYY vs YYYY-MM-DD) | Format Standardization | Parsed DD/MM/YYYY HH:MM and ISO timestamps explicitly into unified datetime | 182 | All 1,820 unique events parsed with 0 NaT start times |
| outage_logs | Swapped start_time and restoration_time (negative durations) | Data Error | Swapped timestamps when restoration_time < start_time (confirmed start minutes are multiples of 5) | 25 | Recovered 25 valid outage events (0.45h to 3.60h) |
| outage_logs | Missing restoration_time | Data Error (Missing) | Imputed outage duration using feeder-cause median (fallback to cause median) | 20 | Preserves outage counts and prevents understating outage hours |
| field_notes / energy_records | Lakeside Feeder Apr-Dec identical manual readings | Warning (Preserved) | Preserved values; flagged 9 months as flatlined manual estimates (do not infer seasonal variation) | 9 | field_notes.csv 2025-08-02: access problem, entered by hand |
| field_notes / energy_records | Dry Port Feeder May partial-month supply | Warning (Preserved) | Preserved genuine partial-month reading; loss % and peak_kW remain valid | 1 | field_notes.csv 2025-05-06: meter replaced |
| field_notes / energy_records | Cement Feeder Aug industrial shutdown | Warning (Preserved) | Preserved genuine demand drop (-62% vs Jul); not an error | 1 | field_notes.csv 2025-08-19: major plant annual maintenance |
| field_notes / energy_records | Old Bazaar & Maple persistent high loss (~32-35%) | Warning (Preserved) | Confirmed real physical theft/bypass losses via field inspections; preserved | 24 | field_notes.csv 2025-06-11 & 2025-07-23 |
| energy_records (Memo) | Rural grid meters 14% over-reporting (Sep-Dec 2025) | Memo Correction | Divided energy_supplied by 1.14 for all 10 Rural feeders in Sep-Dec 2025; billed, paid, peak, outages unchanged | 40 | Resolves field_notes.csv 2025-10-14 Canal Feeder warning & Board Memo directive |

## 2. Emergency Memo Revision Decisions (Pre-Memo Rs 100M -> Post-Memo Rs 70M)
- **Metering Fault Corrected:** Rural `energy_supplied` in Sep–Dec 2025 (40 feeder-month rows) divided by `1.14`. Mean Rural unbilled loss dropped from **27.11%** to **23.98%** (-3.13 pp; paired t = 39.74, p = 2.01e-11), resolving `field_notes.csv` 2025-10-14 Canal Feeder warning.
- **Budget Cut & Regional Mandate:** Budget reduced from **Rs 100M to Rs 70M** (-30%), with mandatory coverage of **all 4 regions** (`Central`, `Industrial`, `Suburban`, `Rural`).
- **Feeder Changes (Pre-Memo vs Revised):**
  - **Left the plan:** `F40 Mango Grove Feeder` (Rural, Transformer upgrade Rs 15M) — deferred because Rural's corrected loss rank fell and Rural's sole allocation within the Rs 70M cap prioritizes `F35 Brick Kiln Feeder` (65.5h overload outages vs 50.0h on Mango Grove).
  - **Downgraded tier (Smart Metering Rs 8M -> Community Recovery Rs 3M) to preserve cash breadth:** `F03 Museum Feeder` (Central), `F08 Fountain Feeder` (Central), `F30 Pinewood Feeder` (Suburban) — saving Rs 15M while maintaining collection recovery engagement.
  - **Retained in full:** `F29 Meadow Feeder` (Anti-theft Rs 12M + Smart metering Rs 8M), `F02 Library Feeder` (Smart metering Rs 8M), `F15 Dry Port Feeder` (Transformer upgrade Rs 15M + Community recovery Rs 3M), `F35 Brick Kiln Feeder` (Transformer upgrade Rs 15M).
- **Rejected Alternatives:**
  1. `Finance-Only (Rs 70M)`: Recovers Rs 113.2M/yr midpoint (0.62 yr payback) but saves **0.0 overload outage hours**, leaving `Brick Kiln` (65.5h) and `Dry Port` (55.6h, 114.7% peak loading) exposed to summer failure.
  2. `Reliability-Heavy (Rs 70M)`: Cuts 98.4 overload hours/yr via 3 transformer upgrades but recovers only **Rs 44.4M/yr midpoint** (1.58 yr payback), failing the sub-1-year liquidity recovery banks require.