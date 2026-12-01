"""Tests for KPIs, stakeholder insights and the IC memo."""

import pandas as pd

from src import ai_eval as ae, diligence as dd, insights as ins, memo
from tests.test_ai_eval import case
from tests.test_diligence import target

B, C = ins.BASELINE, ins.CANDIDATE


def enriched(rows):
    return dd.enrich_targets(ins.targets_frame(rows))


def test_deal_kpis_count_only_active_stages():
    df = enriched([target(), target(target_id="T-02", stage="Closed", asking_ev_musd=999)])
    k = ins.deal_kpis(df)
    assert k["active_targets"] == 1
    assert k["pipeline_asking_ev_musd"] == 50.0


def test_overpriced_target_insight():
    df = enriched([target(), target(target_id="T-02", company="Pricey Co", asking_ev_musd=90)])
    assert any("Pricey Co (+80%)" in s for s in ins.deal_insights(df))


def test_top_picks_exclude_overpriced_targets():
    df = enriched([target(strategic_fit=5, asking_ev_musd=90, company="Pricey Co"), target(target_id="T-02")])
    top = ins.deal_insights(df)[0]
    assert "Acme Data" in top and "Pricey Co" not in top


def test_ai_insight_flags_hallucination_increase():
    rows = []
    for i in range(10):
        rows.append(case(case_id=f"EV-{i}", agent=B, task_type="Investment memo summary",
                         expected_value_musd=None, agent_value_musd=None))
        rows.append(case(case_id=f"EV-{i}", agent=C, task_type="Investment memo summary",
                         expected_value_musd=None, agent_value_musd=None, hallucination=i < 3))
    text = " ".join(ins.ai_insights(ae.grade(ae.cases_frame(rows))))
    assert "rose from 0% to 30%" in text


def test_empty_inputs():
    assert ins.deal_insights(pd.DataFrame()) == ["No targets for the selected filters."]
    assert ins.ai_insights(pd.DataFrame()) == ["No evaluation cases for the selected filters."]


def test_memo_sections_and_recommendation():
    r = enriched([target(top_customer_pct=40, strategic_fit=5)]).iloc[0]
    text = memo.ic_memo(r)
    for section in ["## Company overview", "## Valuation (USD m)", "## Investment thesis",
                    "## Key risks and diligence focus", "## Recommendation"]:
        assert section in text
    assert "Customer concentration" in text


def test_memo_recommendation_rules():
    high_risk = enriched([target(risk_financial=5, risk_commercial=5, risk_technology=4)]).iloc[0]
    assert memo.recommendation(high_risk).startswith("Pause")
    pricey = enriched([target(asking_ev_musd=80)]).iloc[0]
    assert memo.recommendation(pricey).startswith("Proceed only with price discipline")
