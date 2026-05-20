import streamlit as st
import plotly.express as px
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.ui_styles import inject_css, page_header, made_by_footer
from modules.data_engine import get_master_data
from modules.decisions import run_all_rules, get_decision_log, get_decision_summary
from modules.financials import fmt_inr

st.set_page_config(page_title="Executive View", page_icon="🎯", layout="wide")
inject_css()

@st.cache_data
def load():
    return get_master_data()

@st.cache_data
def load_decisions():
    return run_all_rules(load(), demand_surge_pct=0)

df        = load()
decisions = load_decisions()
summary   = get_decision_summary(decisions)

page_header("🎯","Executive View","28 live recommendations · ₹2.8Cr revenue at risk · full audit trail",
            tag="DECISION ENGINE · 4 RULES", c1="#1C1917", c2="#292524")

c1,c2,c3,c4,c5 = st.columns(5)
c1.metric("Total actions",   summary["total"])
c2.metric("Critical",        summary["critical"],  delta_color="inverse")
c3.metric("Warning",         summary["warning"],   delta_color="inverse")
c4.metric("Revenue at risk", fmt_inr(summary["total_revenue_at_risk"]), delta_color="inverse")
c5.metric("Cost to act",     fmt_inr(summary["total_cost_impact"]))

st.divider()
st.subheader("📋 Active recommendations")
sev_filter  = st.radio("Filter", ["All","Critical","Warning"], horizontal=True)
rule_filter = st.multiselect("Rule", decisions["rule"].unique().tolist(),
                              default=decisions["rule"].unique().tolist())

filtered = decisions.copy()
if sev_filter != "All":
    filtered = filtered[filtered["severity"]==sev_filter.lower()]
if rule_filter:
    filtered = filtered[filtered["rule"].isin(rule_filter)]

st.caption(f"Showing {len(filtered)} of {len(decisions)} recommendations")

for _, r in filtered.iterrows():
    with st.expander(
        f"{'🔴' if r['severity']=='critical' else '🟡'} [{r['rule']}] {r['entity']} — {r['action']} | Rev risk: {fmt_inr(r['revenue_at_risk_inr'])}",
        expanded=(r["severity"]=="critical")
    ):
        c1,c2,c3 = st.columns(3)
        c1.metric("Severity",        r["severity"].upper())
        c2.metric("Revenue at risk", fmt_inr(r["revenue_at_risk_inr"]))
        c3.metric("Cost to act",     fmt_inr(r["cost_impact_inr"]))
        st.markdown(f"**Metric:** {r['metric']}")
        st.markdown("---")
        st.markdown(f"**{r['recommendation']}**")

st.divider()
st.subheader("📊 Decision breakdown")
col1, col2 = st.columns(2)
with col1:
    rule_counts = decisions.groupby(["rule","severity"]).size().reset_index(name="count")
    fig = px.bar(rule_counts, x="rule", y="count", color="severity",
                 color_discrete_map={"critical":"#EF4444","warning":"#F59E0B"},
                 title="Recommendations by rule", height=280)
    fig.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                      font=dict(family="Inter", color="#0F172A"),
                      margin=dict(t=40,b=10,l=0,r=0))
    st.plotly_chart(fig, use_container_width=True)
with col2:
    rev = decisions.groupby("rule")["revenue_at_risk_inr"].sum().reset_index().sort_values("revenue_at_risk_inr", ascending=False)
    fig = px.bar(rev, x="revenue_at_risk_inr", y="rule", orientation="h",
                 color="revenue_at_risk_inr", color_continuous_scale=["#F59E0B","#EF4444"],
                 title="Revenue at risk by rule (₹)", height=280)
    fig.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                      font=dict(family="Inter", color="#0F172A"),
                      coloraxis_showscale=False, margin=dict(t=40,b=10,l=0,r=0))
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("📝 Decision log")
log = get_decision_log()
if len(log) > 0:
    c1,c2,c3 = st.columns(3)
    c1.metric("Total logged",    len(log))
    c2.metric("Unique rules",    log["rule"].nunique())
    c3.metric("Total rev risk",  fmt_inr(log["revenue_at_risk_inr"].sum()))
    display_log = log[["timestamp","rule","severity","entity","action","metric",
                        "revenue_at_risk_inr","cost_impact_inr"]].copy()
    display_log.columns = ["Time","Rule","Severity","Entity","Action","Metric","Rev Risk ₹","Cost ₹"]
    st.dataframe(display_log.style.format({"Rev Risk ₹":"{:,.0f}","Cost ₹":"{:,.0f}"}),
                 use_container_width=True, height=300)
    st.download_button("⬇️ Download decision log", data=log.to_csv(index=False),
                       file_name="atliq_decision_log.csv", mime="text/csv")

made_by_footer()