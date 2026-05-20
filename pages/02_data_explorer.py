import streamlit as st
import plotly.express as px
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from modules.ui_styles import inject_css, page_header, made_by_footer
from modules.data_engine import get_master_data
from modules.financials import fmt_inr
from config import KPI_TARGETS

st.set_page_config(page_title="Data Explorer", page_icon="🔍", layout="wide")
inject_css()

@st.cache_data
def load():
    return get_master_data()

df = load()

page_header("🔍","Data Explorer","Filter 57,096 real order lines · customer · city · product · OTIF",
            tag="REAL DATA · 35 CUSTOMERS · 18 SKUs", c1="#1E1B4B", c2="#312E81")

st.subheader("Filters")
c1,c2,c3,c4 = st.columns(4)
city_opts = ["All"] + sorted(df["city"].dropna().unique().tolist())
div_opts  = ["All"] + sorted(df["division"].dropna().unique().tolist())
cust_opts = ["All"] + sorted(df["customer_name"].dropna().unique().tolist())
otif_opts = ["All","On-time In-full","Not OTIF"]

sel_city = c1.selectbox("City",     city_opts)
sel_div  = c2.selectbox("Division", div_opts)
sel_otif = c3.selectbox("OTIF",     otif_opts)
sel_cust = c4.selectbox("Customer", cust_opts)

filt = df.copy()
if sel_city != "All": filt = filt[filt["city"]==sel_city]
if sel_div  != "All": filt = filt[filt["division"]==sel_div]
if sel_cust != "All": filt = filt[filt["customer_name"]==sel_cust]
if sel_otif == "On-time In-full": filt = filt[filt["otif"]==1]
if sel_otif == "Not OTIF":        filt = filt[filt["otif"]==0]

st.divider()
c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric("Rows",    f"{len(filt):,}")
c2.metric("Orders",  f"{filt['order_id'].nunique():,}")
c3.metric("OTIF%",   f"{filt['otif'].mean()*100:.1f}%", delta=f"{filt['otif'].mean()*100-KPI_TARGETS['otif_pct']:+.1f}pp")
c4.metric("OT%",     f"{filt['on_time'].mean()*100:.1f}%")
c5.metric("IF%",     f"{filt['in_full'].mean()*100:.1f}%")
c6.metric("Revenue", fmt_inr(filt["revenue_inr"].sum()))

st.divider()
col1, col2 = st.columns(2)
with col1:
    prod_otif = (filt.groupby("product_name")["otif"].mean()*100).round(1).reset_index()
    prod_otif.columns = ["Product","OTIF%"]
    fig = px.bar(prod_otif.sort_values("OTIF%"), x="OTIF%", y="Product", orientation="h",
                 height=350, color="OTIF%", color_continuous_scale=["#EF4444","#F59E0B","#10B981"],
                 range_color=[50,85], title="OTIF% by product")
    fig.add_vline(x=KPI_TARGETS["otif_pct"], line_dash="dash", line_color="#0D9488")
    fig.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                      font=dict(family="Inter", color="#0F172A"),
                      coloraxis_showscale=False, margin=dict(t=40,b=10,l=0,r=0))
    st.plotly_chart(fig, use_container_width=True)

with col2:
    if "month_name" in filt.columns:
        trend = (filt.groupby(["month_num","mmm_yy"])["otif"].mean()*100).round(1).reset_index()
        trend.columns = ["month_num","Month","OTIF%"]
        trend = trend.sort_values("month_num")
        fig = px.line(trend, x="Month", y="OTIF%", markers=True, title="OTIF% trend",
                      height=350, color_discrete_sequence=["#0D9488"])
        fig.add_hline(y=KPI_TARGETS["otif_pct"], line_dash="dash", line_color="#EF4444")
        fig.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                          font=dict(family="Inter", color="#0F172A"),
                          yaxis_range=[50,85], margin=dict(t=40,b=10,l=0,r=0))
        st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Order-line data")
show_cols = [c for c in ["order_id","order_date","customer_name","city","product_name",
             "division","qty_ordered","qty_delivered","in_full","on_time","otif",
             "delay_days","volume_fill_rate","revenue_inr"] if c in filt.columns]
st.dataframe(
    filt[show_cols].head(500)
        .style.format({"volume_fill_rate":"{:.2f}","revenue_inr":"{:,.0f}","delay_days":"{:.0f}"}),
    use_container_width=True, height=360
)
st.caption(f"Showing first 500 of {len(filt):,} filtered rows")
csv = filt[show_cols].to_csv(index=False)
st.download_button("⬇️ Download CSV", data=csv, file_name="atliq_filtered.csv", mime="text/csv")

made_by_footer()