"""Valuation models: trading-comparables range and a 5-year unlevered DCF.

All amounts are in USD millions; growth rates and margins are in percent.
See docs/valuation-methodology.md for the assumptions behind each formula.
"""

from __future__ import annotations

import pandas as pd

# Base EV / LTM revenue multiples for private software targets, by sector.
# Illustrative benchmarks for the demo; replace with live comps data in a real mandate.
SECTOR_BASE_MULTIPLE = {
    "AI tooling": 9.0,
    "Data infrastructure": 7.5,
    "Cybersecurity": 8.0,
    "Fintech infrastructure": 6.0,
    "Vertical SaaS": 5.0,
}
RULE_OF_40_SENSITIVITY = 0.02   # +2% multiple per point of Rule of 40 above 40
MULTIPLE_FLOOR, MULTIPLE_CAP = 0.4, 2.0   # bounds relative to the sector base
RANGE_WIDTH = 0.15              # low / high = mid -/+ 15%


def rule_of_40(growth_pct: float, ebitda_margin_pct: float) -> float:
    """Revenue growth % + EBITDA margin %. 40+ is considered healthy for software."""
    return growth_pct + ebitda_margin_pct


def implied_multiple(sector: str, growth_pct: float, ebitda_margin_pct: float) -> float:
    """Sector base multiple adjusted for quality (Rule of 40), bounded to avoid outliers."""
    if sector not in SECTOR_BASE_MULTIPLE:
        raise ValueError(f"Unknown sector: {sector}")
    base = SECTOR_BASE_MULTIPLE[sector]
    factor = 1 + RULE_OF_40_SENSITIVITY * (rule_of_40(growth_pct, ebitda_margin_pct) - 40)
    factor = min(max(factor, MULTIPLE_FLOOR), MULTIPLE_CAP)
    return round(base * factor, 2)


def comps_valuation(revenue: float, sector: str, growth_pct: float, ebitda_margin_pct: float) -> dict:
    """Enterprise value range (low / mid / high) from adjusted revenue multiples."""
    if revenue < 0:
        raise ValueError("Revenue cannot be negative")
    multiple = implied_multiple(sector, growth_pct, ebitda_margin_pct)
    mid = revenue * multiple
    return {
        "multiple": multiple,
        "ev_low": round(mid * (1 - RANGE_WIDTH), 1),
        "ev_mid": round(mid, 1),
        "ev_high": round(mid * (1 + RANGE_WIDTH), 1),
    }


def price_gap_pct(asking_ev: float, fair_ev: float) -> float:
    """Asking price premium (+) or discount (-) versus fair value, in percent."""
    if fair_ev <= 0:
        raise ValueError("Fair value must be positive")
    return round(100 * (asking_ev / fair_ev - 1), 1)


def dcf(
    revenue: float,
    growth_pct: float,
    ebitda_margin_pct: float,
    target_margin_pct: float = 25.0,
    wacc_pct: float = 12.0,
    terminal_growth_pct: float = 3.0,
    years: int = 5,
    tax_rate_pct: float = 25.0,
    reinvestment_pct_of_revenue: float = 4.0,
) -> dict:
    """Five-year unlevered DCF with Gordon-growth terminal value.

    - Revenue growth fades linearly from `growth_pct` to `terminal_growth_pct`.
    - EBITDA margin moves linearly from today's margin to `target_margin_pct` by the final year.
    - Unlevered FCF = EBITDA x (1 - tax, only when EBITDA > 0) - reinvestment (capex + working capital).
    - Mid-year convention is not used, to keep the model easy to audit.
    """
    if wacc_pct <= terminal_growth_pct:
        raise ValueError("WACC must be greater than terminal growth")
    if years < 1:
        raise ValueError("years must be at least 1")

    rows, rev = [], revenue
    for t in range(1, years + 1):
        g = growth_pct + (terminal_growth_pct - growth_pct) * t / years
        m = ebitda_margin_pct + (target_margin_pct - ebitda_margin_pct) * t / years
        rev = rev * (1 + g / 100)
        ebitda = rev * m / 100
        taxes = max(ebitda, 0) * tax_rate_pct / 100
        fcf = ebitda - taxes - rev * reinvestment_pct_of_revenue / 100
        discount = (1 + wacc_pct / 100) ** t
        rows.append({"year": t, "growth_pct": round(g, 1), "revenue": rev, "ebitda_margin_pct": round(m, 1),
                     "ebitda": ebitda, "fcf": fcf, "discount_factor": 1 / discount, "pv_fcf": fcf / discount})

    proj = pd.DataFrame(rows)
    last_fcf = proj["fcf"].iloc[-1]
    terminal_value = last_fcf * (1 + terminal_growth_pct / 100) / ((wacc_pct - terminal_growth_pct) / 100)
    pv_tv = terminal_value / (1 + wacc_pct / 100) ** years
    ev = proj["pv_fcf"].sum() + pv_tv
    return {
        "projections": proj,
        "pv_fcf": round(float(proj["pv_fcf"].sum()), 1),
        "terminal_value": round(float(terminal_value), 1),
        "pv_terminal_value": round(float(pv_tv), 1),
        "enterprise_value": round(float(ev), 1),
        "tv_share_pct": round(100 * float(pv_tv / ev), 1) if ev else None,
    }


def dcf_sensitivity(waccs: list[float], terminal_growths: list[float], **dcf_kwargs) -> pd.DataFrame:
    """EV sensitivity table: rows = WACC %, columns = terminal growth %."""
    table = {}
    for g in terminal_growths:
        table[f"g = {g:.1f}%"] = [
            dcf(wacc_pct=w, terminal_growth_pct=g, **dcf_kwargs)["enterprise_value"] if w > g else None
            for w in waccs
        ]
    return pd.DataFrame(table, index=[f"WACC {w:.1f}%" for w in waccs])
