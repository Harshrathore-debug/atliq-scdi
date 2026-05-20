# modules/generate_data.py
# ─────────────────────────────────────────────────────────────────────────────
# Synthetic AtliQ Mart Dataset Generator
# Mirrors the EXACT structure of the real Kaggle dataset:
#   fact_order_lines.csv        → one row per order-product line
#   fact_orders_aggregate.csv   → one row per order (OT/IF/OTIF flags)
#   dim_customers.csv           → 35 customers across 3 cities
#   dim_products.csv            → 18 SKUs across 3 divisions
#   dim_date.csv                → full date dimension
#   dim_targets_orders.csv      → OT/IF/OTIF targets per customer
#
# When the real Kaggle CSVs are available, just drop them in data/raw/ and
# set USE_SYNTHETIC = False in config.py — no other code changes needed.
#
# INTERVIEW LINE: "I built the synthetic dataset to exactly mirror AtliQ
# Mart's real schema so the pipeline is production-ready. Every column
# name, data type, and relationship is identical to the Kaggle source."
# ─────────────────────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import os, sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *


np.random.seed(42)

# ── 1. DIM CUSTOMERS ──────────────────────────────────────────────────────────
def make_dim_customers() -> pd.DataFrame:
    """
    35 customers — same distribution as real AtliQ Mart dataset.
    Cities: Surat(12), Ahmedabad(13), Vadodara(10)
    Channels: Modern Trade, General Trade
    """
    customers = []
    cid = 1

    city_channel_map = {
        "Surat":      [("Lotus Mart", "Modern Trade"), ("Coolblue", "Modern Trade"),
                       ("Acclaimed Stores", "Modern Trade"), ("Vijay Stores", "General Trade"),
                       ("Chiptec Stores", "General Trade"), ("Propel Stores", "General Trade"),
                       ("Soreb Hotel", "General Trade"), ("Surge Stores", "General Trade"),
                       ("Zone Stores", "General Trade"), ("Info Stores", "General Trade"),
                       ("Elite Mart", "Modern Trade"), ("Prime Retail", "Modern Trade")],

        "Ahmedabad":  [("Insight Stores", "Modern Trade"), ("Nomad Stores", "General Trade"),
                       ("Expert Mart", "General Trade"), ("Forward Stores", "General Trade"),
                       ("Atlas Stores", "General Trade"), ("Rebel Stores", "General Trade"),
                       ("Logic Stores", "General Trade"), ("Sona Stores", "General Trade"),
                       ("Rel Fresh", "Modern Trade"), ("Expression Stores", "General Trade"),
                       ("Strive Mart", "Modern Trade"), ("Value Mart", "Modern Trade"),
                       ("Quick Stores", "General Trade")],

        "Vadodara":   [("Acclaimed Stores", "Modern Trade"), ("Neptune Stores", "General Trade"),
                       ("Spark Stores", "General Trade"), ("Gravity Stores", "General Trade"),
                       ("Chiptec Stores", "General Trade"), ("Lotus Mart", "Modern Trade"),
                       ("Fresh Mart", "Modern Trade"), ("Prime Stores", "General Trade"),
                       ("Metro Stores", "Modern Trade"), ("City Mart", "General Trade")],
    }

    for city, entries in city_channel_map.items():
        for name, channel in entries:
            customers.append({
                "customer_id":   f"C{cid:03d}",
                "customer_name": name,
                "city":          city,
                "channel":       channel,
            })
            cid += 1

    return pd.DataFrame(customers)


