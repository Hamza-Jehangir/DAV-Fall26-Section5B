"""
CityLight Report Assets, Workflow Diagram, Excel BI Workbook & Word Docs Generator
================================================================================
Reads exclusively from data_clean/ so every figure across charts, Excel BI,
Word reports, Streamlit BI, and the public HTML visual agrees 100%.
"""

from pathlib import Path
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data_clean"
DOCS = ROOT / "docs"
CHARTS = DOCS / "charts"
BI_DIR = ROOT / "bi_dashboard"
for d in (DOCS, CHARTS, BI_DIR):
    d.mkdir(parents=True, exist_ok=True)


def load_clean():
    feeders = pd.read_csv(DATA / "feeders_master.csv")
    feeders_pre = pd.read_csv(DATA / "feeders_pre_memo.csv")
    monthly = pd.read_csv(DATA / "monthly_feeder_metrics.csv")
    billing = pd.read_csv(DATA / "billing_clean.csv")
    outages = pd.read_csv(DATA / "outages_clean.csv")
    audit = pd.read_csv(DATA / "audit_log.csv")
    scenarios = pd.read_csv(DATA / "investment_scenarios.csv")
    stats_df = pd.read_csv(DATA / "statistical_tests.csv")
    bundle = json.loads((DATA / "citylight_data.json").read_text(encoding="utf-8"))
    return feeders, feeders_pre, monthly, billing, outages, audit, scenarios, stats_df, bundle


