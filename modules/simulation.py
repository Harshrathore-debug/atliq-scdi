# modules/simulation.py — COMPLETE
import pandas as pd
import numpy as np
import warnings, os, sys
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *
from modules.financials import fmt_inr, stockout_loss, holding_cost

def get_baseline_kpis(df):
    return {
        "otif_pct":          round(df["otif"].mean()*100,1),
        "ot_pct":            round(df["on_time"].mean()*100,1),
        "if_pct":            round(df["in_full"].mean()*100,1),
        "delay_rate_pct":    round(df["is_delayed"].mean()*100,1),
        "stockout_loss_inr": round(df["stockout_loss_inr"].sum(),0),
        "holding_cost_inr":  round(df["holding_cost_inr"].sum(),0),
        "revenue_inr":       round(df["revenue_inr"].sum(),0),
        "at_risk_customers": int(df[df["at_risk_flag"]]["customer_id"].nunique()),
        "at_risk_skus":      int(df[df["in_full"]<0.76]["product_id"].nunique()),
    }

def run_scenario(df, demand_change_pct=0, supplier_delay_days=0,
                 cost_change_pct=0, warehouse_util_pct=72):
    base   = get_baseline_kpis(df)
    d_frac = demand_change_pct / 100
    s_frac = supplier_delay_days / 14   # max 14 days = full impact
    c_frac = cost_change_pct / 100

    # KPI impact model (linear approximations from supply chain theory)
    after = {
        "otif_pct":  round(base["otif_pct"]
                           - d_frac * 12    # demand surge → more stockouts
                           - s_frac * 15,   # supplier delay → misses OT
                           1),
        "ot_pct":    round(base["ot_pct"]
                           - s_frac * 18
                           - (1 if warehouse_util_pct > 85 else 0) * 4,
                           1),
        "if_pct":    round(base["if_pct"]
                           - d_frac * 10,
                           1),
        "delay_rate_pct": round(base["delay_rate_pct"]
                                + s_frac * 15
                                + (warehouse_util_pct - 72) * 0.1,
                                1),
        "stockout_loss_inr": round(base["stockout_loss_inr"]
                                   * (1 + d_frac * 1.8),
                                   0),
        "holding_cost_inr": round(base["holding_cost_inr"]
                                  * (1 + s_frac * 0.4 + c_frac * 0.3),
                                  0),
        "revenue_inr": round(base["revenue_inr"]
                             * (1 + d_frac * 0.6 - s_frac * 0.1),
                             0),
        "at_risk_customers": min(35, int(base["at_risk_customers"]
                                         + d_frac * 8 + s_frac * 5)),
        "at_risk_skus":      min(18, int(base["at_risk_skus"]
                                         + d_frac * 6)),
    }
    # Clip KPIs to valid ranges
    for k in ["otif_pct","ot_pct","if_pct"]:
        after[k] = max(0, min(100, after[k]))
    after["delay_rate_pct"] = max(0, min(100, after["delay_rate_pct"]))

    delta = {k: round(after[k] - base[k], 1) for k in after}

    # Capacity check
    from modules.forecasting import check_capacity
    cap = check_capacity(df, demand_surge_pct=demand_change_pct)

    # Build recommendations
    recs = []
    if demand_change_pct > 15:
        recs.append(
            f"Demand surge of +{demand_change_pct}% detected. "
            f"Pre-position safety stock for top Dairy & Beverages SKUs. "
            f"Expected OTIF drop: {abs(delta['otif_pct']):.1f}pp. "
            f"Additional stockout exposure: {fmt_inr(after['stockout_loss_inr']-base['stockout_loss_inr'])}."
        )
    if supplier_delay_days > 2:
        recs.append(
            f"Supplier delay of +{supplier_delay_days} days will drop OT% by "
            f"~{abs(delta['ot_pct']):.1f}pp. "
            f"Activate backup suppliers immediately. "
            f"Expedite orders for Dairy SKUs (highest OT sensitivity)."
        )
    if warehouse_util_pct > 85:
        breach_cities = cap[cap["utilisation_pct"] >= 85]["city"].tolist()
        recs.append(
            f"Warehouse utilisation at {warehouse_util_pct:.0f}% triggers rerouting. "
            f"Cities affected: {', '.join(breach_cities) if breach_cities else 'none at current demand'}. "
            f"Rerouting adds ~₹3/unit transport premium."
        )
    if cost_change_pct > 10:
        recs.append(
            f"Input cost increase of +{cost_change_pct}% raises holding cost by "
            f"{fmt_inr(after['holding_cost_inr']-base['holding_cost_inr'])}. "
            f"Review procurement contracts and consider forward buying."
        )
    if not recs:
        recs.append("All parameters within normal range. No immediate action required.")

    fin_impact = {
        "otif_delta_pp":       delta["otif_pct"],
        "revenue_delta_inr":   delta["revenue_inr"],
        "stockout_delta_inr":  after["stockout_loss_inr"] - base["stockout_loss_inr"],
        "holding_delta_inr":   after["holding_cost_inr"]  - base["holding_cost_inr"],
        "net_impact_inr":      delta["revenue_inr"] - (after["stockout_loss_inr"] - base["stockout_loss_inr"]),
    }

    return {
        "before":        base,
        "after":         after,
        "delta":         delta,
        "capacity":      cap,
        "recommendations": recs,
        "financial":     fin_impact,
    }

def compare_scenarios(df, scenario_a: dict, scenario_b: dict):
    res_a = run_scenario(df, **scenario_a)
    res_b = run_scenario(df, **scenario_b)
    base  = get_baseline_kpis(df)
    rows  = []
    for kpi in ["otif_pct","ot_pct","if_pct","delay_rate_pct","at_risk_customers","at_risk_skus"]:
        rows.append({
            "KPI":        kpi.replace("_"," ").title(),
            "Baseline":   base[kpi],
            "Scenario A": res_a["after"][kpi],
            "Scenario B": res_b["after"][kpi],
            "Better":     "A" if res_a["after"][kpi] >= res_b["after"][kpi] else "B",
        })
    return pd.DataFrame(rows)

PRESET_SCENARIOS = {
    "S1 — Festive demand surge (+30%)": {
        "demand_change_pct": 30, "supplier_delay_days": 0,
        "cost_change_pct": 5,   "warehouse_util_pct": 72,
    },
    "S2 — Supplier delay (+7 days)": {
        "demand_change_pct": 0,  "supplier_delay_days": 7,
        "cost_change_pct": 0,    "warehouse_util_pct": 72,
    },
    "S3 — Vadodara WH at capacity (90%)": {
        "demand_change_pct": 20, "supplier_delay_days": 0,
        "cost_change_pct": 0,    "warehouse_util_pct": 90,
    },
}
