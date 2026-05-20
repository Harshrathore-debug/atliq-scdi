# modules/data_engine.py — Phase 3 COMPLETE (Real AtliQ Mart Dataset)
# ─────────────────────────────────────────────────────────────────────────────
# Real schema (from Kaggle):
#   fact_order_lines     : order_id, order_placement_date, customer_id,
#                          product_id, order_qty, agreed_delivery_date,
#                          actual_delivery_date, delivery_qty,
#                          In Full, On Time, On Time In Full
#   fact_orders_aggregate: order_id, customer_id, order_placement_date,
#                          on_time, in_full, otif
#   dim_customers        : customer_id, customer_name, city
#   dim_products         : product_name, product_id, category
#   dim_date             : date, mmm_yy, week_no
#   dim_targets_orders   : customer_id, ontime_target%, infull_target%,
#                          otif_target%
# ─────────────────────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — LOAD
# ══════════════════════════════════════════════════════════════════════════════
def load_raw_tables() -> dict:
    tables = {}
    for name, path in RAW_TABLES.items():
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing: {path}")
        tables[name] = pd.read_csv(path)
        print(f"  📂 {name:15s}: {len(tables[name]):>6,} rows  {len(tables[name].columns)} cols")
    return tables


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — CLEAN  (handles real AtliQ Mart column names)
# ══════════════════════════════════════════════════════════════════════════════
def clean_tables(tables: dict) -> dict:
    cleaned = {}

    # ── fact_order_lines ──────────────────────────────────────────────────
    ol = tables["order_lines"].copy()
    ol.columns = ol.columns.str.strip()
    ol = ol.rename(columns={
        "order_placement_date": "order_date",
        "order_qty":            "qty_ordered",
        "delivery_qty":         "qty_delivered",
        "In Full":              "in_full",
        "On Time":              "on_time",
        "On Time In Full":      "otif",
    })
    for col in ["order_date", "agreed_delivery_date", "actual_delivery_date"]:
        ol[col] = pd.to_datetime(ol[col], format="%d-%b-%y", errors="coerce")
    ol["qty_ordered"]   = pd.to_numeric(ol["qty_ordered"],   errors="coerce").fillna(0)
    ol["qty_delivered"] = pd.to_numeric(ol["qty_delivered"], errors="coerce").fillna(0)
    ol.drop_duplicates(inplace=True)
    cleaned["order_lines"] = ol

    # ── fact_orders_aggregate ─────────────────────────────────────────────
    agg = tables["orders_agg"].copy()
    agg.columns = agg.columns.str.strip()
    agg = agg.rename(columns={"order_placement_date": "order_date"})
    agg["order_date"] = pd.to_datetime(agg["order_date"], format="%d-%b-%y", errors="coerce")
    agg.drop_duplicates(inplace=True)
    cleaned["orders_agg"] = agg

    # ── dim_customers ─────────────────────────────────────────────────────
    cus = tables["customers"].copy()
    cus.columns = cus.columns.str.strip().str.lower()
    cus.drop_duplicates(inplace=True)
    cleaned["customers"] = cus

    # ── dim_products ──────────────────────────────────────────────────────
    pro = tables["products"].copy()
    pro.columns = pro.columns.str.strip().str.lower()
    # derive division from category
    dairy_cats = ["dairy"]
    bev_cats   = ["beverage", "drink"]
    def get_division(cat):
        c = str(cat).lower()
        if any(d in c for d in dairy_cats):  return "Dairy"
        if any(b in c for b in bev_cats):    return "Beverages"
        return "Food"
    pro["division"] = pro["category"].apply(get_division)
    pro.drop_duplicates(inplace=True)
    cleaned["products"] = pro

    # ── dim_date ──────────────────────────────────────────────────────────
    dt = tables["date"].copy()
    dt.columns = dt.columns.str.strip().str.lower()
    dt["date"]        = pd.to_datetime(dt["date"], format="%d-%b-%y", errors="coerce")
    dt["month_num"]   = dt["date"].dt.month
    dt["month_name"]  = dt["date"].dt.strftime("%B")
    dt["day_of_week"] = dt["date"].dt.day_name()
    dt["quarter"]     = dt["date"].dt.quarter.apply(lambda q: f"Q{q}")
    dt.drop_duplicates(inplace=True)
    cleaned["date"] = dt

    # ── dim_targets_orders ────────────────────────────────────────────────
    tgt = tables["targets"].copy()
    tgt.columns = (tgt.columns.str.strip()
                              .str.lower()
                              .str.replace("%", "_pct", regex=False)
                              .str.replace(" ", "_"))
    tgt.drop_duplicates(inplace=True)
    cleaned["targets"] = tgt

    print(f"  🧹 All 6 tables cleaned")
    return cleaned


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — MERGE
# ══════════════════════════════════════════════════════════════════════════════
def merge_master(tables: dict) -> pd.DataFrame:
    ol  = tables["order_lines"]
    cus = tables["customers"]
    pro = tables["products"]
    dt  = tables["date"]
    tgt = tables["targets"]
    agg = tables["orders_agg"]

    df = ol.copy()

    # customers → adds customer_name, city
    df = df.merge(cus, on="customer_id", how="left")

    # products → adds product_name, category, division
    df = df.merge(pro, on="product_id", how="left")

    # date → adds week_no, month_num, month_name, day_of_week, quarter
    dt_slim = dt[["date","week_no","month_num","month_name","day_of_week","quarter","mmm_yy"]].copy()
    df = df.merge(dt_slim, left_on="order_date", right_on="date", how="left")
    df.drop(columns=["date"], errors="ignore", inplace=True)

    # targets → adds ontime_target_pct, infull_target_pct, otif_target_pct
    df = df.merge(tgt, on="customer_id", how="left")

    # orders_agg → adds order-level flags
    agg_slim = agg[["order_id","on_time","in_full","otif"]].copy()
    agg_slim.columns = ["order_id","order_on_time","order_in_full","order_otif"]
    df = df.merge(agg_slim, on="order_id", how="left")

    print(f"  🔗 Merged: {len(df):,} rows, {len(df.columns)} columns")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — FEATURE ENGINEERING
