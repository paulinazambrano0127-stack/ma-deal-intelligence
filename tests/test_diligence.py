"""Due diligence screening tests."""

import pandas as pd
import pytest

from src import diligence as dd


def target(**kw):
    base = {
        "target_id": "T-01", "company": "Acme Data", "sector": "Vertical SaaS", "hq_country": "Mexico",
        "business_model": "B2B SaaS subscription", "deal_type": "Acquisition", "stage": "Screening",
        "revenue_ltm_musd": 10.0, "revenue_growth_pct": 30.0, "gross_margin_pct": 80.0, "ebitda_margin_pct": 10.0,
        "nrr_pct": 115.0, "top_customer_pct": 10.0, "customers": 200, "employees": 50, "strategic_fit": 3,
        "asking_ev_musd": 50.0,   # equals fair value (10 x 5.0x)
        "risk_financial": 3, "risk_commercial": 3, "risk_technology": 3, "risk_legal": 3, "risk_integration": 3,
    }
    base.update(kw)
    return base


def test_clean_target_has_no_red_flags():
    assert dd.red_flags(target()) == []


@pytest.mark.parametrize("field, value, text", [
    ("top_customer_pct", 30, "Customer concentration"),
    ("nrr_pct", 95, "Net revenue retention below 100%"),
    ("ebitda_margin_pct", -25, "High cash burn"),
    ("gross_margin_pct", 50, "Low gross margin"),
    ("asking_ev_musd", 70, "Asking price 40% above"),
    ("risk_legal", 4, "High legal risk"),
])
def test_red_flags_trigger(field, value, text):
    flags = dd.red_flags(target(**{field: value}))
    assert any(text in f for f in flags)


def test_thresholds_are_exclusive():
    assert dd.red_flags(target(top_customer_pct=25, nrr_pct=100)) == []


def test_risk_score_is_weighted_average():
    assert dd.risk_score(target()) == 3.0
    # financial 5 (25%), others 1 -> 0.25*5 + 0.75*1 = 2.0
    assert dd.risk_score(target(risk_financial=5, risk_commercial=1, risk_technology=1, risk_legal=1,
                                risk_integration=1)) == 2.0


def test_attractiveness_extremes():
    best = {"strategic_fit": 5, "rule_of_40": 60, "price_gap_pct": -30, "risk_score": 1}
    worst = {"strategic_fit": 1, "rule_of_40": 0, "price_gap_pct": 50, "risk_score": 5}
    assert dd.attractiveness(best) == 100.0
    assert dd.attractiveness(worst) == 0.0


def test_enrich_targets_adds_columns():
    out = dd.enrich_targets(pd.DataFrame([target(), target(target_id="T-02", top_customer_pct=40)]))
    assert out.loc[0, "ev_mid"] == 50.0
    assert out.loc[0, "price_gap_pct"] == 0.0
    assert out.loc[1, "red_flag_count"] == 1


def test_enrich_targets_empty():
    out = dd.enrich_targets(pd.DataFrame(columns=list(target())))
    assert out.empty and "attractiveness" in out.columns


def test_pipeline_summary_in_stage_order_with_zeros():
    out = dd.pipeline_summary(pd.DataFrame([target(), target(target_id="T-02", stage="Closed")]))
    assert out["stage"].tolist() == dd.PIPELINE_STAGES
    assert out.set_index("stage").loc["Due diligence", "targets"] == 0