# ── 2. DIM PRODUCTS ───────────────────────────────────────────────────────────
def make_dim_products() -> pd.DataFrame:
    """
    18 SKUs across 3 divisions — mirrors real AtliQ Mart product catalog.
    Each product has a realistic unit price and typical order quantity.
    """
    products = [
        # Dairy division
        {"product_id":"P01","product_name":"AM Butter 100g",   "category":"Dairy",    "division":"Dairy",     "unit_price":55,  "avg_order_qty":150},
        {"product_id":"P02","product_name":"AM Butter 250g",   "category":"Dairy",    "division":"Dairy",     "unit_price":125, "avg_order_qty":120},
        {"product_id":"P03","product_name":"AM Ghee 100g",     "category":"Dairy",    "division":"Dairy",     "unit_price":85,  "avg_order_qty":200},
        {"product_id":"P04","product_name":"AM Ghee 250g",     "category":"Dairy",    "division":"Dairy",     "unit_price":195, "avg_order_qty":180},
        {"product_id":"P05","product_name":"AM Milk 250ml",    "category":"Dairy",    "division":"Dairy",     "unit_price":22,  "avg_order_qty":500},
        {"product_id":"P06","product_name":"AM Milk 500ml",    "category":"Dairy",    "division":"Dairy",     "unit_price":40,  "avg_order_qty":400},
        # Beverage division
        {"product_id":"P07","product_name":"AM Bev 250ml",     "category":"Beverage", "division":"Beverages", "unit_price":30,  "avg_order_qty":300},
        {"product_id":"P08","product_name":"AM Bev 500ml",     "category":"Beverage", "division":"Beverages", "unit_price":55,  "avg_order_qty":250},
        {"product_id":"P09","product_name":"AM Bev 1L",        "category":"Beverage", "division":"Beverages", "unit_price":95,  "avg_order_qty":150},
        {"product_id":"P10","product_name":"AM Yogurt 50g",    "category":"Dairy",    "division":"Dairy",     "unit_price":15,  "avg_order_qty":600},
        {"product_id":"P11","product_name":"AM Yogurt 100g",   "category":"Dairy",    "division":"Dairy",     "unit_price":28,  "avg_order_qty":450},
        {"product_id":"P12","product_name":"AM Yogurt 250g",   "category":"Dairy",    "division":"Dairy",     "unit_price":60,  "avg_order_qty":300},
        # Food division
        {"product_id":"P13","product_name":"AM Atta 1kg",      "category":"Flour",    "division":"Food",      "unit_price":55,  "avg_order_qty":200},
        {"product_id":"P14","product_name":"AM Atta 5kg",      "category":"Flour",    "division":"Food",      "unit_price":245, "avg_order_qty":150},
        {"product_id":"P15","product_name":"AM Pulse 1kg",     "category":"Pulses",   "division":"Food",      "unit_price":110, "avg_order_qty":180},
        {"product_id":"P16","product_name":"AM Rice 1kg",      "category":"Rice",     "division":"Food",      "unit_price":65,  "avg_order_qty":220},
        {"product_id":"P17","product_name":"AM Rice 5kg",      "category":"Rice",     "division":"Food",      "unit_price":295, "avg_order_qty":120},
        {"product_id":"P18","product_name":"AM Oil 1L",        "category":"Oils",     "division":"Food",      "unit_price":140, "avg_order_qty":160},
    ]
    return pd.DataFrame(products)


# ── 3. DIM DATE ───────────────────────────────────────────────────────────────
def make_dim_date() -> pd.DataFrame:
    """
    Full date dimension: Sep 2022 → Aug 2023 (AtliQ Mart's fiscal year).
    Includes fiscal week, month name, and quarter — used for trend analysis.
    """
    dates = pd.date_range("2022-09-01", "2023-08-31", freq="D")
    df = pd.DataFrame({"date": dates})
    df["mmm_yy"]        = df["date"].dt.strftime("%b %y")
    df["week_no"]       = df["date"].dt.isocalendar().week.astype(int)
    df["day_of_week"]   = df["date"].dt.day_name()
    df["month_num"]     = df["date"].dt.month
    df["month_name"]    = df["date"].dt.strftime("%B")
    df["fiscal_year"]   = "2022-23"
    df["quarter"]       = df["month_num"].apply(
        lambda m: f"Q{((m - 9) % 12) // 3 + 1}"   # fiscal Q1 = Sep
    )
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