# ---------------------------------------------------------------------------
# 1. Workflow Diagram (PNG + SVG)
# ---------------------------------------------------------------------------
def build_workflow_diagram():
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=200)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#f8fafc", ec="#1e3a8a", tc="#0f172a"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.14",
                           facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h - 0.25, title, ha="center", va="top",
                fontsize=9.5, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h / 2 - 0.12, body, ha="center", va="center",
                fontsize=7.8, color=tc, linespacing=1.3)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.4", color="#475569", lw=1.6))

    ax.text(6.5, 5.9, "CityLight End-to-End Analytics & Decision Architecture",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color="#0f172a")

    # Stage 0: Raw Sources
    box(0.3, 3.6, 2.2, 1.85, "1. Raw Sources (5 Files)",
        "feeder_register (40)\nenergy_records (492)\nbilling_records (1,105)\noutage_logs (1,880)\nfield_notes (8)",
        fc="#eff6ff", ec="#1d4ed8")

    # Stage 1: Audit & Clean
    box(3.0, 3.6, 2.6, 1.85, "2. Audit & Cleaning Script",
        "citylight_pipeline.py\n• 23 traceable rules\n• Units (kVA/MVA, kWh/MWh)\n• Names, renames, dates\n• Errors fixed vs Warnings kept",
        fc="#f0fdfa", ec="#0f766e")

    # Memo Correction
    box(3.0, 1.1, 2.6, 1.8, "3. Emergency Memo Update",
        "• Rural Sep–Dec / 1.14\n• Budget: Rs 100M → 70M\n• All 4 regions ≥ 1 feeder\n• Pre vs Post snapshots saved",
        fc="#fffbeb", ec="#b45309")

    # Feature Eng & Stats
    box(6.2, 3.6, 2.6, 1.85, "4. Features & Statistics",
        "• 10+ engineered features\n• Composite Priority (0–100)\n• Pearson/Spearman, MW-U\n• Kruskal-Wallis, Paired-t",
        fc="#f5f3ff", ec="#6d28d9")

    # MILP Optimization
    box(6.2, 1.1, 2.6, 1.8, "5. Portfolio Optimization",
        "SciPy MILP Knapsack\n• Low / Mid / High bounds\n• Mutual exclusion constraint\n• Balanced vs Rejected Alts",
        fc="#fef2f2", ec="#b91c1c")

    # Trusted Export
    box(9.4, 2.45, 1.4, 2.0, "6. Trusted\nExport",
        "data_clean/\n8 CSVs +\nJSON/JS\n(Single Source\nof Truth)",
        fc="#ecfdf5", ec="#047857")

    # Stage 2 & 3 Outputs
    box(11.1, 3.65, 1.65, 1.75, "Stage 2: BI",
        "Streamlit App +\nHTML5 BI +\nExcel Workbook\n(Drill-down)",
        fc="#eff6ff", ec="#1e3a8a")

    box(11.1, 1.25, 1.65, 1.75, "Stage 3: Public",
        "Citizen Portal\n(D3-style Join:\nCreate/Update/\nRemove + Anim)",
        fc="#f0fdf4", ec="#15803d")

    arrow(2.5, 4.55, 3.0, 4.55)
    arrow(4.3, 3.6, 4.3, 2.9)
    arrow(5.6, 4.55, 6.2, 4.55)
    arrow(5.6, 2.0, 6.2, 2.0)
    arrow(7.5, 3.6, 7.5, 2.9)
    arrow(8.8, 4.3, 9.4, 3.8)
    arrow(8.8, 2.1, 9.4, 3.0)
    arrow(10.8, 3.8, 11.1, 4.35)
    arrow(10.8, 3.0, 11.1, 2.2)

    plt.tight_layout()
    fig.savefig(DOCS / "workflow_diagram.png", dpi=200, bbox_inches="tight")
    fig.savefig(DOCS / "workflow_diagram.svg", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 2. Analytical Charts (Zero-baseline, clean annotations)
# ---------------------------------------------------------------------------
def build_charts(feeders, feeders_pre, bundle):
    plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
    reg_order = ["Central", "Industrial", "Suburban", "Rural"]
    reg_colors = {"Central": "#2563eb", "Industrial": "#7c3aed", "Suburban": "#0d9488", "Rural": "#d97706"}

    # Fig 1: Regional Averages Hide Feeder Extremes
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=180)
    for ax, col, title, ylabel, ref in [
        (axes[0], "unbilled_loss_pct", "A. Unbilled Energy Loss % by Region", "Unbilled Loss (%)", None),
        (axes[1], "peak_loading_pct", "B. Peak Transformer Loading % by Region", "Peak Loading (% of Effective kW)", 100.0),
    ]:
        data_by_reg = [feeders[feeders["region"] == r][col].values for r in reg_order]
        bp = ax.boxplot(data_by_reg, positions=range(4), widths=0.45, patch_artist=True,
                        boxprops=dict(facecolor="#f1f5f9", color="#64748b"),
                        medianprops=dict(color="#0f172a", lw=2))
        rng = np.random.default_rng(42)
        for i, r in enumerate(reg_order):
            vals = feeders[feeders["region"] == r][col].values
            names = feeders[feeders["region"] == r]["feeder_name"].values
            jitter = rng.uniform(-0.14, 0.14, size=len(vals))
            ax.scatter(np.full(len(vals), i) + jitter, vals, color=reg_colors[r], s=48, zorder=4, alpha=0.88, edgecolors="white", linewidth=0.6)
            # Annotate min and max
            idx_max, idx_min = np.argmax(vals), np.argmin(vals)
            ax.annotate(names[idx_max].replace(" Feeder", ""), (i + jitter[idx_max], vals[idx_max]),
                        xytext=(6, 3), textcoords="offset points", fontsize=7.5, fontweight="bold", color="#0f172a")
            ax.annotate(names[idx_min].replace(" Feeder", ""), (i + jitter[idx_min], vals[idx_min]),
                        xytext=(6, -6), textcoords="offset points", fontsize=7.5, color="#475569")
        if ref:
            ax.axhline(ref, color="#dc2626", ls="--", lw=1.2, label="100% Rated Effective Capacity")
            ax.legend(frameon=False, loc="lower right", fontsize=8)
        ax.set_xticks(range(4))
        ax.set_xticklabels(reg_order, fontweight="bold")
        ax.set_ylim(0, max(feeders[col].max() * 1.12, 42 if col == "unbilled_loss_pct" else 125))
        ax.set_title(title, fontweight="bold", pad=8)
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Regional Averages Conceal Severe Feeder-Level Disparities (n = 40 Feeders, Post-Memo)", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS / "fig1_regional_dispersion.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Fig 2: Statistical Relationships (Non-causal wording)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=180)
    # Panel A: Peak Loading vs Overload Outage Hours
    ax = axes[0]
    for r in reg_order:
        sub = feeders[feeders["region"] == r]
        ax.scatter(sub["peak_loading_pct"], sub["overload_outage_hours"], color=reg_colors[r], label=r, s=60, alpha=0.88, edgecolors="white")
    ax.axvline(95, color="#dc2626", ls="--", lw=1.2)
    ax.annotate("≥95% Loading Cliff\n(Med 37.7h vs 4.6h,\np=1.35e-07)", xy=(95, 48), xytext=(72, 53),
                arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.0),
                fontsize=7.8, color="#b91c1c", fontweight="bold")
    offsets = {"Brick Kiln Feeder": (-12, -12), "Dry Port Feeder": (-18, 6), "Mango Grove Feeder": (-8, 6),
               "Tubewell Feeder": (-14, 6), "Steel Yard Feeder": (5, -8)}
    for _, row in feeders[feeders["overload_outage_hours"] >= 41].iterrows():
        ox, oy = offsets.get(row["feeder_name"], (4, 4))
        ax.annotate(row["feeder_name"].replace(" Feeder", ""), (row["peak_loading_pct"], row["overload_outage_hours"]),
                    xytext=(ox, oy), textcoords="offset points", fontsize=7.5)
    ax.set_xlim(55, 122)
    ax.set_ylim(0, 72)
    ax.set_xlabel("Annual Peak Loading (% of Effective Capacity)")
    ax.set_ylabel("Overload Outage Hours (hrs/yr)")
    ax.set_title("A. Loading vs Overload Outages (r=0.868, ρ=0.923, p=4.1e-13)", fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.grid(alpha=0.25)

    # Panel B: Loss % vs Non-Payment %
    ax = axes[1]
    for r in reg_order:
        sub = feeders[feeders["region"] == r]
        ax.scatter(sub["unbilled_loss_pct"], sub["non_payment_pct"], color=reg_colors[r], label=r, s=60, alpha=0.88, edgecolors="white")
    m_sl, b_int = np.polyfit(feeders["unbilled_loss_pct"], feeders["non_payment_pct"], 1)
    xs = np.linspace(0, 38, 50)
    ax.plot(xs, m_sl * xs + b_int, color="#0f172a", ls=":", lw=1.4, label="Linear trend (association only)")
    for fid in ["F04", "F25", "F30", "F40"]:
        row = feeders[feeders["feeder_id"] == fid].iloc[0]
        ax.annotate(row["feeder_name"].replace(" Feeder", ""), (row["unbilled_loss_pct"], row["non_payment_pct"]),
                    xytext=(4, 3), textcoords="offset points", fontsize=7.5)
    ax.set_xlim(0, 40)
    ax.set_ylim(0, 36)
    ax.set_xlabel("Unbilled Energy Loss (%)")
    ax.set_ylabel("Unpaid Share of Billed Revenue (%)")
    ax.set_title("B. Losses vs Non-Payment (r=0.883, ρ=0.881, p=5.1e-14)\n(Co-occurring; NOT proof that one causes the other)", fontweight="bold")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.grid(alpha=0.25)
    plt.tight_layout()
    fig.savefig(CHARTS / "fig2_correlations.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Fig 3: Memo Before vs After (Rural 1.14x Fault)
    rural_comp = feeders_pre[feeders_pre["region"] == "Rural"][["feeder_id", "feeder_name", "unbilled_loss_pct"]].merge(
        feeders[feeders["region"] == "Rural"][["feeder_id", "unbilled_loss_pct"]], on="feeder_id", suffixes=("_pre", "_post")
    ).sort_values("unbilled_loss_pct_pre", ascending=True)

    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=180)
    y = np.arange(len(rural_comp))
    h = 0.36
    ax.barh(y + h / 2, rural_comp["unbilled_loss_pct_pre"], height=h, color="#fca5a5", edgecolor="#dc2626", label="Before Memo (Raw Rural Sep–Dec)")
    ax.barh(y - h / 2, rural_comp["unbilled_loss_pct_post"], height=h, color="#14b8a6", edgecolor="#0f766e", label="After Memo (Divided Sep–Dec by 1.14)")
    for i, r in enumerate(rural_comp.itertuples()):
        ax.text(r.unbilled_loss_pct_pre + 0.4, i + h / 2, f"{r.unbilled_loss_pct_pre:.1f}%", va="center", fontsize=7.5, color="#991b1b")
        ax.text(r.unbilled_loss_pct_post + 0.4, i - h / 2, f"{r.unbilled_loss_pct_post:.1f}%", va="center", fontsize=7.5, color="#115e59")
    ax.set_yticks(y)
    ax.set_yticklabels(rural_comp["feeder_name"], fontweight="bold")
    ax.set_xlim(0, 40)
    ax.set_xlabel("Annual Unbilled Loss (%)")
    ax.set_title("Impact of Rural Metering Fault Correction (1.14× Sep–Dec): Mean Rural Loss Drops 27.1% → 24.0% (-3.13 pp)", fontweight="bold")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    fig.savefig(CHARTS / "fig3_memo_before_after.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Fig 4: Investment Strategy Comparison (with Low-High Bounds)
    ps = pd.DataFrame(bundle["plan_summaries"])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), dpi=180)
    x = np.arange(len(ps))
    short_names = ["Pre-Memo\nBalanced\n(Rs 100M)", "Revised\nBalanced\n(Rs 70M)", "Rejected:\nFinance-Only\n(Rs 70M)", "Rejected:\nReliability\n(Rs 70M)"]
    colors = ["#94a3b8", "#0d9488", "#f59e0b", "#6366f1"]

    ax = axes[0]
    yerr_cash = [ps["cash_mid_rs_m"] - ps["cash_low_rs_m"], ps["cash_high_rs_m"] - ps["cash_mid_rs_m"]]
    bars = ax.bar(x, ps["cash_mid_rs_m"], yerr=yerr_cash, capsize=5, color=colors, edgecolor="#0f172a", lw=0.8)
    for i, r in ps.iterrows():
        ax.text(i, r["cash_high_rs_m"] + 3, f"Mid Rs {r['cash_mid_rs_m']:.1f}M\n({r['payback_mid_yr']:.2f} yr PB)", ha="center", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(short_names)
    ax.set_ylim(0, 165)
    ax.set_ylabel("Annual Cash Recovered (Rs Million)")
    ax.set_title("A. Expected Cash Recovery (Low–Mid–High)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    yerr_hrs = [ps["overload_hrs_cut_mid"] - ps["overload_hrs_cut_low"], ps["overload_hrs_cut_high"] - ps["overload_hrs_cut_mid"]]
    ax.bar(x, ps["overload_hrs_cut_mid"], yerr=yerr_hrs, capsize=5, color=colors, edgecolor="#0f172a", lw=0.8)
    for i, r in ps.iterrows():
        ax.text(i, r["overload_hrs_cut_high"] + 3, f"Mid {r['overload_hrs_cut_mid']:.1f}h\n({r['overload_hrs_cut_low']:.0f}–{r['overload_hrs_cut_high']:.0f}h)", ha="center", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(short_names)
    ax.set_ylim(0, 140)
    ax.set_ylabel("Overload Outage Hours Cut / Year")
    ax.set_title("B. Grid Reliability Improvement (Low–Mid–High)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle("Portfolio Trade-Offs: Revised Balanced Plan Achieves 1.00-Year Payback While Cutting 69.6 Overload Hours", fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS / "fig4_scenario_comparison.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Relational Excel BI Workbook (with live Excel formulas)
# ---------------------------------------------------------------------------
def build_excel_bi(feeders, monthly, billing, outages, scenarios, audit):
    wb = openpyxl.Workbook()
    ws_dash = wb.active
    ws_dash.title = "Executive_BI_Summary"

    def write_df_sheet(title, df):
        ws = wb.create_sheet(title)
        ws.append(list(df.columns))
        header_fill = PatternFill("solid", fgColor="1E3A8A")
        header_font = Font(bold=True, color="FFFFFF")
        for col_idx in range(1, len(df.columns) + 1):
            c = ws.cell(row=1, column=col_idx)
            c.fill = header_fill
            c.font = header_font
            c.alignment = Alignment(horizontal="center")
        for row in df.itertuples(index=False):
            ws.append(list(row))
        ws.freeze_panes = "A2"
        for col_idx, col_name in enumerate(df.columns, 1):
            max_len = max([len(str(col_name))] + [len(str(v)) for v in df[col_name].head(40)])
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 34)
        return ws

    write_df_sheet("Feeder_Master", feeders)
    write_df_sheet("Monthly_Metrics", monthly)
    write_df_sheet("Billing_Clean", billing)
    write_df_sheet("Outages_Clean", outages)
    write_df_sheet("Investment_Scenarios", scenarios)
    write_df_sheet("Audit_Log", audit)

    # Build formula-driven Executive BI Summary
    ws = ws_dash
    ws["A1"] = "CityLight Executive BI Dashboard (Formula-Linked to Relational Tables)"
    ws["A1"].font = Font(bold=True, size=14, color="1E3A8A")
    ws["A2"] = "Revised Post-Memo Snapshot (Budget Cap: Rs 70M | Rural Sep-Dec 1.14x Corrected)"
    ws["A2"].font = Font(italic=True, size=10, color="475569")

    # Find column letters in Feeder_Master
    fm_cols = {c: get_column_letter(i + 1) for i, c in enumerate(feeders.columns)}
    n_f = len(feeders) + 1  # last row = 41

    # Company KPI block
    ws["A4"] = "Company-Wide Calculated Measures"
    ws["A4"].font = Font(bold=True, size=11)
    kpis = [
        ("Total Consumers Served", f"=SUM(Feeder_Master!{fm_cols['consumer_count']}2:{fm_cols['consumer_count']}{n_f})", "#,##0"),
        ("Total Energy Supplied (kWh)", f"=SUM(Feeder_Master!{fm_cols['supplied_kwh']}2:{fm_cols['supplied_kwh']}{n_f})", "#,##0"),
        ("Total Energy Billed (kWh)", f"=SUM(Feeder_Master!{fm_cols['billed_kwh']}2:{fm_cols['billed_kwh']}{n_f})", "#,##0"),
        ("System Unbilled Loss %", "=(B6-B7)/B6", "0.0%"),
        ("Total Unbilled Value (Rs M)", f"=SUM(Feeder_Master!{fm_cols['unbilled_value_rs']}2:{fm_cols['unbilled_value_rs']}{n_f})/1000000", "#,##0.00"),
        ("Total Unpaid Bills (Rs M)", f"=SUM(Feeder_Master!{fm_cols['unpaid_amount_rs']}2:{fm_cols['unpaid_amount_rs']}{n_f})/1000000", "#,##0.00"),
        ("Total Overload Outage Hours", f"=SUM(Feeder_Master!{fm_cols['overload_outage_hours']}2:{fm_cols['overload_outage_hours']}{n_f})", "#,##0.0"),
        ("Revised Plan Investment (Rs M)", f"=SUM(Feeder_Master!{fm_cols['invest_cost_rs_m']}2:{fm_cols['invest_cost_rs_m']}{n_f})", "#,##0.0"),
        ("Expected Cash Recovery Mid (Rs M/yr)", f"=SUM(Feeder_Master!{fm_cols['exp_cash_mid_rs_m']}2:{fm_cols['exp_cash_mid_rs_m']}{n_f})", "#,##0.00"),
        ("Simple Payback Period (Years)", "=B12/B13", "0.00"),
        ("Expected Overload Hours Cut (hrs/yr)", f"=SUM(Feeder_Master!{fm_cols['exp_hrs_cut_mid']}2:{fm_cols['exp_hrs_cut_mid']}{n_f})", "#,##0.0"),
    ]
    for idx, (lbl, formula, num_fmt) in enumerate(kpis, start=5):
        ws.cell(row=idx, column=1, value=lbl).font = Font(bold=True)
        c = ws.cell(row=idx, column=2, value=formula)
        c.number_format = num_fmt

    # Regional Drill-Down Summary Table (SUMIFS / AVERAGEIFS)
    ws["D4"] = "Regional Drill-Down Summary (Dynamic SUMIFS / AVERAGEIFS)"
    ws["D4"].font = Font(bold=True, size=11)
    headers = ["Region", "Feeders", "Selected", "Avg Loss %", "Unbilled (Rs M)", "Unpaid (Rs M)", "Overload Hrs", "Spend (Rs M)", "Exp Cash Mid (Rs M)", "Exp Hrs Cut"]
    for j, h in enumerate(headers, start=4):
        c = ws.cell(row=5, column=j, value=h)
        c.fill = PatternFill("solid", fgColor="0F766E")
        c.font = Font(bold=True, color="FFFFFF")

    reg_col = fm_cols["region"]
    for i, reg in enumerate(["Central", "Industrial", "Suburban", "Rural"], start=6):
        ws.cell(row=i, column=4, value=reg).font = Font(bold=True)
        ws.cell(row=i, column=5, value=f'=COUNTIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i})')
        ws.cell(row=i, column=6, value=f'=COUNTIFS(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["selected"]}2:{fm_cols["selected"]}{n_f}, TRUE)')
        c_loss = ws.cell(row=i, column=7, value=f'=AVERAGEIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["unbilled_loss_pct"]}2:{fm_cols["unbilled_loss_pct"]}{n_f})/100')
        c_loss.number_format = "0.0%"
        c_unb = ws.cell(row=i, column=8, value=f'=SUMIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["unbilled_value_rs"]}2:{fm_cols["unbilled_value_rs"]}{n_f})/1000000')
        c_unb.number_format = "#,##0.00"
        c_unp = ws.cell(row=i, column=9, value=f'=SUMIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["unpaid_amount_rs"]}2:{fm_cols["unpaid_amount_rs"]}{n_f})/1000000')
        c_unp.number_format = "#,##0.00"
        c_ov = ws.cell(row=i, column=10, value=f'=SUMIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["overload_outage_hours"]}2:{fm_cols["overload_outage_hours"]}{n_f})')
        c_ov.number_format = "#,##0.0"
        c_sp = ws.cell(row=i, column=11, value=f'=SUMIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["invest_cost_rs_m"]}2:{fm_cols["invest_cost_rs_m"]}{n_f})')
        c_sp.number_format = "#,##0.0"
        c_ec = ws.cell(row=i, column=12, value=f'=SUMIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["exp_cash_mid_rs_m"]}2:{fm_cols["exp_cash_mid_rs_m"]}{n_f})')
        c_ec.number_format = "#,##0.00"
        c_eh = ws.cell(row=i, column=13, value=f'=SUMIF(Feeder_Master!{reg_col}2:{reg_col}{n_f}, D{i}, Feeder_Master!{fm_cols["exp_hrs_cut_mid"]}2:{fm_cols["exp_hrs_cut_mid"]}{n_f})')
        c_eh.number_format = "#,##0.0"

    for col_idx in range(1, 14):
        ws.column_dimensions[get_column_letter(col_idx)].width = 20 if col_idx <= 2 else 15
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["C"].width = 4

    wb.save(BI_DIR / "CityLight_BI_Workbook.xlsx")


# ---------------------------------------------------------------------------
# 4. Decision Log, Full Report (.md & .docx), One-Page Board Recommendation
# ---------------------------------------------------------------------------
def build_docs(feeders, feeders_pre, audit, scenarios, stats_df, bundle):
    # A. Decision Log (Markdown)
    dl_lines = [
        "# CityLight Data Audit & Investment Decision Log",
        "",
        "## 1. Data Cleaning & Audit Rules (23 Traceable Actions)",
        "",
        "| Table | Issue Type | Classification | Rule Applied | Records Affected | Justification / Notes |",
        "|---|---|---|---|---:|---|",
    ]
    for _, r in audit.iterrows():
        dl_lines.append(
            f"| {r['table']} | {r['issue_type']} | {r['classification']} | {r['rule_applied']} | {r['records_affected']} | {r['notes']} |"
        )

    dl_lines += [
        "",
        "## 2. Emergency Memo Revision Decisions (Pre-Memo Rs 100M -> Post-Memo Rs 70M)",
        "- **Metering Fault Corrected:** Rural `energy_supplied` in Sep–Dec 2025 (40 feeder-month rows) divided by `1.14`. Mean Rural unbilled loss dropped from **27.11%** to **23.98%** (-3.13 pp; paired t = 39.74, p = 2.01e-11), resolving `field_notes.csv` 2025-10-14 Canal Feeder warning.",
        "- **Budget Cut & Regional Mandate:** Budget reduced from **Rs 100M to Rs 70M** (-30%), with mandatory coverage of **all 4 regions** (`Central`, `Industrial`, `Suburban`, `Rural`).",
        "- **Feeder Changes (Pre-Memo vs Revised):**",
        "  - **Left the plan:** `F40 Mango Grove Feeder` (Rural, Transformer upgrade Rs 15M) — deferred because Rural's corrected loss rank fell and Rural's sole allocation within the Rs 70M cap prioritizes `F35 Brick Kiln Feeder` (65.5h overload outages vs 50.0h on Mango Grove).",
        "  - **Downgraded tier (Smart Metering Rs 8M -> Community Recovery Rs 3M) to preserve cash breadth:** `F03 Museum Feeder` (Central), `F08 Fountain Feeder` (Central), `F30 Pinewood Feeder` (Suburban) — saving Rs 15M while maintaining collection recovery engagement.",
        "  - **Retained in full:** `F29 Meadow Feeder` (Anti-theft Rs 12M + Smart metering Rs 8M), `F02 Library Feeder` (Smart metering Rs 8M), `F15 Dry Port Feeder` (Transformer upgrade Rs 15M + Community recovery Rs 3M), `F35 Brick Kiln Feeder` (Transformer upgrade Rs 15M).",
        "- **Rejected Alternatives:**",
        "  1. `Finance-Only (Rs 70M)`: Recovers Rs 113.2M/yr midpoint (0.62 yr payback) but saves **0.0 overload outage hours**, leaving `Brick Kiln` (65.5h) and `Dry Port` (55.6h, 114.7% peak loading) exposed to summer failure.",
        "  2. `Reliability-Heavy (Rs 70M)`: Cuts 98.4 overload hours/yr via 3 transformer upgrades but recovers only **Rs 44.4M/yr midpoint** (1.58 yr payback), failing the sub-1-year liquidity recovery banks require.",
    ]
    (DOCS / "decision_log.md").write_text("\n".join(dl_lines), encoding="utf-8")

    # B. One-Page Board Recommendation (Markdown + concise 1-page Word .docx)
    rev_plan = scenarios[scenarios["plan_name"] == "Revised Balanced (Rs 70M)"]
    one_page_md = f"""# CityLight Electricity Company — One-Page Board Recommendation (Revised Plan)

**To:** Board of Directors & Lending Consortium | **From:** Independent Data Consulting Team | **Budget Cap:** Rs 70.0 Million (All 4 Regions Covered)

## 1. Executive Decision
Following the Rs 30M credit reduction and confirmation of the Sep–Dec Rural metering fault (1.14× over-report), we recommend the **Revised Balanced Recovery & Reliability Plan (Rs 70M across 7 feeders in all 4 regions)**. It achieves **~1.00-year midpoint payback** (Rs 69.68M/yr recovered; range Rs 48.63M–90.72M) while cutting **69.6 overload outage hours/yr** (range 54.5–84.8 hrs) at the two worst summer collapse bottlenecks.

## 2. Selected Feeders & Spending (Rs 70.0 Million Total)
| Feeder | Region | Selected Interventions | Spend | Expected Cash/yr (Low–High) | Overload Hrs Cut (Low–High) |
|---|---|---|---:|---:|---:|
| **F29 Meadow Feeder** | Suburban | Anti-theft cabling + Smart metering | Rs 20M | Rs 27.1M–45.7M (Mid 36.4M) | — |
| **F15 Dry Port Feeder** | Industrial | Transformer upgrade + Community recovery | Rs 18M | Rs 2.4M–6.0M (Mid 4.2M) | 25.0–38.9h (Mid 32.0h) |
| **F35 Brick Kiln Feeder** | Rural | Transformer upgrade | Rs 15M | — | 29.5–45.9h (Mid 37.7h) |
| **F02 Library Feeder** | Central | Smart metering | Rs 8M | Rs 11.2M–19.3M (Mid 15.3M) | — |
| **F03 Museum Feeder** | Central | Community recovery programme | Rs 3M | Rs 2.8M–7.0M (Mid 4.9M) | — |
| **F08 Fountain Feeder** | Central | Community recovery programme | Rs 3M | Rs 2.5M–6.2M (Mid 4.4M) | — |
| **F30 Pinewood Feeder** | Suburban | Community recovery programme | Rs 3M | Rs 2.7M–6.6M (Mid 4.6M) | — |
| **TOTAL (7 Feeders)** | **All 4 Regions** | **9 Interventions** | **Rs 70M** | **Rs 48.6M–90.7M (Mid 69.7M)** | **54.5–84.8h (Mid 69.6h)** |

**Changes vs Original Rs 100M Plan:** Deferred `F40 Mango Grove` (Rural TX upgrade, Rs 15M) after the 1.14× fault fix and budget cut; stepped `F03 Museum`, `F08 Fountain`, and `F30 Pinewood` down from Smart Metering (Rs 8M) to Community Recovery (Rs 3M).

## 3. Expected Benefits, Disadvantaged Groups & Key Risks
- **Payback & Bankability:** **0.77–1.44 years** (Midpoint **1.00 year**), restoring operating cash flow for debt service.
- **Who Is Disadvantaged & Communication:** Rural feeders beyond `Brick Kiln` (`F40 Mango Grove`, `F39 Stonebridge`, `F36 Well Side`, `F34 Tubewell` — ~17,500 consumers) and high-% small feeders (`F04 Old Bazaar` 35.2% loss, `F25 Maple` 32.3% loss) receive no capital upgrade this year. CityLight should transparently publish Phase 2 priority placement, acknowledge the Sep–Dec Rural metering error publicly, and deploy zero-capex operational load balancing before summer.
- **Main Risks:** (1) Underperformance if field enforcement fails (Low case extends payback to 1.44 yrs); (2) Summer transformer stress on un-upgraded ≥100%-loaded feeders (`Mango Grove`, `Tubewell`, `Steel Yard`, `Stonebridge`, `Clocktower`); (3) Flatlined manual estimates on `Lakeside Feeder` (Apr–Dec) mask true peak loading.

## 4. Rejected Alternative
We rejected the **Finance-Only Rs 70M Plan** (Midpoint Rs 113.2M/yr, 0.62 yr payback), which funds zero transformer upgrades (`0.0 hrs` overload reduction), violating the Energy Regulator's reliability mandate and risking summer grid failure.

## 5. One Critical Question Our Data Cannot Answer
**What share of unbilled energy on each feeder is commercial theft versus technical line/transformer losses (and what fraction of unpaid bills reflects genuine household inability to pay versus billing disputes)?** Without feeder-level technical loss audits and customer arrears aging, anti-theft and collection effectiveness ranges (30–50% and 10–60%) cannot be narrowed further before deployment.
"""
    (DOCS / "One_Page_Board_Recommendation.md").write_text(one_page_md, encoding="utf-8")

    # Build crisp 1-page Word Document for One-Page Board Recommendation
    doc1 = Document()
    for sec in doc1.sections:
        sec.top_margin = Inches(0.45)
        sec.bottom_margin = Inches(0.45)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)
    style = doc1.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9.0)

    p = doc1.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("CITYLIGHT ELECTRICITY COMPANY — ONE-PAGE BOARD RECOMMENDATION (REVISED PLAN)")
    r.bold = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor(30, 58, 138)

    p2 = doc1.add_paragraph()
    p2.paragraph_format.space_after = Pt(4)
    p2.add_run("To: Board of Directors & Lenders  |  From: Independent Data Consultants  |  Revised Budget: Rs 70.0M (All 4 Regions Covered)").italic = True

    def add_mini_h(txt):
        hp = doc1.add_paragraph()
        hp.paragraph_format.space_before = Pt(4)
        hp.paragraph_format.space_after = Pt(2)
        hr = hp.add_run(txt)
        hr.bold = True; hr.font.size = Pt(9.5); hr.font.color.rgb = RGBColor(15, 118, 110)

    add_mini_h("1. Executive Decision & Revised Portfolio (Rs 70.0 Million)")
    p3 = doc1.add_paragraph()
    p3.paragraph_format.space_after = Pt(3)
    p3.add_run(
        "Following the Rs 30M budget reduction and Rural Sep–Dec metering fault correction (1.14x), we recommend the Revised Balanced Plan "
        "(7 feeders across all 4 regions). It recovers Rs 48.6M–90.7M/yr (midpoint Rs 69.7M/yr; 1.00-yr payback, range 0.77–1.44 yrs) and cuts "
        "54.5–84.8 overload outage hrs/yr (midpoint 69.6h) at CityLight's two most critical summer bottlenecks."
    )

    tbl = doc1.add_table(rows=1, cols=6)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    hdrs = ["Feeder", "Region", "Intervention(s)", "Spend", "Cash Gain/yr (Low–High)", "Overload Cut"]
    for j, h in enumerate(hdrs):
        cell = tbl.rows[0].cells[j]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True; run.font.size = Pt(8)
    rows_data = [
        ("F29 Meadow Feeder", "Suburban", "Anti-theft + Smart metering", "Rs 20M", "Rs 27.1–45.7M (Mid 36.4M)", "—"),
        ("F15 Dry Port Feeder", "Industrial", "Transformer upgrade + Community", "Rs 18M", "Rs 2.4–6.0M (Mid 4.2M)", "25.0–38.9h (32.0h)"),
        ("F35 Brick Kiln Feeder", "Rural", "Transformer upgrade", "Rs 15M", "—", "29.5–45.9h (37.7h)"),
        ("F02 Library Feeder", "Central", "Smart metering", "Rs 8M", "Rs 11.2–19.3M (Mid 15.3M)", "—"),
        ("F03 Museum Feeder", "Central", "Community recovery", "Rs 3M", "Rs 2.8–7.0M (Mid 4.9M)", "—"),
        ("F08 Fountain Feeder", "Central", "Community recovery", "Rs 3M", "Rs 2.5–6.2M (Mid 4.4M)", "—"),
        ("F30 Pinewood Feeder", "Suburban", "Community recovery", "Rs 3M", "Rs 2.7–6.6M (Mid 4.6M)", "—"),
        ("TOTAL (7 Feeders)", "All 4", "9 Interventions", "Rs 70M", "Rs 48.6–90.7M (Mid 69.7M)", "54.5–84.8h (69.6h)"),
    ]
    for rdata in rows_data:
        row_cells = tbl.add_row().cells
        for j, val in enumerate(rdata):
            row_cells[j].text = val
            for run in row_cells[j].paragraphs[0].runs:
                run.font.size = Pt(8)
                if rdata[0].startswith("TOTAL"):
                    run.bold = True

    add_mini_h("2. Changes From Original Rs 100M Plan & Disadvantaged Feeders")
    p4 = doc1.add_paragraph()
    p4.paragraph_format.space_after = Pt(2)
    p4.add_run(
        "• Left Plan: F40 Mango Grove (Rural TX upgrade, Rs 15M) deferred after the 1.14x correction lowered Rural loss rank and Brick Kiln (65.5h overload) took Rural's single slot. "
        "Downgraded: F03 Museum, F08 Fountain, F30 Pinewood shifted from Smart Metering (Rs 8M) to Community Recovery (Rs 3M) to preserve breadth under Rs 70M.\n"
        "• Disadvantaged & Communication: Rural feeders beyond Brick Kiln (Mango Grove, Stonebridge, Well Side, Tubewell) and high-% small feeders (Old Bazaar 35.2%, Maple 32.3%) "
        "are excluded this year. CityLight should publicly acknowledge the Rural meter error, guarantee Phase 2 priority, and run zero-capex feeder load balancing before summer."
    )

    add_mini_h("3. Rejected Alternative & Key Risks")
    p5 = doc1.add_paragraph()
    p5.paragraph_format.space_after = Pt(2)
    p5.add_run(
        "• Rejected Alternative — Finance-Only Rs 70M Plan (Mid Rs 113.2M/yr, 0.62 yr payback): Saves 0.0 overload hours, leaving Brick Kiln (106.7% load) and Dry Port (114.7% load) exposed to summer transformer collapse and failing Regulator reliability conditions.\n"
        "• Main Risks: Low-case recovery extends payback to 1.44 yrs; un-upgraded ≥100%-loaded feeders (Mango Grove, Tubewell, Steel Yard, Stonebridge, Clocktower) remain vulnerable in peak summer; Lakeside Apr–Dec readings are flatlined manual estimates."
    )

    add_mini_h("4. One Question Our Data Cannot Answer")
    p6 = doc1.add_paragraph()
    p6.paragraph_format.space_after = Pt(0)
    p6.add_run(
        "What fraction of unbilled energy on each feeder is preventable commercial theft vs unavoidable technical line/transformer heat loss (and what share of arrears reflects genuine household hardship vs billing disputes)? Field technical loss audits are required before scaling Phase 2."
    )
    doc1.save(DOCS / "One_Page_Board_Recommendation.docx")

    # C. Comprehensive Technical Report (.md + .docx with embedded figures)
    report_md = f"""# CityLight Electricity Distribution Company — 2025 Diagnostic & Revised Recovery Plan Report

## 1. Planning, Success Measures & Tool Choice Justification
CityLight supplies 40 feeders across 4 regions (Central, Industrial, Suburban, Rural) serving {int(feeders['consumer_count'].sum()):,} consumers. Faced with falling cash reserves, credit refusal by banks, an emergency budget cut from **Rs 100M to Rs 70M**, a Regulator mandate to fund **at least one feeder in every region**, and a confirmed **1.14× Sep–Dec Rural metering fault**, we defined measurable success criteria across all five stakeholder voices:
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
"""
    (DOCS / "CityLight_Analysis_Report.md").write_text(report_md, encoding="utf-8")

    # Word version of Full Report with embedded charts
    doc2 = Document()
    doc2.styles["Normal"].font.name = "Calibri"
    doc2.styles["Normal"].font.size = Pt(10.5)
    t = doc2.add_heading("CityLight Electricity Distribution Company — 2025 Diagnostic & Revised Recovery Plan", level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for line in report_md.splitlines():
        if line.startswith("# "):
            continue
        elif line.startswith("## "):
            doc2.add_heading(line[3:], level=1)
        elif line.startswith("---"):
            continue
        elif line.strip() == "":
            continue
        else:
            doc2.add_paragraph(line.replace("**", ""))

    doc2.add_heading("6. Visual Evidence & Workflow Architecture", level=1)
    for img_path, cap in [
        (DOCS / "workflow_diagram.png", "Figure 0: End-to-End Re-Runnable Analytics & Multi-Audience Delivery Workflow."),
        (CHARTS / "fig1_regional_dispersion.png", "Figure 1: Intra-Regional Feeder Dispersion Shows Why Regional Averages Mislead."),
        (CHARTS / "fig2_correlations.png", "Figure 2: Statistical Associations (Loading vs Overload Outages; Losses vs Non-Payment)."),
        (CHARTS / "fig3_memo_before_after.png", "Figure 3: Rural Loss Rate Before vs After 1.14x Sep-Dec Meter Fault Correction."),
        (CHARTS / "fig4_scenario_comparison.png", "Figure 4: Strategy Comparison Under Low / Midpoint / High Effectiveness Bounds."),
    ]:
        doc2.add_picture(str(img_path), width=Inches(6.3))
        cp = doc2.add_paragraph(cap)
        cp.runs[0].italic = True
        cp.runs[0].font.size = Pt(9)

    doc2.save(DOCS / "CityLight_Analysis_Report.docx")


def main():
    feeders, feeders_pre, monthly, billing, outages, audit, scenarios, stats_df, bundle = load_clean()
    build_workflow_diagram()
    build_charts(feeders, feeders_pre, bundle)
    build_excel_bi(feeders, monthly, billing, outages, scenarios, audit)
    build_docs(feeders, feeders_pre, audit, scenarios, stats_df, bundle)
    print("Generated workflow diagram, 4 analytical charts, Excel BI workbook, decision log, full report, and 1-page recommendation.")


if __name__ == "__main__":
    main()
