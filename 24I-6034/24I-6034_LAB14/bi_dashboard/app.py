"""
CityLight Boardroom Decision System (Stage 2 — Streamlit BI)
============================================================
Run locally:
    streamlit run bi_dashboard/app.py
Reads directly from the exported relational CSV tables in data_clean/.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data_clean"

st.set_page_config(
    page_title="CityLight Boardroom Decision System",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_tables():
    feeders = pd.read_csv(DATA / "feeders_master.csv")
    feeders_pre = pd.read_csv(DATA / "feeders_pre_memo.csv")
    monthly = pd.read_csv(DATA / "monthly_feeder_metrics.csv")
    billing = pd.read_csv(DATA / "billing_clean.csv")
    outages = pd.read_csv(DATA / "outages_clean.csv")
    scenarios = pd.read_csv(DATA / "investment_scenarios.csv")
    stats_df = pd.read_csv(DATA / "statistical_tests.csv")
    audit_df = pd.read_csv(DATA / "audit_log.csv")
    return feeders, feeders_pre, monthly, billing, outages, scenarios, stats_df, audit_df


feeders, feeders_pre, monthly, billing, outages, scenarios, stats_df, audit_df = load_tables()

# ---------------------------------------------------------------------------
# Sidebar Controls (Scenario & Effectiveness Assumptions + Drill-Down)
# ---------------------------------------------------------------------------
st.sidebar.title("⚡ CityLight BI Controls")
memo_mode = st.sidebar.radio(
    "Dataset Snapshot",
    ["Revised Post-Memo (Rs 70M, Rural Corrected)", "Pre-Memo Baseline (Rs 100M, Raw Rural)"],
    index=0,
)
is_post = memo_mode.startswith("Revised")
active_df = feeders.copy() if is_post else feeders_pre.copy()

st.sidebar.markdown("---")
st.sidebar.subheader("Effectiveness Assumptions (Sensitivity)")
preset = st.sidebar.selectbox("Preset Scenario", ["Midpoint (Base Case)", "Conservative (Low)", "Optimistic (High)", "Custom Sliders"])
if preset == "Conservative (Low)":
    eff_at, eff_tx, eff_sm, eff_cm = 30, 45, 35, 10
elif preset == "Optimistic (High)":
    eff_at, eff_tx, eff_sm, eff_cm = 50, 70, 60, 25
elif preset == "Midpoint (Base Case)":
    eff_at, eff_tx, eff_sm, eff_cm = 40, 58, 48, 18
else:
    eff_at = st.sidebar.slider("Anti-Theft Cabling (% Loss Cut)", 30, 50, 40)
    eff_tx = st.sidebar.slider("Transformer Upgrade (% Overload Cut)", 45, 70, 58)
    eff_sm = st.sidebar.slider("Smart Metering (% Unpaid Recovered)", 35, 60, 48)
    eff_cm = st.sidebar.slider("Community Programme (% Unpaid Recovered)", 10, 25, 18)

st.sidebar.markdown("---")
st.sidebar.subheader("Drill-Down Hierarchy")
sel_region = st.sidebar.selectbox("1. Select Region", ["All Regions"] + sorted(active_df["region"].unique().tolist()))
reg_df = active_df if sel_region == "All Regions" else active_df[active_df["region"] == sel_region]
sel_feeder = st.sidebar.selectbox("2. Drill Into Feeder", ["(Regional Overview)"] + sorted(reg_df["feeder_name"].tolist()))

# Live recalculated expected measures based on sliders
plan_name_key = "Revised Balanced (Rs 70M)" if is_post else "Pre-Memo Balanced (Rs 100M)"
active_plan = scenarios[scenarios["plan_name"] == plan_name_key].copy()

def compute_dynamic_effects(df, plan_df):
    out = df.copy()
    at_f = set(plan_df[plan_df["option"] == "Anti-theft cabling"]["feeder_id"])
    tx_f = set(plan_df[plan_df["option"] == "Transformer upgrade"]["feeder_id"])
    sm_f = set(plan_df[plan_df["option"] == "Smart metering"]["feeder_id"])
    cm_f = set(plan_df[plan_df["option"] == "Community recovery"]["feeder_id"])

    out["dyn_cash_at"] = np.where(out["feeder_id"].isin(at_f), out["unbilled_value_rs"] * (eff_at / 100.0), 0.0)
    out["dyn_cash_pay"] = np.where(
        out["feeder_id"].isin(sm_f),
        out["unpaid_amount_rs"] * (eff_sm / 100.0),
        np.where(out["feeder_id"].isin(cm_f), out["unpaid_amount_rs"] * (eff_cm / 100.0), 0.0),
    )
    out["dyn_cash_total_rs"] = out["dyn_cash_at"] + out["dyn_cash_pay"]
    out["dyn_hrs_cut"] = np.where(out["feeder_id"].isin(tx_f), out["overload_outage_hours"] * (eff_tx / 100.0), 0.0)

    out["dyn_exp_loss_pct"] = ((out["unbilled_value_rs"] - out["dyn_cash_at"]) / out["avg_tariff_rs_kwh"] / out["supplied_kwh"] * 100.0).clip(lower=0.0)
    out["dyn_exp_coll_pct"] = ((out["amount_paid_rs"] + out["dyn_cash_pay"]) / out["amount_billed_rs"] * 100.0).clip(upper=100.0)
    out["dyn_exp_outage_hrs"] = (out["outage_hours"] - out["dyn_hrs_cut"]).clip(lower=0.0)
    return out

dyn_df = compute_dynamic_effects(active_df, active_plan)
dyn_reg_df = dyn_df if sel_region == "All Regions" else dyn_df[dyn_df["region"] == sel_region]

# ---------------------------------------------------------------------------
# Header: 30-Second Executive Overview
# ---------------------------------------------------------------------------
st.title("⚡ CityLight Boardroom Decision System (2025 Recovery Plan)")
st.caption(
    f"Snapshot: **{memo_mode}** | Budget Cap: **Rs {'70M' if is_post else '100M'}** | "
    f"Effectiveness: Anti-Theft {eff_at}%, Transformer {eff_tx}%, Smart Meter {eff_sm}%, Community {eff_cm}%"
)

tot_sup_gwh = dyn_df["supplied_kwh"].sum() / 1e6
tot_bill_gwh = dyn_df["billed_kwh"].sum() / 1e6
co_loss_pct = (1 - tot_bill_gwh / tot_sup_gwh) * 100
co_unbilled_m = dyn_df["unbilled_value_rs"].sum() / 1e6
co_unpaid_m = dyn_df["unpaid_amount_rs"].sum() / 1e6
co_coll_pct = dyn_df["amount_paid_rs"].sum() / dyn_df["amount_billed_rs"].sum() * 100
co_outage_hrs = dyn_df["outage_hours"].sum()
co_overload_hrs = dyn_df["overload_outage_hours"].sum()
inv_cost_m = active_plan["cost_rs_m"].sum()
exp_cash_m = dyn_df["dyn_cash_total_rs"].sum() / 1e6
exp_hrs_cut = dyn_df["dyn_hrs_cut"].sum()
payback_yr = inv_cost_m / exp_cash_m if exp_cash_m > 0 else np.nan

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("System Unbilled Loss", f"{co_loss_pct:.1f}%", f"Rs {co_unbilled_m:,.1f}M/yr lost", delta_color="inverse")
k2.metric("Bill Collection Rate", f"{co_coll_pct:.1f}%", f"Rs {co_unpaid_m:,.1f}M unpaid", delta_color="inverse")
k3.metric("Total Outage Hours", f"{co_outage_hrs:,.0f} h", f"{co_overload_hrs:,.0f} h overload")
k4.metric("Planned Investment", f"Rs {inv_cost_m:.0f}M", f"{active_plan['feeder_id'].nunique()} feeders / 4 regions")
k5.metric("Expected Cash Recovery", f"Rs {exp_cash_m:.1f}M/yr", f"Payback: {payback_yr:.2f} yrs")
k6.metric("Overload Hours Cut", f"-{exp_hrs_cut:.1f} h/yr", f"{exp_hrs_cut / co_overload_hrs * 100:.1f}% of overload hrs")

st.info(
    "**30-Second Diagnosis:** CityLight loses **Rs 1.56 billion/year** across unbilled energy (Rs 934.9M) and unpaid bills (Rs 626.5M post-memo), "
    "while 17 feeders operate at ≥95% peak capacity—driving **8.2× higher median overload outages**. "
    "The Revised **Rs 70M** plan recovers **Rs 48.6M–90.7M/yr** (midpoint **Rs 69.7M**, ~1.0-year payback) and cuts **54.5–84.8 overload hours/yr** across all 4 regions."
)

tab1, tab2, tab3, tab4 = st.tabs([
    "1. Company -> Region Drill-Down",
    "2. Single Feeder Diagnostic",
    "3. Investment Plan & Scenarios",
    "4. Memo Revision & Data Audit",
])

# ---------------------------------------------------------------------------
# TAB 1: Company -> Region Drill-Down
# ---------------------------------------------------------------------------
with tab1:
    reg_summary = dyn_df.groupby("region", as_index=False).agg(
        Feeders=("feeder_id", "count"),
        Selected=("selected", "sum"),
        Consumers=("consumer_count", "sum"),
        Avg_Loss_Pct=("unbilled_loss_pct", "mean"),
        Unbilled_Rs_M=("unbilled_value_rs", lambda s: s.sum() / 1e6),
        Avg_Collection_Pct=("collection_efficiency_pct", "mean"),
        Unpaid_Rs_M=("unpaid_amount_rs", lambda s: s.sum() / 1e6),
        Overload_Hrs=("overload_outage_hours", "sum"),
        Invest_Rs_M=("invest_cost_rs_m", "sum"),
        Expected_Cash_M=("dyn_cash_total_rs", lambda s: s.sum() / 1e6),
        Expected_Hrs_Cut=("dyn_hrs_cut", "sum"),
    )
    st.subheader("Regional Health & Capital Allocation")
    st.dataframe(reg_summary.round(2), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        fig_scatter = px.scatter(
            dyn_reg_df,
            x="unbilled_loss_pct",
            y="overload_outage_hours",
            size="total_revenue_leakage_rs",
            color="region",
            symbol="selected",
            hover_name="feeder_name",
            hover_data={"unbilled_value_rs": ":,.0f", "unpaid_amount_rs": ":,.0f", "peak_loading_pct": ":.1f", "options": True},
            title=f"Multi-Dimensional Trouble Map ({sel_region}) — Size = Total Revenue Leakage (Rs)",
            labels={"unbilled_loss_pct": "Unbilled Energy Loss (%)", "overload_outage_hours": "Overload Outage Hours (hrs/yr)"},
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    with c2:
        fig_disp = px.box(
            dyn_df,
            x="region",
            y="unbilled_loss_pct",
            points="all",
            hover_name="feeder_name",
            color="region",
            title="Why Regional Averages Mislead: Intra-Regional Loss Dispersion",
            labels={"unbilled_loss_pct": "Unbilled Loss (%)"},
        )
        st.plotly_chart(fig_disp, use_container_width=True)

    st.subheader(f"Feeder Priority Table ({sel_region})")
    show_cols = [
        "feeder_id", "feeder_name", "region", "consumer_count", "unbilled_loss_pct",
        "collection_efficiency_pct", "peak_loading_pct", "overload_outage_hours",
        "composite_priority_score", "primary_trouble_profile", "selected", "options", "invest_cost_rs_m",
    ]
    st.dataframe(
        dyn_reg_df[show_cols].sort_values("composite_priority_score", ascending=False).round(2),
        use_container_width=True,
        hide_index=True,
    )

# ---------------------------------------------------------------------------
# TAB 2: Single Feeder Diagnostic
# ---------------------------------------------------------------------------
with tab2:
    target_name = sel_feeder if sel_feeder != "(Regional Overview)" else "Meadow Feeder"
    frow = dyn_df[dyn_df["feeder_name"] == target_name].iloc[0]
    fid = frow["feeder_id"]

    st.subheader(f"Feeder Diagnostic: {frow['feeder_name']} ({fid} — {frow['region']})")
    if frow["selected"]:
        st.success(f"**Selected for Investment:** {frow['options']} (Rs {frow['invest_cost_rs_m']:.0f}M) — {frow['citizen_explanation']}")
    else:
        st.warning(f"**Not Selected in Current Cap:** {frow['citizen_explanation']}")

    if frow["field_note_status"]:
        st.caption(f"📋 **Field / Quality Note:** {frow['field_note_status']}")

    f1, f2, f3, f4, f5 = st.columns(5)
    f1.metric("Unbilled Loss %", f"{frow['unbilled_loss_pct']:.1f}%", f"Expected: {frow['dyn_exp_loss_pct']:.1f}%")
    f2.metric("Collection Rate %", f"{frow['collection_efficiency_pct']:.1f}%", f"Expected: {frow['dyn_exp_coll_pct']:.1f}%")
    f3.metric("Peak Loading %", f"{frow['peak_loading_pct']:.1f}%", f"{frow['months_over_95_load']} mos ≥95%")
    f4.metric("Outage Hours", f"{frow['outage_hours']:.1f} h", f"Expected: {frow['dyn_exp_outage_hrs']:.1f} h")
    f5.metric("Priority Score", f"{frow['composite_priority_score']:.1f} / 100", f"{int(frow['consumer_count']):,} consumers")

    m_sub = monthly[monthly["feeder_id"] == fid].sort_values("month")
    mc1, mc2 = st.columns(2)
    with mc1:
        fig_m1 = go.Figure()
        fig_m1.add_trace(go.Bar(x=m_sub["month"], y=m_sub["supplied_kwh"] / 1000, name="Supplied (MWh)", marker_color="#1e3a8a"))
        fig_m1.add_trace(go.Bar(x=m_sub["month"], y=m_sub["billed_kwh"] / 1000, name="Billed (MWh)", marker_color="#10b981"))
        if not is_post and frow["region"] == "Rural":
            pass
        fig_m1.update_layout(barmode="group", title="Monthly Energy Supplied vs Billed (MWh)", yaxis_title="MWh")
        st.plotly_chart(fig_m1, use_container_width=True)
    with mc2:
        fig_m2 = go.Figure()
        fig_m2.add_trace(go.Scatter(x=m_sub["month"], y=m_sub["loading_pct"], mode="lines+markers", name="Peak Loading %", line=dict(color="#dc2626", width=3)))
        fig_m2.add_hline(y=100, line_dash="dash", line_color="black", annotation_text="100% Effective Capacity (PF 0.9)")
        fig_m2.add_trace(go.Bar(x=m_sub["month"], y=m_sub["overload_hours"], name="Overload Outage Hrs", yaxis="y2", marker_color="rgba(245, 158, 11, 0.55)"))
        fig_m2.update_layout(
            title="Monthly Loading % vs Overload Outages",
            yaxis=dict(title="Loading (%)"),
            yaxis2=dict(title="Overload Hours", overlaying="y", side="right"),
        )
        st.plotly_chart(fig_m2, use_container_width=True)

    # Relational tables: Tariff & Outage Cause breakdown
    rc1, rc2 = st.columns(2)
    with rc1:
        b_sub = billing[billing["feeder_name_clean"] == target_name].groupby("tariff_clean", as_index=False).agg(
            Billed_Rs=("amount_billed_rs", "sum"),
            Paid_Rs=("amount_paid_clean", "sum"),
        )
        b_sub["Collection_%"] = (b_sub["Paid_Rs"] / b_sub["Billed_Rs"] * 100).round(1)
        st.markdown("**Billing & Collection by Tariff Category**")
        st.dataframe(b_sub, use_container_width=True, hide_index=True)
    with rc2:
        o_sub = outages[outages["feeder_name_clean"] == target_name].groupby("cause_clean", as_index=False).agg(
            Events=("outage_id", "count"),
            Total_Hours=("dur_hr_clean", "sum"),
        ).sort_values("Total_Hours", ascending=False)
        st.markdown("**Outage Hours by Root Cause**")
        st.dataframe(o_sub.round(2), use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# TAB 3: Investment Plan & Scenarios
# ---------------------------------------------------------------------------
with tab3:
    st.subheader(f"Selected Portfolio Breakdown — {plan_name_key}")
    st.dataframe(active_plan.round(2), use_container_width=True, hide_index=True)

    st.subheader("Strategy Comparison Across All Evaluated Plans")
    plan_comp = scenarios.groupby("plan_name", as_index=False, sort=False).agg(
        Cost_Rs_M=("cost_rs_m", "sum"),
        Feeders=("feeder_id", "nunique"),
        Cash_Low_M=("cash_recovered_low_rs_m", "sum"),
        Cash_Mid_M=("cash_recovered_mid_rs_m", "sum"),
        Cash_High_M=("cash_recovered_high_rs_m", "sum"),
        Overload_Cut_Low_H=("overload_hrs_cut_low", "sum"),
        Overload_Cut_Mid_H=("overload_hrs_cut_mid", "sum"),
        Overload_Cut_High_H=("overload_hrs_cut_high", "sum"),
    )
    plan_comp["Payback_Mid_Yr"] = (plan_comp["Cost_Rs_M"] / plan_comp["Cash_Mid_M"]).round(2)
    st.dataframe(plan_comp.round(2), use_container_width=True, hide_index=True)

    fig_scen = px.bar(
        plan_comp,
        x="plan_name",
        y=["Cash_Low_M", "Cash_Mid_M", "Cash_High_M"],
        barmode="group",
        title="Annual Cash Recovery Uncertainty Range (Low / Mid / High) by Strategy",
        labels={"value": "Rs Million / Year", "plan_name": "Strategy"},
    )
    st.plotly_chart(fig_scen, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 4: Memo Revision & Data Audit
# ---------------------------------------------------------------------------
with tab4:
    st.subheader("Emergency Memo Impact: Before vs After Rural 1.14x Correction & Budget Cut")
    comp_r = feeders_pre[feeders_pre["region"] == "Rural"][["feeder_id", "feeder_name", "unbilled_loss_pct", "unbilled_value_rs"]].merge(
        feeders[feeders["region"] == "Rural"][["feeder_id", "unbilled_loss_pct", "unbilled_value_rs"]],
        on="feeder_id",
        suffixes=("_PreMemo", "_PostMemo"),
    )
    comp_r["Delta_Loss_pp"] = (comp_r["unbilled_loss_pct_PostMemo"] - comp_r["unbilled_loss_pct_PreMemo"]).round(2)
    comp_r["Delta_Unbilled_M"] = ((comp_r["unbilled_value_rs_PostMemo"] - comp_r["unbilled_value_rs_PreMemo"]) / 1e6).round(2)
    st.dataframe(comp_r.round(2), use_container_width=True, hide_index=True)

    st.subheader("Statistical Hypothesis Tests")
    st.dataframe(stats_df, use_container_width=True, hide_index=True)

    st.subheader("Traceable Data Audit Log (23 Rules)")
    st.dataframe(audit_df, use_container_width=True, hide_index=True)