# ══════════════════════════════════════════════════════════════════════════════
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:

    # ── Delivery metrics
    df["delay_days"] = (
        pd.to_datetime(df["actual_delivery_date"]) -
        pd.to_datetime(df["agreed_delivery_date"])
    ).dt.days.fillna(0).astype(int)

    df["is_delayed"]       = df["delay_days"] > 0
    df["volume_fill_rate"] = np.where(
        df["qty_ordered"] > 0,
        (df["qty_delivered"] / df["qty_ordered"]).clip(0, 1), 1.0
    ).round(4)

    # ── Revenue (real dataset has no price column — estimate from category)
    price_map = {
        "AM Milk 500": 40,   "AM Milk 250": 22,   "AM Ghee 100": 85,
        "AM Ghee 250": 195,  "AM Butter 100": 55, "AM Butter 250": 125,
        "AM Bev 250":  30,   "AM Bev 500": 55,    "AM Bev 1L": 95,
        "AM Curd 50":  15,   "AM Curd 100": 28,   "AM Curd 250": 60,
    }
    def est_price(name):
        for k, v in price_map.items():
            if k.lower() in str(name).lower():
                return v
        return 50   # default
    df["unit_price"]   = df["product_name"].apply(est_price)
    df["revenue_inr"]  = (df["qty_delivered"] * df["unit_price"]).round(0)

    # ── Per-customer KPI averages (rolling over all rows)
    df["customer_otif_pct"] = (df.groupby("customer_id")["otif"]
                                  .transform("mean") * 100).round(2)
    df["customer_ot_pct"]   = (df.groupby("customer_id")["on_time"]
                                  .transform("mean") * 100).round(2)
    df["customer_if_pct"]   = (df.groupby("customer_id")["in_full"]
                                  .transform("mean") * 100).round(2)

    # ── KPI gaps vs targets (negative = below target = bad)
    if "otif_target_pct" in df.columns:
        df["otif_gap"] = (df["customer_otif_pct"] - df["otif_target_pct"]).round(2)
        df["ot_gap"]   = (df["customer_ot_pct"]   - df["ontime_target_pct"]).round(2)
        df["if_gap"]   = (df["customer_if_pct"]   - df["infull_target_pct"]).round(2)
    else:
        df["otif_gap"] = df["customer_otif_pct"] - KPI_TARGETS["otif_pct"]
        df["ot_gap"]   = df["customer_ot_pct"]   - KPI_TARGETS["ot_pct"]
        df["if_gap"]   = df["customer_if_pct"]   - KPI_TARGETS["if_pct"]

    # ── Financial exposure
    df["holding_cost_inr"]  = (df["qty_delivered"] * HOLDING_COST_PER_UNIT_DAY * 30).round(0)
    df["stockout_loss_inr"] = (
        (df["qty_ordered"] - df["qty_delivered"]).clip(lower=0)
        * STOCKOUT_PENALTY_PER_UNIT
    ).round(0)

    # ── Customer risk score (0=safe, 1=critical)
    otif_gap_norm = ((-df["otif_gap"]) / 66).clip(0, 1)
    delay_rate    = df.groupby("customer_id")["is_delayed"].transform("mean")
    df["customer_risk_score"] = (0.65 * otif_gap_norm + 0.35 * delay_rate).clip(0, 1).round(3)

    # ── Flags
    df["at_risk_flag"]     = df["customer_otif_pct"] < OTIF_WARNING_THRESHOLD
    df["is_festive_month"] = df["month_num"].isin([10, 11, 12]) if "month_num" in df.columns else False

    at_risk_n = df[df["at_risk_flag"]]["customer_id"].nunique()
    delayed_n = df["is_delayed"].sum()
    print(f"  ⚙️  Features: {len(df.columns)} cols | "
          f"At-risk customers: {at_risk_n} | "
          f"Delayed lines: {delayed_n:,} ({delayed_n/len(df)*100:.1f}%)")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# MASTER FUNCTION
