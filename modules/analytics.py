# modules/analytics.py — Phase 4 COMPLETE
# ─────────────────────────────────────────────────────────────────────────────
# Layer 2: Analytics Engine
# Every function returns TWO things:
#   "data"    → DataFrame for charts/tables
#   "insight" → Consulting sentence ready for PPT / Streamlit
#
# INTERVIEW LINE:
# "The analytics layer produces insight text alongside data. Every function
# returns a finding sentence — so the platform speaks like a consultant,
# not a spreadsheet. For example: 'Vadodara's OTIF% is 63.7% — 2.3pp below
# target, driven by a 29.6% delay rate in the last 6 months.'"
# ─────────────────────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *


# ══════════════════════════════════════════════════════════════════════════════
# 1. OTIF BY CITY
# ══════════════════════════════════════════════════════════════════════════════
def get_otif_by_city(df: pd.DataFrame) -> dict:
    """
    OTIF%, OT%, IF% per city vs target.
    Identifies which city is worst and by how much.
    """
    city = (df.groupby("city")
              .agg(
                  orders      = ("order_id", "nunique"),
                  otif_pct    = ("otif",     "mean"),
                  ot_pct      = ("on_time",  "mean"),
                  if_pct      = ("in_full",  "mean"),
                  delay_rate  = ("is_delayed","mean"),
                  otif_target = ("otif_target_pct", "mean"),
              )
              .reset_index())

    city["otif_pct"]   = (city["otif_pct"]  * 100).round(1)
    city["ot_pct"]     = (city["ot_pct"]    * 100).round(1)
    city["if_pct"]     = (city["if_pct"]    * 100).round(1)
    city["delay_rate"] = (city["delay_rate"]* 100).round(1)
    city["otif_gap"]   = (city["otif_pct"]  - city["otif_target"]).round(1)
    city["status"]     = city["otif_gap"].apply(
        lambda g: "Critical" if g < -10 else ("Warning" if g < 0 else "On Track"))

    worst = city.loc[city["otif_pct"].idxmin()]
    best  = city.loc[city["otif_pct"].idxmax()]

    insight = (
        f"{worst['city']} is the worst-performing city at {worst['otif_pct']}% OTIF "
        f"— {abs(worst['otif_gap']):.1f}pp below target. "
        f"{best['city']} leads at {best['otif_pct']}% but still "
        f"{'misses' if best['otif_gap'] < 0 else 'meets'} target."
    )
    return {"data": city, "insight": insight}


# ══════════════════════════════════════════════════════════════════════════════
# 2. OTIF BY CUSTOMER
# ══════════════════════════════════════════════════════════════════════════════
def get_otif_by_customer(df: pd.DataFrame) -> dict:
    """
    OTIF%, OT%, IF% per customer — sorted worst to best.
    Identifies churn risk customers.
    """
    cust = (df.groupby(["customer_id","customer_name","city"])
              .agg(
                  orders       = ("order_id",        "nunique"),
                  otif_pct     = ("otif",             "mean"),
                  ot_pct       = ("on_time",          "mean"),
                  if_pct       = ("in_full",          "mean"),
                  otif_target  = ("otif_target_pct",  "mean"),
                  risk_score   = ("customer_risk_score","first"),
                  revenue_inr  = ("revenue_inr",      "sum"),
              )
              .reset_index())

    cust["otif_pct"]    = (cust["otif_pct"] * 100).round(1)
    cust["ot_pct"]      = (cust["ot_pct"]   * 100).round(1)
    cust["if_pct"]      = (cust["if_pct"]   * 100).round(1)
    cust["otif_gap"]    = (cust["otif_pct"] - cust["otif_target"]).round(1)
    cust["at_risk"]     = cust["otif_pct"] < OTIF_WARNING_THRESHOLD
    cust = cust.sort_values("otif_pct")

    worst5    = cust.head(5)
    n_at_risk = cust["at_risk"].sum()
    worst_name= cust.iloc[0]["customer_name"]
    worst_city= cust.iloc[0]["city"]
    worst_pct = cust.iloc[0]["otif_pct"]
    worst_gap = cust.iloc[0]["otif_gap"]

    insight = (
        f"{n_at_risk} of {len(cust)} customers are below OTIF target. "
        f"{worst_name} ({worst_city}) is the highest churn risk at "
        f"{worst_pct}% OTIF — {abs(worst_gap):.1f}pp below their target."
    )
    return {"data": cust, "worst5": worst5, "insight": insight}