# ── 4. DIM TARGETS ────────────────────────────────────────────────────────────
def make_dim_targets(customers: pd.DataFrame) -> pd.DataFrame:
    """
    Service level targets per customer — matches real AtliQ Mart targets.
    Real targets: OT=86%, IF=76%, OTIF=66% (with small customer variation).
    """
    rows = []
    for _, c in customers.iterrows():
        # Small variation ±2pp around the standard targets
        rows.append({
            "customer_id":   c["customer_id"],
            "customer_name": c["customer_name"],
            "ontime_target%":  round(np.random.uniform(84, 88), 1),
            "infull_target%":  round(np.random.uniform(74, 78), 1),
            "otif_target%":    round(np.random.uniform(64, 68), 1),
        })
    return pd.DataFrame(rows)


# ── 5. FACT ORDER LINES ───────────────────────────────────────────────────────
def make_fact_order_lines(customers: pd.DataFrame, products: pd.DataFrame,
                           dates: pd.DataFrame, n_orders: int = 800) -> pd.DataFrame:
    """
    Core fact table — one row per order-product line.
    Each order can have 1–4 product lines.

    Key business logic embedded:
    - Dairy has lowest IF% (perishable, hard to forecast)
    - Mon/Tue have higher delay rate (dispatch bottleneck)
    - Modern Trade has higher delay rate than General Trade
    - Festive months (Oct, Nov) have demand spikes → more stockouts
    - Vadodara has worst OTIF due to logistics constraints
    """
    prod_dict = products.set_index("product_id").to_dict("index")
    cust_list = customers.to_dict("records")
    date_list = dates["date"].tolist()

    # City-level OTIF performance (mirrors real AtliQ Mart gap vs target)
    city_otif_base = {
        "Surat":     {"ot": 0.72, "if": 0.65},   # OTIF ≈ 48%
        "Ahmedabad": {"ot": 0.78, "if": 0.70},   # OTIF ≈ 55%
        "Vadodara":  {"ot": 0.68, "if": 0.63},   # OTIF ≈ 43%
    }

    # Division IF% penalty (Dairy hardest to fulfill)
    division_if_adj = {"Dairy": -0.08, "Beverages": -0.03, "Food": 0.02}

    # Weekday delay penalty
    weekday_penalty = {"Monday": 0.10, "Tuesday": 0.08, "Wednesday": 0.02,
                       "Thursday": 0.0, "Friday": 0.02, "Saturday": 0.05, "Sunday": 0.0}

    # Channel delay penalty
    channel_penalty = {"Modern Trade": 0.05, "General Trade": -0.02}

    # Festive month demand multiplier
    festive_months  = {10: 1.35, 11: 1.40, 12: 1.20, 1: 0.85}

    order_lines = []
    order_id    = 1

    for _ in range(n_orders):
        cust    = np.random.choice(cust_list)
        date_str= np.random.choice(date_list)
        date    = datetime.strptime(date_str, "%Y-%m-%d")
        n_lines = np.random.randint(1, 5)          # 1–4 products per order

        # Agreed delivery date = order date + random 2–7 days
        lead    = np.random.randint(2, 8)
        agreed  = date + timedelta(days=lead)

        city    = cust["city"]
        channel = cust["channel"]
        base    = city_otif_base[city]

        # Select random products for this order
        prods = np.random.choice(products["product_id"].tolist(),
                                  size=min(n_lines, 18), replace=False)

        for pid in prods:
            prod    = prod_dict[pid]
            div     = prod["division"]
            base_qty= prod["avg_order_qty"]
            month   = date.month
            weekday = date.strftime("%A")

            # Qty ordered — festive spike
            fest_mul= festive_months.get(month, 1.0)
            qty_ord = max(10, int(base_qty * fest_mul *
                                   np.random.uniform(0.7, 1.4)))

            # In-Full probability
            if_prob = (base["if"]
                       + division_if_adj.get(div, 0)
                       + np.random.uniform(-0.05, 0.05))
            if_prob = np.clip(if_prob, 0.35, 0.99)

            # Qty delivered — if in-full, 100%; else partial (70–99%)
            in_full = np.random.random() < if_prob
            if in_full:
                qty_del = qty_ord
            else:
                qty_del = int(qty_ord * np.random.uniform(0.70, 0.99))

            # On-time probability
            ot_prob = (base["ot"]
                       - weekday_penalty.get(weekday, 0)
                       - channel_penalty.get(channel, 0)
                       + np.random.uniform(-0.05, 0.05))
            ot_prob = np.clip(ot_prob, 0.30, 0.99)
            on_time = np.random.random() < ot_prob

            # Actual delivery date
            if on_time:
                actual_del = agreed
            else:
                delay_days = np.random.randint(1, 8)
                actual_del = agreed + timedelta(days=delay_days)

            otif  = 1 if (on_time and in_full) else 0
            rev   = qty_del * prod["unit_price"]

            order_lines.append({
                "order_id":           f"O{order_id:05d}",
                "order_date":         date_str,
                "agreed_delivery_date": agreed.strftime("%Y-%m-%d"),
                "actual_delivery_date": actual_del.strftime("%Y-%m-%d"),
                "customer_id":        cust["customer_id"],
                "product_id":         pid,
                "product_name":       prod["product_name"],
                "division":           div,
                "city":               city,
                "channel":            channel,
                "qty_ordered":        qty_ord,
                "qty_delivered":      qty_del,
                "in_full":            int(in_full),
                "on_time":            int(on_time),
                "otif":               otif,
                "unit_price":         prod["unit_price"],
                "revenue_inr":        rev,
            })

        order_id += 1

    return pd.DataFrame(order_lines)


