import streamlit as st
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.ui_styles import inject_css, page_header, made_by_footer
from modules.data_engine import get_master_data, get_summary_stats
from modules.analytics import get_otif_by_city, get_monthly_trend, get_otif_by_customer, get_executive_findings
from modules.financials import fmt_inr
from config import KPI_TARGETS

st.set_page_config(page_title="Dashboard", page_icon="📊", layout="wide")
inject_css()

# Chart colors — WHITE background, DARK text so everything is visible
CBGD = "#FFFFFF"
CGRD = "#E2E8F0"
CTXT = "#0F172A"

@st.cache_data
def load(): return get_master_data()
df    = load()
stats = get_summary_stats(df)

page_header("📊","Supply Chain Dashboard",
            f"AtliQ Mart · {stats.get('date_range','—')} · {stats['total_order_lines']:,} order lines",
            tag="LIVE MONITORING")

c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric("OTIF%",   f"{stats['overall_otif_pct']}%",  delta=f"{stats['overall_otif_pct']-KPI_TARGETS['otif_pct']:+.1f}pp vs target")
c2.metric("OT%",     f"{stats['overall_ot_pct']}%",    delta=f"{stats['overall_ot_pct']-KPI_TARGETS['ot_pct']:+.1f}pp")
c3.metric("IF%",     f"{stats['overall_if_pct']}%",    delta=f"{stats['overall_if_pct']-KPI_TARGETS['if_pct']:+.1f}pp")
c4.metric("At-risk", f"{stats['at_risk_customers']} / 35", delta_color="inverse")
c5.metric("Revenue", fmt_inr(stats['total_revenue_inr']))
c6.metric("Stockout loss", fmt_inr(stats['total_stockout_loss']), delta_color="inverse")

st.divider()

col1, col2 = st.columns(2)

with col1:
    city_d = get_otif_by_city(df)["data"]
    colors = ["#EF4444" if g < 0 else "#10B981" for g in city_d["otif_gap"]]
    fig = go.Figure()
    fig.add_bar(x=city_d["city"], y=city_d["otif_pct"], marker_color=colors, name="OTIF%",
                text=city_d["otif_pct"].astype(str)+"%", textposition="outside",
                textfont=dict(color="#0F172A"))
    fig.add_bar(x=city_d["city"], y=city_d["ot_pct"],  marker_color="#93C5FD", name="OT%")
    fig.add_bar(x=city_d["city"], y=city_d["if_pct"],  marker_color="#6EE7B7", name="IF%")
    fig.add_hline(y=KPI_TARGETS["otif_pct"], line_dash="dash", line_color="#0D9488",
                  annotation_text=f"Target {KPI_TARGETS['otif_pct']}%",
                  annotation_font_color="#0D9488")
    fig.update_layout(
        barmode="group", height=340,
        title=dict(text="OTIF% by city vs target", font=dict(color="#0F172A", size=14)),
        plot_bgcolor=CBGD, paper_bgcolor=CBGD,
        font=dict(family="Inter", color="#0F172A", size=12),
        yaxis=dict(range=[55,80], gridcolor="#E2E8F0", color="#0F172A", linecolor="#E2E8F0"),
        xaxis=dict(color="#0F172A", linecolor="#E2E8F0"),
        legend=dict(font=dict(color="#0F172A")),
        showlegend=True,
        margin=dict(t=50,b=20,l=20,r=100)
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    trend_d = get_monthly_trend(df)["data"]
    fig = go.Figure()
    fig.add_scatter(x=trend_d["mmm_yy"], y=trend_d["otif_pct"], mode="lines+markers",
                    name="OTIF%", line=dict(color="#0D9488", width=3),
                    marker=dict(size=8, color="#0D9488"),
                    fill="tozeroy", fillcolor="rgba(13,148,136,0.08)")
    fig.add_scatter(x=trend_d["mmm_yy"], y=trend_d["ot_pct"], mode="lines+markers",
                    name="OT%", line=dict(color="#3B82F6", width=2, dash="dot"),
                    marker=dict(size=6))
    fig.add_scatter(x=trend_d["mmm_yy"], y=trend_d["if_pct"], mode="lines+markers",
                    name="IF%", line=dict(color="#F59E0B", width=2, dash="dot"),
                    marker=dict(size=6))
    fig.add_hline(y=KPI_TARGETS["otif_pct"], line_dash="dash", line_color="#EF4444",
                  annotation_text="OTIF target", annotation_font_color="#EF4444")
    fig.update_layout(
        height=340,
        title=dict(text="KPI trend over time", font=dict(color="#0F172A", size=14)),
        plot_bgcolor=CBGD, paper_bgcolor=CBGD,
        font=dict(family="Inter", color="#0F172A", size=12),
        yaxis=dict(range=[55,80], gridcolor="#E2E8F0", color="#0F172A", linecolor="#E2E8F0"),
        xaxis=dict(color="#0F172A", linecolor="#E2E8F0"),
        legend=dict(orientation="h", y=1.15, font=dict(color="#0F172A")),
        margin=dict(t=50,b=20,l=20,r=20)
    )
    st.plotly_chart(fig, use_container_width=True)

st.divider()

col1, col2 = st.columns([1.3, 1])
with col1:
    st.markdown("<p style='color:#E2E8F0;font-weight:700;margin-bottom:0.5rem;'>🔥 Customer risk — bottom 10 by OTIF%</p>", unsafe_allow_html=True)
    cust_d = get_otif_by_customer(df)["data"].head(10)
    display = cust_d[["customer_name","city","otif_pct","ot_pct","if_pct","otif_gap","risk_score"]].copy()
    display.columns = ["Customer","City","OTIF%","OT%","IF%","Gap pp","Risk"]
    st.dataframe(
        display.style
               .background_gradient(subset=["OTIF%"], cmap="RdYlGn", vmin=25, vmax=80)
               .background_gradient(subset=["Risk"],  cmap="RdYlGn_r", vmin=0, vmax=0.6)
               .format({"OTIF%":"{:.1f}","OT%":"{:.1f}","IF%":"{:.1f}",
                        "Gap pp":"{:+.1f}","Risk":"{:.3f}"}),
        use_container_width=True, height=340
    )

with col2:
    st.markdown("<p style='color:#E2E8F0;font-weight:700;margin-bottom:0.5rem;'>⚠️ Executive alerts</p>", unsafe_allow_html=True)
    findings = get_executive_findings(df)
    for f in findings:
        if f["severity"] == "critical":
            st.error(f"🔴 **{f['title']}**\n\n{f['metric']}\n\n*{f['action']}*")
        elif f["severity"] == "warning":
            st.warning(f"🟡 **{f['title']}**\n\n{f['metric']}\n\n*{f['action']}*")
        else:
            st.info(f"🔵 **{f['title']}**\n\n{f['metric']}\n\n*{f['action']}*")

st.divider()
made_by_footer()
st.caption(f"AtliQ Mart SCDI · Real Kaggle Dataset · {stats['date_range']}")