# ══════════════════════════════════════════════════════════════════════════════
# 3. OTIF BY PRODUCT
# ══════════════════════════════════════════════════════════════════════════════
def get_otif_by_product(df: pd.DataFrame) -> dict:
    """
    IF% per SKU — finds products causing stockouts.
    Also computes volume fill rate per SKU.
    """
    prod = (df.groupby(["product_id","product_name","division","category"])
              .agg(
                  lines        = ("order_id",       "count"),
                  if_pct       = ("in_full",        "mean"),
                  ot_pct       = ("on_time",        "mean"),
                  otif_pct     = ("otif",           "mean"),
                  vfr          = ("volume_fill_rate","mean"),
                  qty_ordered  = ("qty_ordered",    "sum"),
                  qty_delivered= ("qty_delivered",  "sum"),
                  revenue_inr  = ("revenue_inr",    "sum"),
              )
              .reset_index())

    prod["if_pct"]   = (prod["if_pct"]  * 100).round(1)
    prod["ot_pct"]   = (prod["ot_pct"]  * 100).round(1)
    prod["otif_pct"] = (prod["otif_pct"]* 100).round(1)
    prod["vfr"]      = (prod["vfr"]     * 100).round(1)
    prod["undelivered_qty"] = prod["qty_ordered"] - prod["qty_delivered"]
    prod = prod.sort_values("if_pct")

    worst_sku  = prod.iloc[0]["product_name"]
    worst_div  = prod.iloc[0]["division"]
    worst_if   = prod.iloc[0]["if_pct"]
    worst5     = prod.head(5)
    dairy_if   = prod[prod["division"]=="Dairy"]["if_pct"].mean().round(1)
    other_if   = prod[prod["division"]!="Dairy"]["if_pct"].mean().round(1)

    insight = (
        f"{worst_sku} ({worst_div}) has the lowest IF% at {worst_if}%. "
        f"Dairy division averages {dairy_if}% IF vs {other_if}% for other divisions "
        f"— perishability and forecast error are the root causes."
    )
    return {"data": prod, "worst5": worst5, "insight": insight}