# ── 6. FACT ORDERS AGGREGATE ──────────────────────────────────────────────────
def make_fact_orders_aggregate(order_lines: pd.DataFrame) -> pd.DataFrame:
    """
    Order-level aggregation of OT/IF/OTIF.
    An order is OTIF only if ALL lines are both on-time and in-full.
    """
    agg = (order_lines
           .groupby(["order_id", "customer_id", "order_date", "city", "channel"])
           .agg(
               on_time  = ("on_time",  "min"),   # 1 only if all lines on-time
               in_full  = ("in_full",  "min"),   # 1 only if all lines in-full
               otif     = ("otif",     "min"),   # 1 only if all lines OTIF
               total_qty_ordered   = ("qty_ordered",  "sum"),
               total_qty_delivered = ("qty_delivered", "sum"),
               total_revenue_inr   = ("revenue_inr",  "sum"),
           )
           .reset_index())
    return agg


# ── MASTER GENERATOR ─────────────────────────────────────────────────────────
def generate_all_tables(save: bool = True) -> dict:
    """
    Generates all 6 tables and saves to data/raw/.
    Returns dict of DataFrames.
    """
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    print("⚙️  Generating AtliQ Mart synthetic dataset...")

    customers  = make_dim_customers()
    products   = make_dim_products()
    dates      = make_dim_date()
    targets    = make_dim_targets(customers)
    order_lines= make_fact_order_lines(customers, products, dates, n_orders=800)
    orders_agg = make_fact_orders_aggregate(order_lines)

    tables = {
        "customers":   customers,
        "products":    products,
        "date":        dates,
        "targets":     targets,
        "order_lines": order_lines,
        "orders_agg":  orders_agg,
    }

    if save:
        file_map = {
            "customers":   RAW_TABLES["customers"],
            "products":    RAW_TABLES["products"],
            "date":        RAW_TABLES["date"],
            "targets":     RAW_TABLES["targets"],
            "order_lines": RAW_TABLES["order_lines"],
            "orders_agg":  RAW_TABLES["orders_agg"],
        }
        for name, df in tables.items():
            df.to_csv(file_map[name], index=False)
            print(f"  ✅ {file_map[name].split('/')[-1]:40s} {len(df):>6,} rows  {len(df.columns):>3} cols")

    print(f"\n✅ Dataset ready — {len(order_lines):,} order lines across {len(customers)} customers, {len(products)} SKUs")
    return tables


if __name__ == "__main__":
    generate_all_tables(save=True)
