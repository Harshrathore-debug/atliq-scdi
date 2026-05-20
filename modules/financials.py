# modules/financials.py
# ─────────────────────────────────────────────────────────────────────────────
# Layer 3: Financial Impact Engine
# Converts every decision into ₹ terms — cost change + revenue impact.
# Used by both decisions.py and simulation.py.
#
# INTERVIEW LINE: "Every recommendation in the system is backed by a
# financial number. When I recommend a reorder, I show the cost of the
# reorder versus the revenue protected from avoiding a stockout. That
# framing — cost vs benefit — is how consultants justify decisions."
# ─────────────────────────────────────────────────────────────────────────────

import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *


def holding_cost(units: float, days: int = 30) -> float:
    """
    Cost of holding inventory.
    Formula: units × ₹2/unit/day × days
    """
    return round(units * HOLDING_COST_PER_UNIT_DAY * days, 0)


def stockout_loss(units_not_delivered: float) -> float:
    """
    Revenue lost when a stockout occurs.
    Formula: units × ₹45 lost margin per unit
    """
    return round(units_not_delivered * STOCKOUT_PENALTY_PER_UNIT, 0)


def expedite_cost(order_value_inr: float) -> float:
    """
    Extra cost for rushing an order.
    Formula: order_value × 18% premium
    """
    return round(order_value_inr * EXPEDITE_PREMIUM_PCT, 0)


def otif_revenue_at_risk(customer_otif_pct: float) -> float:
    """
    Estimates contract revenue at risk based on OTIF gap.
    The lower OTIF%, the higher the risk of non-renewal.
    Scales linearly from 0 (at target) to CONTRACT_VALUE_AT_RISK (at 0%).
    """
    gap = max(0, KPI_TARGETS["otif_pct"] - customer_otif_pct)
    risk_fraction = gap / KPI_TARGETS["otif_pct"]
    return round(CONTRACT_VALUE_AT_RISK * risk_fraction, 0)


def get_financial_summary(df) -> dict:
    """
    Phase 6 — Full financial picture from master data.
    Returns all cost components in ₹.
    """
    # Phase 6 — full implementation
    return {
        "total_holding_inr":        0,
        "total_logistics_inr":      0,
        "stockout_exposure_inr":    0,
        "annual_saving_potential":  0,
        "status": "Phase 6 — coming soon"
    }


def fmt_inr(amount: float) -> str:
    """
    Formats number as Indian currency string.
    Examples:
      21000000 → '₹2.1Cr'
      320000   → '₹3.2L'
      4500     → '₹4.5K'
    """
    if amount >= 10_000_000:
        return f"₹{amount / 10_000_000:.1f}Cr"
    elif amount >= 100_000:
        return f"₹{amount / 100_000:.1f}L"
    elif amount >= 1_000:
        return f"₹{amount / 1_000:.1f}K"
    return f"₹{amount:.0f}"