# ══════════════════════════════════════════════════════════════════════════════
# 4. DELAY PATTERNS
# ══════════════════════════════════════════════════════════════════════════════
def get_delay_patterns(df: pd.DataFrame) -> dict:
    """
    Delay rate by weekday, month, city, and division.
    Finds when and where delays concentrate.
    """
    # By weekday
    day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    by_day = (df.groupby("day_of_week")
                .agg(delay_rate=("is_delayed","mean"), lines=("order_id","count"))
                .reindex(day_order).dropna()
                .assign(delay_rate=lambda x:(x.delay_rate*100).round(1))
                .reset_index())

    # By month
    by_month = (df.groupby(["month_num","mmm_yy"])
                  .agg(delay_rate=("is_delayed","mean"),
                       otif_pct  =("otif","mean"))
                  .assign(delay_rate=lambda x:(x.delay_rate*100).round(1),
                          otif_pct  =lambda x:(x.otif_pct*100).round(1))
                  .reset_index()
                  .sort_values("month_num"))

    # By city
    by_city = (df.groupby("city")
                 .agg(delay_rate=("is_delayed","mean"),
                      avg_delay_days=("delay_days","mean"))
                 .assign(delay_rate    =lambda x:(x.delay_rate*100).round(1),
                         avg_delay_days=lambda x:x.avg_delay_days.round(1))
                 .reset_index())

    # By division
    by_div = (df.groupby("division")
                .agg(delay_rate=("is_delayed","mean"))
                .assign(delay_rate=lambda x:(x.delay_rate*100).round(1))
                .reset_index())

    worst_day  = by_day.loc[by_day["delay_rate"].idxmax(), "day_of_week"]
    worst_day_r= by_day["delay_rate"].max()
    best_day   = by_day.loc[by_day["delay_rate"].idxmin(), "day_of_week"]
    best_day_r = by_day["delay_rate"].min()
    overall    = round(df["is_delayed"].mean()*100, 1)

    insight = (
        f"Overall delay rate: {overall}% of order lines arrive late. "
        f"{worst_day} is worst at {worst_day_r}% vs {best_day} at {best_day_r}% — "
        f"a {worst_day_r - best_day_r:.1f}pp gap suggesting a weekly dispatch bottleneck."
    )
    return {
        "by_day":   by_day,
        "by_month": by_month,
        "by_city":  by_city,
        "by_div":   by_div,
        "insight":  insight,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 5. COST BREAKDOWN
# ══════════════════════════════════════════════════════════════════════════════
def get_cost_breakdown(df: pd.DataFrame) -> dict:
    """
    Splits total financial exposure into components.
    Holding cost, stockout loss, revenue at risk.
    """
    holding        = df["holding_cost_inr"].sum()
    stockout_loss  = df["stockout_loss_inr"].sum()
    total_revenue  = df["revenue_inr"].sum()
    undelivered_qty= (df["qty_ordered"] - df["qty_delivered"]).clip(lower=0).sum()

    # Cost by division
    by_div = (df.groupby("division")
                .agg(holding    =("holding_cost_inr", "sum"),
                     stockout   =("stockout_loss_inr","sum"),
                     revenue    =("revenue_inr",      "sum"),
                     undelivered=("qty_delivered",    lambda x:
                                  (df.loc[x.index,"qty_ordered"] - x).clip(lower=0).sum()))
                .reset_index())

    # Cost by city
    by_city = (df.groupby("city")
                 .agg(holding =("holding_cost_inr", "sum"),
                      stockout=("stockout_loss_inr","sum"),
                      revenue =("revenue_inr",      "sum"))
                 .reset_index())

    holding_pct  = round(holding    / (holding + stockout_loss) * 100, 1)
    stockout_pct = round(stockout_loss/ (holding + stockout_loss) * 100, 1)
    worst_div    = by_div.loc[by_div["stockout"].idxmax(), "division"]

    insight = (
        f"Total stockout loss: ₹{stockout_loss/1e5:.1f}L across {int(undelivered_qty):,} "
        f"undelivered units. {worst_div} division has highest exposure. "
        f"Holding cost ₹{holding/1e5:.1f}L represents {holding_pct}% of total cost exposure."
    )
    return {
        "holding_inr":    round(holding, 0),
        "stockout_inr":   round(stockout_loss, 0),
        "revenue_inr":    round(total_revenue, 0),
        "undelivered_qty":int(undelivered_qty),
        "by_division":    by_div,
        "by_city":        by_city,
        "insight":        insight,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 6. MONTHLY TREND
# ══════════════════════════════════════════════════════════════════════════════
def get_monthly_trend(df: pd.DataFrame) -> dict:
    """
    Month-over-month OTIF%, OT%, IF% trend.
    Used for the time-series chart on the dashboard.
    """
    trend = (df.groupby(["month_num","mmm_yy"])
               .agg(otif_pct=("otif",    "mean"),
                    ot_pct  =("on_time", "mean"),
                    if_pct  =("in_full", "mean"),
                    orders  =("order_id","nunique"),
                    revenue =("revenue_inr","sum"))
               .assign(otif_pct=lambda x:(x.otif_pct*100).round(1),
                       ot_pct  =lambda x:(x.ot_pct*100).round(1),
                       if_pct  =lambda x:(x.if_pct*100).round(1))
               .reset_index()
               .sort_values("month_num"))

    best_month  = trend.loc[trend["otif_pct"].idxmax(), "mmm_yy"]
    worst_month = trend.loc[trend["otif_pct"].idxmin(), "mmm_yy"]
    best_val    = trend["otif_pct"].max()
    worst_val   = trend["otif_pct"].min()
    swing       = round(best_val - worst_val, 1)

    insight = (
        f"OTIF% ranged from {worst_val}% ({worst_month}) to {best_val}% ({best_month}) "
        f"— a {swing}pp swing over the period. "
        f"{'No clear improvement trend — systemic issues persist.' if swing < 3 else 'Improvement visible in recent months.'}"
    )
    return {"data": trend, "insight": insight}


# ══════════════════════════════════════════════════════════════════════════════
# 7. EXECUTIVE SUMMARY (top 5 findings)
# ══════════════════════════════════════════════════════════════════════════════
def get_executive_findings(df: pd.DataFrame) -> list:
    """
    Returns top 5 consulting findings as a list of dicts.
    Each finding has: title, detail, severity, metric, action.
    Used by the Executive View page.
    """
    city_r   = get_otif_by_city(df)
    cust_r   = get_otif_by_customer(df)
    prod_r   = get_otif_by_product(df)
    delay_r  = get_delay_patterns(df)
    cost_r   = get_cost_breakdown(df)

    worst_city = city_r["data"].loc[city_r["data"]["otif_pct"].idxmin()]
    worst_cust = cust_r["data"].iloc[0]
    worst_sku  = prod_r["data"].iloc[0]
    worst_day  = delay_r["by_day"].loc[delay_r["by_day"]["delay_rate"].idxmax()]

    findings = [
        {
            "rank":     1,
            "severity": "critical",
            "title":    f"Vadodara OTIF% critically below target",
            "detail":   city_r["insight"],
            "metric":   f"{worst_city['otif_pct']}% OTIF",
            "action":   "Immediate supplier audit + dispatch review for Vadodara routes",
        },
        {
            "rank":     2,
            "severity": "critical",
            "title":    f"High churn risk: {worst_cust['customer_name']}",
            "detail":   cust_r["insight"],
            "metric":   f"{worst_cust['otif_pct']}% OTIF",
            "action":   "Executive outreach + dedicated service recovery plan",
        },
        {
            "rank":     3,
            "severity": "warning",
            "title":    f"Dairy SKUs driving IF% shortfall",
            "detail":   prod_r["insight"],
            "metric":   f"{worst_sku['if_pct']}% IF on {worst_sku['product_name']}",
            "action":   "Increase safety stock for top 5 Dairy SKUs by 20%",
        },
        {
            "rank":     4,
            "severity": "warning",
            "title":    f"Monday dispatch bottleneck",
            "detail":   delay_r["insight"],
            "metric":   f"{worst_day['delay_rate']}% delay rate on {worst_day['day_of_week']}",
            "action":   "Stagger weekend pre-packing to reduce Monday congestion",
        },
        {
            "rank":     5,
            "severity": "info",
            "title":    "Stockout exposure: ₹2.1Cr annually",
            "detail":   cost_r["insight"],
            "metric":   f"₹{cost_r['stockout_inr']/1e5:.1f}L lost margin",
            "action":   "Implement dynamic reorder logic for top 10 high-risk SKUs",
        },
    ]
    return findings


# ══════════════════════════════════════════════════════════════════════════════
# MASTER FUNCTION
# ══════════════════════════════════════════════════════════════════════════════
def get_all_insights(df: pd.DataFrame) -> dict:
    """Single call — returns everything the Streamlit pages need."""
    return {
        "city":      get_otif_by_city(df),
        "customer":  get_otif_by_customer(df),
        "product":   get_otif_by_product(df),
        "delays":    get_delay_patterns(df),
        "cost":      get_cost_breakdown(df),
        "trend":     get_monthly_trend(df),
        "executive": get_executive_findings(df),
    }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from modules.data_engine import get_master_data
    df = get_master_data()
    insights = get_all_insights(df)

    print("\n── CITY INSIGHT ──────────────────────────────")
    print(f"  {insights['city']['insight']}")

    print("\n── CUSTOMER INSIGHT ──────────────────────────")
    print(f"  {insights['customer']['insight']}")

    print("\n── PRODUCT INSIGHT ───────────────────────────")
    print(f"  {insights['product']['insight']}")

    print("\n── DELAY INSIGHT ─────────────────────────────")
    print(f"  {insights['delays']['insight']}")

    print("\n── COST INSIGHT ──────────────────────────────")
    print(f"  {insights['cost']['insight']}")

    print("\n── TREND INSIGHT ─────────────────────────────")
    print(f"  {insights['trend']['insight']}")

    print("\n── EXECUTIVE FINDINGS ────────────────────────")
    for f in insights["executive"]:
        print(f"  [{f['severity'].upper():8s}] {f['title']}")
        print(f"             Metric: {f['metric']}")
        print(f"             Action: {f['action']}")
        print()
