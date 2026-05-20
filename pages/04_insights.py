# pages/04_insights.py — Phase 4 + 5 COMPLETE
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.data_engine  import get_master_data
from modules.analytics    import (get_otif_by_city, get_otif_by_customer,
                                   get_otif_by_product, get_delay_patterns,
                                   get_cost_breakdown, get_monthly_trend)
from modules.forecasting  import (build_demand_forecast, calculate_reorder_points,
                                   check_capacity)
from modules.financials    import fmt_inr
from modules.ui_styles import inject_css, page_header, made_by_footer
from config import KPI_TARGETS

st.set_page_config(page_title="Insights", page_icon="💡", layout="wide")

inject_css()
page_header('💡','Consulting Insights','Root causes · forecast · cost breakdown · delay patterns · 7 insight modules',tag='57K ROWS · PROPHET FORECAST · REAL DATA',c1='#064E3B',c2='#065F46')

@st.cache_data
def load():
    return get_master_data()

@st.cache_data
def load_forecast():
    df = load()
    return build_demand_forecast(df, periods=90)

@st.cache_data
def load_reorder():
    return calculate_reorder_points(load())

@st.cache_data
def load_capacity():
    return check_capacity(load())

df = load()


tabs = st.tabs(["🏙️ City & Customer", "📦 Product & SKU",
                "⏱️ Delays & Cost", "📈 Forecast & Planning"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1: CITY & CUSTOMER
# ══════════════════════════════════════════════════════════════════════════════
with tabs[0]:
    st.subheader("OTIF performance by city")
    city_r = get_otif_by_city(df)
    city_d = city_r["data"]

    col1, col2 = st.columns([1.4, 1])
    with col1:
        fig = go.Figure()
        colors = ["#EF4444" if g < 0 else "#10B981" for g in city_d["otif_gap"]]
        fig.add_bar(x=city_d["city"], y=city_d["otif_pct"],
                    name="OTIF%", marker_color=colors,
                    text=city_d["otif_pct"].astype(str)+"%", textposition="outside")
        fig.add_bar(x=city_d["city"], y=city_d["ot_pct"],  name="OT%",
                    marker_color="#93C5FD")
        fig.add_bar(x=city_d["city"], y=city_d["if_pct"],  name="IF%",
                    marker_color="#6EE7B7")
        fig.add_hline(y=KPI_TARGETS["otif_pct"], line_dash="dash",
                      line_color="#0D9488",
                      annotation_text=f"OTIF target {KPI_TARGETS['otif_pct']}%")
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        barmode="group", height=320,
                          margin=dict(t=20,b=10,l=0,r=0),
                          legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.info(city_r["insight"])
        for _, r in city_d.iterrows():
            icon = "🔴" if r["otif_gap"]<-5 else("🟡" if r["otif_gap"]<0 else "🟢")
            st.markdown(f"{icon} **{r['city']}**  OTIF={r['otif_pct']}%  "
                        f"Gap={r['otif_gap']:+.1f}pp  Delay={r['delay_rate']}%")

    st.divider()
    st.subheader("Customer-level OTIF — churn risk ranking")
    cust_r = get_otif_by_customer(df)
    cust_d = cust_r["data"]

    col1, col2 = st.columns([1.5, 1])
    with col1:
        top20  = cust_d.head(20)
        fig = px.bar(top20, x="otif_pct", y="customer_name", orientation="h",
                     color="otif_pct",
                     color_continuous_scale=["#EF4444","#F59E0B","#10B981"],
                     range_color=[25,80], range_x=[0,100], height=420,
                     labels={"otif_pct":"OTIF%","customer_name":""})
        fig.add_vline(x=KPI_TARGETS["otif_pct"], line_dash="dash",
                      line_color="#0D9488", annotation_text="Target")
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=10,b=10,l=0,r=0),
                          coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.info(cust_r["insight"])
        st.markdown("**Top 5 churn-risk customers:**")
        for _, r in cust_r["worst5"].iterrows():
            st.markdown(f"🔴 **{r['customer_name']}** ({r['city']})  "
                        f"OTIF={r['otif_pct']}%  Risk={r['risk_score']:.2f}")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2: PRODUCT & SKU
# ══════════════════════════════════════════════════════════════════════════════
with tabs[1]:
    st.subheader("Product-level IF% — stockout risk by SKU")
    prod_r = get_otif_by_product(df)
    prod_d = prod_r["data"]

    col1, col2 = st.columns([1.5, 1])
    with col1:
        fig = px.bar(prod_d.sort_values("if_pct"),
                     x="if_pct", y="product_name", orientation="h",
                     color="division",
                     color_discrete_map={"Dairy":"#F59E0B",
                                         "Beverages":"#3B82F6","Food":"#10B981"},
                     height=420, labels={"if_pct":"IF%","product_name":""})
        fig.add_vline(x=KPI_TARGETS["if_pct"], line_dash="dash",
                      line_color="#EF4444",
                      annotation_text=f"IF target {KPI_TARGETS['if_pct']}%")
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=10,b=10,l=0,r=0))
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.info(prod_r["insight"])
        st.markdown("**Worst 5 SKUs by IF%:**")
        for _, r in prod_r["worst5"].iterrows():
            st.markdown(f"🔴 **{r['product_name']}** [{r['division']}]  "
                        f"IF={r['if_pct']}%  Lines={r['lines']:,}")

    st.divider()
    st.subheader("📦 Reorder point analysis — per SKU")
    rp = load_reorder()

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("SKUs needing reorder", int(rp["action_needed"].sum()))
    c2.metric("Avg lead time",        f"{rp['lead_time_days'].iloc[0]} days")
    c3.metric("Avg safety stock",     f"{rp['safety_stock'].mean():,.0f} units")
    c4.metric("Lowest days-to-SO",    f"{rp['days_to_stockout'].min():.0f} days")

    st.dataframe(
        rp[["product_name","division","if_pct","avg_daily_demand",
            "reorder_point","safety_stock","days_to_stockout","action_needed"]]
          .rename(columns={
              "product_name":"SKU","division":"Division","if_pct":"IF%",
              "avg_daily_demand":"Avg Daily Demand","reorder_point":"Reorder Point",
              "safety_stock":"Safety Stock","days_to_stockout":"Days to SO",
              "action_needed":"Action Needed"})
          .style.map(lambda v: "background-color:#FEF2F2" if v is True else "",
                          subset=["Action Needed"])
          .format({"IF%":"{:.1f}","Days to SO":"{:.0f}",
                   "Avg Daily Demand":"{:,.0f}","Reorder Point":"{:,.0f}",
                   "Safety Stock":"{:,.0f}"}),
        use_container_width=True, height=380
    )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3: DELAYS & COST
