# modules/decisions.py — Phase 6 COMPLETE
# ─────────────────────────────────────────────────────────────────────────────
# Layer 3: Decision Engine  ← CORE OF THE SYSTEM
#
# 4 rules, each producing a natural-language recommendation + ₹ impact.
# Every recommendation is logged to decision_log.csv for audit trail.
#
# INTERVIEW LINE:
# "The decision engine has 4 rules tied to AtliQ Mart's actual KPI targets.
# When OTIF% drops below a customer's specific target, the engine quantifies
# the contract revenue at risk and recommends a concrete action. That turns
# data analysis into a business decision — not just a chart."
#
# Rule 1 → OTIF breach per customer     → ESCALATE
# Rule 2 → IF% breach per SKU           → REORDER
# Rule 3 → Supplier/delivery delay      → SWITCH supplier
# Rule 4 → Warehouse capacity breach    → REROUTE
# ─────────────────────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import os, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *
from modules.financials import fmt_inr, holding_cost, stockout_loss, otif_revenue_at_risk


# ══════════════════════════════════════════════════════════════════════════════
# RULE 1 — OTIF BREACH PER CUSTOMER
# ══════════════════════════════════════════════════════════════════════════════
def rule_otif_breach(cust_row: pd.Series) -> dict:
    """
    Fires when a customer's OTIF% is below their specific target.
    Critical: OTIF% < 50% (OTIF_CRITICAL_THRESHOLD)
    Warning:  OTIF% < target (OTIF_WARNING_THRESHOLD)

    Args: one row from get_otif_by_customer()['data']
    Returns: decision dict
    """
    otif     = cust_row["otif_pct"]
    target   = cust_row.get("otif_target", KPI_TARGETS["otif_pct"])
    gap      = round(otif - target, 1)
    name     = cust_row["customer_name"]
    city     = cust_row["city"]
    revenue  = cust_row.get("revenue_inr", CONTRACT_VALUE_AT_RISK)

    if otif >= target:
        return {"fired": False, "rule": "OTIF_BREACH"}

    severity = "critical" if otif < OTIF_CRITICAL_THRESHOLD else "warning"

    # Financial impact
    rev_at_risk = otif_revenue_at_risk(otif)
    recovery_cost = round(revenue * 0.05, 0)   # ~5% of revenue to fix

    # Consulting-language recommendation
    recommendation = (
        f"Recommended Action: Initiate service recovery for {name} ({city}). "
        f"OTIF% at {otif}% — {abs(gap):.1f}pp below their {target}% target. "
        f"Assign dedicated account manager, audit last 30 days of orders, "
        f"and commit to weekly service level reviews. "
        f"Revenue at risk: {fmt_inr(rev_at_risk)}. "
        f"Recovery investment needed: {fmt_inr(recovery_cost)}."
    )

    return {
        "fired":              True,
        "rule":               "OTIF_BREACH",
        "severity":           severity,
        "entity":             f"{name} ({city})",
        "action":             ACTIONS["ESCALATE"],
        "metric":             f"OTIF {otif}% vs target {target}%",
        "otif_gap_pp":        gap,
        "cost_impact_inr":    recovery_cost,
        "revenue_at_risk_inr":rev_at_risk,
        "recommendation":     recommendation,
    }


