"""Due diligence screening: red flags, risk scoring and deal attractiveness."""

from __future__ import annotations

import pandas as pd

from src import valuation

RISK_CATEGORIES = ["financial", "commercial", "technology", "legal", "integration"]
RISK_WEIGHTS = {"financial": 0.25, "commercial": 0.25, "technology": 0.20, "legal": 0.15, "integration": 0.15}
PIPELINE_STAGES = ["Screening", "Initial review", "Due diligence", "IC approval", "Signed", "Closed", "Passed"]
ACTIVE_STAGES = PIPELINE_STAGES[:5]

# Red-flag thresholds (documented in docs/due-diligence-checklist.md)
CONCENTRATION_LIMIT_PCT = 25
NRR_FLOOR_PCT = 100
BURN_LIMIT_PCT = -20
GROSS_MARGIN_FLOOR_PCT = 60
PREMIUM_LIMIT_PCT = 30


def red_flags(row: pd.Series | dict) -> list[str]:
    """Quantitative red flags a deal team would raise in a first-pass review."""
    r = row
    flags = []
    if r["top_customer_pct"] > CONCENTRATION_LIMIT_PCT:
        flags.append(f"Customer concentration: top customer is {r['top_customer_pct']:.0f}% of revenue")
    if r["nrr_pct"] < NRR_FLOOR_PCT:
        flags.append(f"Net revenue retention below 100% ({r['nrr_pct']:.0f}%): existing customers are shrinking")
    if r["ebitda_margin_pct"] < BURN_LIMIT_PCT:
        flags.append(f"High cash burn: EBITDA margin {r['ebitda_margin_pct']:.0f}%")
    if r["gross_margin_pct"] < GROSS_MARGIN_FLOOR_PCT:
        flags.append(f"Low gross margin for software ({r['gross_margin_pct']:.0f}%): services-heavy model?")
    fair = valuation.comps_valuation(r["revenue_ltm_musd"], r["sector"], r["revenue_growth_pct"],
                                     r["ebitda_margin_pct"])["ev_mid"]
    gap = valuation.price_gap_pct(r["asking_ev_musd"], fair)
    if gap > PREMIUM_LIMIT_PCT:
        flags.append(f"Asking price {gap:.0f}% above comps-based fair value")
    for cat in RISK_CATEGORIES:
        if r[f"risk_{cat}"] >= 4:
            flags.append(f"High {cat} risk rated in diligence ({int(r[f'risk_{cat}'])}/5)")
    return flags


def risk_score(row: pd.Series | dict) -> float:
    """Weighted diligence risk, 1 (low) to 5 (high)."""
    return round(sum(row[f"risk_{c}"] * w for c, w in RISK_WEIGHTS.items()), 2)


def enrich_targets(df: pd.DataFrame) -> pd.DataFrame:
    """Add valuation, gap, Rule of 40, risk score, red flags and an attractiveness score."""
    if df.empty:
        return df.assign(**{c: pd.Series(dtype=float) for c in
                            ["implied_multiple", "ev_low", "ev_mid", "ev_high", "price_gap_pct",
                             "rule_of_40", "risk_score", "red_flag_count", "attractiveness"]},
                         red_flags=pd.Series(dtype=object))
    out = df.copy()
    vals = out.apply(lambda r: valuation.comps_valuation(r["revenue_ltm_musd"], r["sector"],
                                                         r["revenue_growth_pct"], r["ebitda_margin_pct"]), axis=1)
    out["implied_multiple"] = [v["multiple"] for v in vals]
    out["ev_low"] = [v["ev_low"] for v in vals]
    out["ev_mid"] = [v["ev_mid"] for v in vals]
    out["ev_high"] = [v["ev_high"] for v in vals]
    out["price_gap_pct"] = [valuation.price_gap_pct(a, f) for a, f in zip(out["asking_ev_musd"], out["ev_mid"])]
    out["rule_of_40"] = valuation.rule_of_40(out["revenue_growth_pct"], out["ebitda_margin_pct"])
    out["risk_score"] = out.apply(risk_score, axis=1)
    out["red_flags"] = out.apply(red_flags, axis=1)
    out["red_flag_count"] = out["red_flags"].apply(len)
    out["attractiveness"] = out.apply(attractiveness, axis=1)
    return out


def attractiveness(row: pd.Series | dict) -> float:
    """0-100 screening score combining four lenses:

    - Strategic fit (30%): 1-5 scale mapped to 0-100.
    - Business quality (25%): Rule of 40, 0 points at <= 0 and 100 at >= 60.
    - Valuation (20%): 100 at a 30%+ discount to fair value, 0 at a 50%+ premium.
    - Diligence risk (25%): 100 at risk score 1, 0 at risk score 5.
    """
    fit = (row["strategic_fit"] - 1) / 4 * 100
    quality = min(max(row["rule_of_40"] / 60 * 100, 0), 100)
    value = min(max((50 - row["price_gap_pct"]) / 80 * 100, 0), 100)
    risk = (5 - row["risk_score"]) / 4 * 100
    return round(0.30 * fit + 0.25 * quality + 0.20 * value + 0.25 * risk, 1)


def pipeline_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Number of targets and asking EV per pipeline stage, in stage order."""
    if df.empty:
        return pd.DataFrame({"stage": PIPELINE_STAGES, "targets": 0, "asking_ev_musd": 0.0})
    g = df.groupby("stage").agg(targets=("target_id", "count"), asking_ev_musd=("asking_ev_musd", "sum"))
    g = g.reindex(PIPELINE_STAGES, fill_value=0).rename_axis("stage").reset_index()
    return g