# ══════════════════════════════════════════════════════════════════════════════
def get_master_data(force_rebuild: bool = False) -> pd.DataFrame:
    """
    Single entry point for every module.
    Caches to data/processed/atliq_master.csv.
    """
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    if os.path.exists(MASTER_DATA) and not force_rebuild:
        df = pd.read_csv(MASTER_DATA)
        print(f"✅ Loaded from cache: {len(df):,} rows, {len(df.columns)} cols")
        return df

    print("⚙️  Building master dataset from real AtliQ Mart data...")
    tables = load_raw_tables()
    tables = clean_tables(tables)
    df     = merge_master(tables)
    df     = engineer_features(df)

    df.to_csv(MASTER_DATA, index=False)
    print(f"\n✅ Master saved → {len(df):,} rows · {len(df.columns)} cols · "
          f"{df['customer_id'].nunique()} customers · "
          f"{df['product_id'].nunique()} SKUs")
    return df


def get_summary_stats(df: pd.DataFrame) -> dict:
    if df is None or len(df) == 0:
        return {}
    dates = pd.to_datetime(df.get("order_date", ""), errors="coerce").dropna()
    date_range = (f"{dates.min().strftime('%b %Y')} – {dates.max().strftime('%b %Y')}"
                  if len(dates) else "—")
    return {
        "total_order_lines":   len(df),
        "total_orders":        df["order_id"].nunique(),
        "customers":           df["customer_id"].nunique(),
        "products":            df["product_id"].nunique(),
        "cities":              df["city"].nunique() if "city" in df.columns else 3,
        "date_range":          date_range,
        "overall_otif_pct":    round(df["otif"].mean() * 100, 1),
        "overall_ot_pct":      round(df["on_time"].mean() * 100, 1),
        "overall_if_pct":      round(df["in_full"].mean() * 100, 1),
        "at_risk_customers":   int(df[df["at_risk_flag"]]["customer_id"].nunique()),
        "total_revenue_inr":   round(df["revenue_inr"].sum(), 0),
        "total_stockout_loss": round(df["stockout_loss_inr"].sum(), 0),
    }


if __name__ == "__main__":
    df    = get_master_data(force_rebuild=True)
    stats = get_summary_stats(df)
    print("\n── Summary Stats ──────────────────────────────")
    for k, v in stats.items():
        print(f"  {k:30s}: {v}")