# ══════════════════════════════════════════════════════════════════════════════
# RULE 2 — IN-FULL BREACH PER SKU
# ══════════════════════════════════════════════════════════════════════════════
def rule_if_sku_breach(sku_row: pd.Series) -> dict:
    """
    Fires when a SKU's IF% is below target AND reorder action is needed.
    Triggers emergency reorder with quantity and cost calculation.

    Args: one row from calculate_reorder_points()
    """
    if_pct   = sku_row["if_pct"]
    target   = KPI_TARGETS["if_pct"]
    name     = sku_row["product_name"]
    division = sku_row["division"]
    reorder  = sku_row["reorder_point"]
    safety   = sku_row["safety_stock"]
    days_so  = sku_row["days_to_stockout"]
    avg_dmnd = sku_row["avg_daily_demand"]
    action_needed = sku_row["action_needed"]

    if if_pct >= target and not action_needed:
        return {"fired": False, "rule": "IF_SKU_BREACH"}

    gap      = round(if_pct - target, 1)
    severity = "critical" if days_so <= 3 else "warning"

    # Financial impact
    stockout_units   = round(avg_dmnd * max(1, days_so), 0)
    stockout_cost    = stockout_loss(stockout_units)
    reorder_cost     = holding_cost(reorder, days=30)
    net_benefit      = stockout_cost - reorder_cost

    recommendation = (
        f"Recommended Action: Trigger emergency reorder for {name} ({division}). "
        f"IF% at {if_pct}% — {abs(gap):.1f}pp below target. "
        f"Days to stockout: {days_so:.0f}. "
        f"Reorder {reorder:,.0f} units immediately; maintain safety stock of {safety:,.0f}. "
        f"Stockout loss avoided: {fmt_inr(stockout_cost)}. "
        f"Reorder holding cost: {fmt_inr(reorder_cost)}. "
        f"Net benefit of acting now: {fmt_inr(net_benefit)}."
    )

    return {
        "fired":              True,
        "rule":               "IF_SKU_BREACH",
        "severity":           severity,
        "entity":             f"{name} ({division})",
        "action":             ACTIONS["REORDER"],
        "metric":             f"IF {if_pct}% vs target {target}%, Days-to-SO: {days_so:.0f}",
        "reorder_qty":        int(reorder),
        "safety_stock":       int(safety),
        "cost_impact_inr":    reorder_cost,
        "revenue_at_risk_inr":stockout_cost,
        "net_benefit_inr":    net_benefit,
        "recommendation":     recommendation,
    }


# ══════════════════════════════════════════════════════════════════════════════
# RULE 3 — SUPPLIER / DELIVERY DELAY
# ══════════════════════════════════════════════════════════════════════════════
def rule_supplier_delay(df: pd.DataFrame) -> list:
    """
    Fires for each city where delay rate exceeds DELAY_RATE_THRESHOLD (20%).
    Recommends switching to backup supplier or expediting orders.

    Args: master DataFrame
    Returns: list of decision dicts (one per city breaching threshold)
    """
    by_city = (df.groupby("city")
                 .agg(delay_rate   =("is_delayed","mean"),
                      avg_delay_days=("delay_days","mean"),
                      orders        =("order_id","nunique"),
                      ot_pct        =("on_time","mean"))
                 .reset_index())

    results = []
    for _, r in by_city.iterrows():
        city       = r["city"]
        delay_rate = round(r["delay_rate"] * 100, 1)
        avg_delay  = round(r["avg_delay_days"], 1)
        ot_pct     = round(r["ot_pct"] * 100, 1)

        if r["delay_rate"] <= DELAY_RATE_THRESHOLD:
            continue

        severity = "critical" if delay_rate > 35 else "warning"

        # Delayed orders affect OT% → affects OTIF% → revenue risk
        delayed_orders   = round(r["orders"] * r["delay_rate"], 0)
        expedite_cost_est= delayed_orders * 500    # ₹500 per expedited order
        ot_gap           = round(ot_pct - KPI_TARGETS["ot_pct"], 1)

        recommendation = (
            f"Recommended Action: Address delivery delays in {city}. "
            f"Delay rate at {delay_rate}% — {delay_rate - DELAY_RATE_THRESHOLD*100:.1f}pp "
            f"above threshold. Average delay: {avg_delay} days. "
            f"OT% at {ot_pct}% ({ot_gap:+.1f}pp vs target). "
            f"Activate backup supplier for {city} routes, "
            f"pre-position stock 2 days earlier for high-risk weekdays. "
            f"Estimated expedite cost to clear backlog: {fmt_inr(expedite_cost_est)}."
        )

        results.append({
            "fired":              True,
            "rule":               "SUPPLIER_DELAY",
            "severity":           severity,
            "entity":             city,
            "action":             ACTIONS["SWITCH"],
            "metric":             f"Delay rate {delay_rate}%, Avg delay {avg_delay} days",
            "delayed_orders":     int(delayed_orders),
            "cost_impact_inr":    expedite_cost_est,
            "revenue_at_risk_inr":delayed_orders * 1000,
            "recommendation":     recommendation,
        })

    return results