# ══════════════════════════════════════════════════════════════════════════════
with tabs[2]:
    st.subheader("Delay patterns — when and where")
    delay_r = get_delay_patterns(df)

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(delay_r["by_day"], x="day_of_week", y="delay_rate",
                     color="delay_rate",
                     color_continuous_scale=["#10B981","#EF4444"],
                     title="Delay rate by weekday (%)", height=300,
                     labels={"delay_rate":"Delay %","day_of_week":""})
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=40,b=10,l=0,r=0),
                          coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(delay_r["by_city"], x="city",
                     y=["delay_rate","avg_delay_days"],
                     barmode="group",
                     title="Delay rate & avg delay days by city",
                     height=300,
                     labels={"value":"","city":"","variable":"Metric"})
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=40,b=10,l=0,r=0))
        st.plotly_chart(fig, use_container_width=True)

    st.info(delay_r["insight"])
    st.divider()

    st.subheader("Financial exposure")
    cost_r = get_cost_breakdown(df)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total revenue",       fmt_inr(cost_r["revenue_inr"]))
    c2.metric("Stockout loss (est)", fmt_inr(cost_r["stockout_inr"]),
              delta="Revenue at risk", delta_color="inverse")
    c3.metric("Holding cost (est)",  fmt_inr(cost_r["holding_inr"]),
              delta_color="inverse")
    c4.metric("Undelivered units",   f"{cost_r['undelivered_qty']:,}",
              delta_color="inverse")

    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(cost_r["by_division"], x="division",
                     y=["holding","stockout"], barmode="group",
                     title="Cost exposure by division (₹)",
                     color_discrete_sequence=["#F59E0B","#EF4444"],
                     height=280)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=40,b=10,l=0,r=0))
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(cost_r["by_city"], x="city",
                     y=["holding","stockout"], barmode="group",
                     title="Cost exposure by city (₹)",
                     color_discrete_sequence=["#F59E0B","#EF4444"],
                     height=280)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=40,b=10,l=0,r=0))
        st.plotly_chart(fig, use_container_width=True)
    st.info(cost_r["insight"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4: FORECAST & PLANNING
# ══════════════════════════════════════════════════════════════════════════════
with tabs[3]:
    st.subheader("📈 Prophet demand forecast — next 90 days")

    product_options = ["All products"] + df["product_name"].unique().tolist()
    city_options    = ["All cities"]   + df["city"].unique().tolist()

    col1, col2, col3 = st.columns(3)
    sel_prod = col1.selectbox("Filter by product", product_options)
    sel_city = col2.selectbox("Filter by city",    city_options)
    periods  = col3.slider("Forecast horizon (days)", 30, 180, 90, step=30)

    pid  = None if sel_prod == "All products" else (
        df[df["product_name"]==sel_prod]["product_id"].iloc[0])
    city = None if sel_city == "All cities" else sel_city

    with st.spinner("Running Prophet model..."):
        try:
            fc = build_demand_forecast(df, periods=periods,
                                       product_id=pid, city=city)
        except ImportError:
            st.error("Prophet not installed yet. Run: pip install prophet")
            st.stop()
        except Exception as e:
            st.error(f"Forecast error: {e}")
            st.stop()

    if "forecast" in fc and len(fc["forecast"]) > 0:
        forecast_df = fc["forecast"]
        actuals_df  = fc["actuals"]

        fig = go.Figure()
        # Actuals
        fig.add_scatter(x=actuals_df["ds"], y=actuals_df["y"],
                        mode="lines", name="Actual demand",
                        line=dict(color="#0D9488", width=2))
        # Forecast
        fc_only = forecast_df[forecast_df["is_forecast"]]
        fig.add_scatter(x=fc_only["ds"], y=fc_only["yhat"],
                        mode="lines", name="Forecast",
                        line=dict(color="#F59E0B", width=2, dash="dash"))
        # Confidence band
        fig.add_scatter(x=fc_only["ds"].tolist() + fc_only["ds"].tolist()[::-1],
                        y=fc_only["yhat_upper"].tolist() + fc_only["yhat_lower"].tolist()[::-1],
                        fill="toself", fillcolor="rgba(245,158,11,0.12)",
                        line=dict(color="rgba(0,0,0,0)"),
                        name="Confidence interval")
        # Forecast start annotation (add_vline has Timestamp issues in Plotly+Python3.13)
        split = actuals_df["ds"].max()
        fig.add_annotation(
            x=fc_only["ds"].iloc[0], y=1.05, yref="paper",
            text="Forecast →", showarrow=False,
            font=dict(size=10, color="#64748B"), xanchor="left"
        )

        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        height=380, margin=dict(t=20,b=20,l=0,r=0),
                          legend=dict(orientation="h", y=1.12),
                          xaxis_title="Date", yaxis_title="Units ordered")
        st.plotly_chart(fig, use_container_width=True)

        col1,col2,col3,col4 = st.columns(4)
        col1.metric("Historical avg/day", f"{fc['hist_avg']:,.0f}")
        col2.metric("Forecast avg/day",   f"{fc['forecast_avg']:,.0f}",
                    delta=f"{fc['pct_change']:+.1f}%")
        col3.metric("Peak demand",        f"{fc['peak_val']:,.0f} units")
        col4.metric("Peak date",          fc["peak_date"])
        st.info(fc["insight"])

    st.divider()
    st.subheader("🏭 Warehouse capacity check")
    surge = st.slider("Simulate demand surge (%)", 0, 100, 0, step=5)
    cap_d = check_capacity(df, demand_surge_pct=surge)

    col1,col2,col3 = st.columns(3)
    for col, (_, r) in zip([col1,col2,col3], cap_d.iterrows()):
        icon = "🔴" if r["status"]=="Critical" else("🟡" if r["status"]=="Warning" else "🟢")
        col.metric(
            f"{icon} {r['city']}",
            f"{r['utilisation_pct']}% utilised",
            delta=f"{r['headroom_units']:,} units headroom",
            delta_color="normal" if r["status"]=="OK" else "inverse"
        )

    fig = px.bar(cap_d, x="city",
                 y=["avg_daily_demand","surge_demand","capacity"],
                 barmode="group", height=300,
                 color_discrete_sequence=["#0D9488","#F59E0B","#94A3B8"],
                 labels={"value":"Units/day","city":"","variable":""},
                 title=f"Demand vs capacity (surge={surge}%)")
    fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', font=dict(family='Inter, sans-serif'),
        margin=dict(t=40,b=10,l=0,r=0))
    st.plotly_chart(fig, use_container_width=True)

made_by_footer()
