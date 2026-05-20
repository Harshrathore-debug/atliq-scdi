# pages/03_scenario_simulator.py — COMPLETE
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.data_engine import get_master_data
from modules.simulation  import run_scenario, compare_scenarios, PRESET_SCENARIOS, get_baseline_kpis
from modules.financials  import fmt_inr
from modules.ui_styles import inject_css, page_header, made_by_footer
from config import KPI_TARGETS

st.set_page_config(page_title="Scenario Simulator", page_icon="⚡", layout="wide")

inject_css()
page_header('⚡','Scenario Simulator','Model disruptions · KPI delta · financial impact · consulting recommendations',tag='WHAT-IF ENGINE · 3 PRESETS · A vs B',c1='#7C2D12',c2='#9A3412')

@st.cache_data
def load():
    return get_master_data()

df = load()

# ── PRESET SCENARIOS ──────────────────────────────────────────────────────────
st.subheader("Quick-load preset scenarios")
col1, col2, col3 = st.columns(3)
preset_icons = {"S1 — Festive demand surge (+30%)": "🛒",
                "S2 — Supplier delay (+7 days)":    "🚚",
                "S3 — Vadodara WH at capacity (90%)":"🏭"}

selected_preset = None
for col, (name, params) in zip([col1,col2,col3], PRESET_SCENARIOS.items()):
    with col:
        if st.button(f"{preset_icons[name]} {name}", use_container_width=True):
            selected_preset = params

st.divider()

# ── INPUT SLIDERS ─────────────────────────────────────────────────────────────
st.subheader("Custom scenario — adjust parameters")

if selected_preset:
    d_def  = selected_preset["demand_change_pct"]
    s_def  = selected_preset["supplier_delay_days"]
    c_def  = selected_preset["cost_change_pct"]
    w_def  = selected_preset["warehouse_util_pct"]
else:
    d_def, s_def, c_def, w_def = 0, 0, 0, 72

col1, col2, col3, col4 = st.columns(4)
demand_chg  = col1.slider("Demand change (%)",        -30, 100, d_def, step=5)
supplier_dly= col2.slider("Supplier delay (days)",      0,  14, s_def, step=1)
cost_chg    = col3.slider("Input cost change (%)",    -10,  50, c_def, step=5)
wh_util     = col4.slider("Warehouse utilisation (%)",  50, 100, w_def, step=5)

# ── RUN SIMULATION ────────────────────────────────────────────────────────────
result = run_scenario(df,
    demand_change_pct   = demand_chg,
    supplier_delay_days = supplier_dly,
    cost_change_pct     = cost_chg,
    warehouse_util_pct  = wh_util,
)
base  = result["before"]
after = result["after"]
delta = result["delta"]
fin   = result["financial"]

st.divider()
st.subheader("📊 KPI impact — before vs after")

# ── BEFORE / AFTER METRICS ────────────────────────────────────────────────────
kpi_cols = st.columns(5)
kpis = [
    ("OTIF%",           base["otif_pct"],          after["otif_pct"],          delta["otif_pct"],          False),
    ("OT%",             base["ot_pct"],             after["ot_pct"],            delta["ot_pct"],            False),
    ("IF%",             base["if_pct"],             after["if_pct"],            delta["if_pct"],            False),
    ("Delay rate %",    base["delay_rate_pct"],     after["delay_rate_pct"],    delta["delay_rate_pct"],    True),
    ("At-risk customers", base["at_risk_customers"],after["at_risk_customers"], delta["at_risk_customers"], True),
]
for col, (label, bv, av, dv, inv) in zip(kpi_cols, kpis):
    col.metric(label, f"{av}", delta=f"{dv:+.1f}",
               delta_color="inverse" if inv else "normal")

# ── BEFORE VS AFTER CHART ─────────────────────────────────────────────────────
fig = go.Figure()
kpi_labels = ["OTIF%","OT%","IF%"]
before_vals = [base["otif_pct"], base["ot_pct"], base["if_pct"]]
after_vals  = [after["otif_pct"],after["ot_pct"],after["if_pct"]]
targets     = [KPI_TARGETS["otif_pct"], KPI_TARGETS["ot_pct"], KPI_TARGETS["if_pct"]]

fig.add_bar(name="Before", x=kpi_labels, y=before_vals,
            marker_color="#0D9488",
            text=[f"{v}%" for v in before_vals], textposition="outside")
fig.add_bar(name="After",  x=kpi_labels, y=after_vals,
            marker_color=["#EF4444" if a<b else "#10B981"
                           for a,b in zip(after_vals, before_vals)],
            text=[f"{v}%" for v in after_vals], textposition="outside")
for t, label in zip(targets, kpi_labels):
    fig.add_hline(y=t, line_dash="dot", line_color="#64748B",
                  annotation_text=f"{label} target {t}%",
                  annotation_position="right")
fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        barmode="group", height=340,
                  margin=dict(t=20,b=20,l=0,r=80),
                  yaxis_range=[40,100],
                  legend=dict(orientation="h", y=1.12))
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── FINANCIAL IMPACT ──────────────────────────────────────────────────────────
st.subheader("💰 Financial impact")
c1,c2,c3,c4 = st.columns(4)
c1.metric("Revenue delta",     fmt_inr(abs(fin["revenue_delta_inr"])),
          delta=f"{'+' if fin['revenue_delta_inr']>=0 else '-'}{fmt_inr(abs(fin['revenue_delta_inr']))}",
          delta_color="normal" if fin["revenue_delta_inr"]>=0 else "inverse")
c2.metric("Stockout exposure", fmt_inr(after["stockout_loss_inr"]),
          delta=f"+{fmt_inr(fin['stockout_delta_inr'])}" if fin["stockout_delta_inr"]>0 else fmt_inr(fin["stockout_delta_inr"]),
          delta_color="inverse" if fin["stockout_delta_inr"]>0 else "normal")
c3.metric("Holding cost",      fmt_inr(after["holding_cost_inr"]),
          delta=f"+{fmt_inr(fin['holding_delta_inr'])}" if fin["holding_delta_inr"]>0 else fmt_inr(fin["holding_delta_inr"]),
          delta_color="inverse" if fin["holding_delta_inr"]>0 else "normal")
c4.metric("Net impact",        fmt_inr(abs(fin["net_impact_inr"])),
          delta="Positive" if fin["net_impact_inr"]>=0 else "Negative",
          delta_color="normal" if fin["net_impact_inr"]>=0 else "inverse")

st.divider()

# ── WAREHOUSE CAPACITY ────────────────────────────────────────────────────────
st.subheader("🏭 Warehouse capacity at scenario demand level")
cap = result["capacity"]
c1,c2,c3 = st.columns(3)
for col, (_, r) in zip([c1,c2,c3], cap.iterrows()):
    icon = "🔴" if r["status"]=="Critical" else("🟡" if r["status"]=="Warning" else "🟢")
    col.metric(f"{icon} {r['city']}",
               f"{r['utilisation_pct']}% utilised",
               delta=f"{r['headroom_units']:,} units headroom",
               delta_color="normal" if r["status"]=="OK" else "inverse")

st.divider()

# ── RECOMMENDATIONS ───────────────────────────────────────────────────────────
st.subheader("📋 System recommendations")
for i, rec in enumerate(result["recommendations"], 1):
    if any(w in rec.lower() for w in ["surge","drop","breach","delay","increase"]):
        st.warning(f"**Action {i}:** {rec}")
    else:
        st.success(f"**{rec}")

st.divider()

# ── SCENARIO A vs B COMPARISON ────────────────────────────────────────────────
st.subheader("🔀 Scenario A vs B comparison")
st.markdown("*Compare two scenarios side by side*")

col1, col2 = st.columns(2)
with col1:
    st.markdown("**Scenario A**")
    a_demand  = st.slider("A: Demand change (%)",     -30, 100,  0, key="a1")
    a_delay   = st.slider("A: Supplier delay (days)",   0,  14,  0, key="a2")
    a_wh      = st.slider("A: WH utilisation (%)",     50, 100, 72, key="a3")
with col2:
    st.markdown("**Scenario B**")
    b_demand  = st.slider("B: Demand change (%)",     -30, 100, 30, key="b1")
    b_delay   = st.slider("B: Supplier delay (days)",   0,  14,  7, key="b2")
    b_wh      = st.slider("B: WH utilisation (%)",     50, 100, 72, key="b3")

if st.button("▶ Compare scenarios", use_container_width=True):
    sc_a = {"demand_change_pct":a_demand,"supplier_delay_days":a_delay,
            "cost_change_pct":0,"warehouse_util_pct":a_wh}
    sc_b = {"demand_change_pct":b_demand,"supplier_delay_days":b_delay,
            "cost_change_pct":0,"warehouse_util_pct":b_wh}
    comp = compare_scenarios(df, sc_a, sc_b)

    fig = go.Figure()
    fig.add_bar(name="Baseline",   x=comp["KPI"], y=comp["Baseline"],
                marker_color="#94A3B8")
    fig.add_bar(name="Scenario A", x=comp["KPI"], y=comp["Scenario A"],
                marker_color="#0D9488")
    fig.add_bar(name="Scenario B", x=comp["KPI"], y=comp["Scenario B"],
                marker_color="#F59E0B")
    fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        barmode="group", height=320,
                      margin=dict(t=20,b=20,l=0,r=0),
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(comp, use_container_width=True)

made_by_footer()