# ══════════════════════════════════════════════════════════════════════════════
# RULE 4 — WAREHOUSE CAPACITY BREACH
# ══════════════════════════════════════════════════════════════════════════════
def rule_warehouse_capacity(capacity_df: pd.DataFrame) -> list:
    """
    Fires for each city where warehouse utilisation > WAREHOUSE_CAPACITY_MAX (85%).
    Recommends rerouting volume to the city with most headroom.

    Args: output from check_capacity()
    Returns: list of decision dicts
    """
    results = []
    breach  = capacity_df[capacity_df["utilisation_pct"] >= WAREHOUSE_CAPACITY_MAX * 100]
    ok      = capacity_df[capacity_df["utilisation_pct"] <  WAREHOUSE_CAPACITY_MAX * 100]

    if len(breach) == 0:
        return results

    # Best reroute destination = city with most headroom
    if len(ok) > 0:
        best_dest = ok.loc[ok["headroom_units"].idxmax(), "city"]
        best_head = ok["headroom_units"].max()
    else:
        best_dest = "alternate 3PL"
        best_head = 0

    for _, r in breach.iterrows():
        city     = r["city"]
        util     = r["utilisation_pct"]
        headroom = r["headroom_units"]
        demand   = r["surge_demand"]
        overflow = -headroom if headroom < 0 else 0

        severity = "critical" if util >= 95 else "warning"

        # Cost: rerouting adds transport cost vs stockout loss
        reroute_cost  = overflow * 3      # ₹3/unit extra for rerouting
        stockout_avoid= overflow * STOCKOUT_PENALTY_PER_UNIT

        recommendation = (
            f"Recommended Action: Reroute overflow from {city} warehouse. "
            f"Utilisation at {util}% — above {WAREHOUSE_CAPACITY_MAX*100:.0f}% threshold. "
            f"Overflow volume: {overflow:,.0f} units. "
            f"Reroute to {best_dest} ({best_head:,.0f} units headroom available). "
            f"Rerouting cost: {fmt_inr(reroute_cost)}. "
            f"Stockout loss avoided: {fmt_inr(stockout_avoid)}. "
            f"Net benefit of rerouting: {fmt_inr(stockout_avoid - reroute_cost)}."
        )

        results.append({
            "fired":              True,
            "rule":               "WAREHOUSE_CAPACITY",
            "severity":           severity,
            "entity":             city,
            "action":             ACTIONS["REROUTE"],
            "metric":             f"Utilisation {util}%, Overflow {overflow:,.0f} units",
            "reroute_to":         best_dest,
            "cost_impact_inr":    reroute_cost,
            "revenue_at_risk_inr":stockout_avoid,
            "recommendation":     recommendation,
        })

    return results


# ══════════════════════════════════════════════════════════════════════════════
# MASTER FUNCTION — RUN ALL 4 RULES
# ══════════════════════════════════════════════════════════════════════════════
def run_all_rules(df: pd.DataFrame,
                  demand_surge_pct: float = 0) -> pd.DataFrame:
    """
    Runs all 4 decision rules across the full dataset.
    Returns a DataFrame of all fired recommendations.
    Also appends to decision_log.csv for audit trail.

    Args:
        df               : master DataFrame
        demand_surge_pct : from scenario simulator (0 = baseline)
    """
    from modules.analytics   import get_otif_by_customer, get_otif_by_product
    from modules.forecasting  import calculate_reorder_points, check_capacity

    results = []

    # Rule 1: OTIF breach per customer
    cust_data = get_otif_by_customer(df)["data"]
    for _, row in cust_data.iterrows():
        r = rule_otif_breach(row)
        if r.get("fired"):
            results.append(r)

    # Rule 2: IF% breach per SKU
    rp_data = calculate_reorder_points(df)
    for _, row in rp_data.iterrows():
        r = rule_if_sku_breach(row)
        if r.get("fired"):
            results.append(r)

    # Rule 3: Supplier delay per city
    delay_results = rule_supplier_delay(df)
    results.extend(delay_results)

    # Rule 4: Warehouse capacity per city
    cap_data = check_capacity(df, demand_surge_pct=demand_surge_pct)
    cap_results = rule_warehouse_capacity(cap_data)
    results.extend(cap_results)

    if not results:
        return pd.DataFrame()

    out = pd.DataFrame(results)
    out["timestamp"]        = datetime.now().strftime("%Y-%m-%d %H:%M")
    out["demand_surge_pct"] = demand_surge_pct

    # Sort: critical first, then by revenue at risk descending
    sev_order = {"critical": 0, "warning": 1, "info": 2}
    out["_sev_rank"] = out["severity"].map(sev_order).fillna(2)
    out = (out.sort_values(["_sev_rank","revenue_at_risk_inr"],
                            ascending=[True, False])
              .drop(columns=["_sev_rank"])
              .reset_index(drop=True))

    # Append to decision log
    _append_to_log(out)

    return out


# ══════════════════════════════════════════════════════════════════════════════
# DECISION LOG
# ══════════════════════════════════════════════════════════════════════════════
def _append_to_log(decisions: pd.DataFrame):
    """Appends new decisions to the persistent decision log CSV."""
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    log_cols = ["timestamp","rule","severity","entity","action",
                "metric","cost_impact_inr","revenue_at_risk_inr","recommendation"]
    log_row  = decisions[[c for c in log_cols if c in decisions.columns]].copy()

    if os.path.exists(DECISION_LOG):
        existing = pd.read_csv(DECISION_LOG)
        combined = pd.concat([existing, log_row], ignore_index=True)
    else:
        combined = log_row

    combined.to_csv(DECISION_LOG, index=False)


def get_decision_log() -> pd.DataFrame:
    """Returns full historical decision log."""
    if os.path.exists(DECISION_LOG):
        return pd.read_csv(DECISION_LOG)
    return pd.DataFrame(columns=["timestamp","rule","severity","entity",
                                  "action","metric","cost_impact_inr",
                                  "revenue_at_risk_inr","recommendation"])


# ══════════════════════════════════════════════════════════════════════════════
# SUMMARY STATS
# ══════════════════════════════════════════════════════════════════════════════
def get_decision_summary(decisions: pd.DataFrame) -> dict:
    """Returns aggregate stats for the Executive View page."""
    if decisions is None or len(decisions) == 0:
        return {"total": 0, "critical": 0, "warning": 0,
                "total_revenue_at_risk": 0, "total_cost_impact": 0}
    return {
        "total":                  len(decisions),
        "critical":               int((decisions["severity"]=="critical").sum()),
        "warning":                int((decisions["severity"]=="warning").sum()),
        "total_revenue_at_risk":  decisions["revenue_at_risk_inr"].sum(),
        "total_cost_impact":      decisions["cost_impact_inr"].sum(),
        "rules_fired":            decisions["rule"].value_counts().to_dict(),
    }


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    from modules.data_engine import get_master_data

    df = get_master_data()
    print("\n⚙️  Running Decision Engine on real AtliQ Mart data...\n")

    decisions = run_all_rules(df, demand_surge_pct=0)
    summary   = get_decision_summary(decisions)

    print(f"═"*60)
    print(f"  DECISION ENGINE RESULTS")
    print(f"═"*60)
    print(f"  Total recommendations : {summary['total']}")
    print(f"  Critical              : {summary['critical']}")
    print(f"  Warning               : {summary['warning']}")
    print(f"  Revenue at risk       : {fmt_inr(summary['total_revenue_at_risk'])}")
    print(f"  Cost impact           : {fmt_inr(summary['total_cost_impact'])}")
    print(f"  Rules fired           : {summary['rules_fired']}")
    print()

    for _, r in decisions.iterrows():
        icon = "🔴" if r["severity"]=="critical" else "🟡"
        print(f"  {icon} [{r['rule']:20s}] {r['entity']}")
        print(f"       Metric  : {r['metric']}")
        print(f"       Action  : {r['action']}")
        print(f"       Rev risk: {fmt_inr(r['revenue_at_risk_inr'])}")
        print()
        print(f"  → {r['recommendation'][:120]}...")
        print()

    print(f"✅ Decision log saved → {DECISION_LOG}")
