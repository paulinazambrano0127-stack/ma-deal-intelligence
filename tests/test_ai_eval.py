"""Tests for the AI-agent evaluation rubric (docs/ai-evaluation-framework.md)."""

import pytest

from src import ai_eval as ae


def case(**kw):
    base = {"case_id": "EV-001", "agent": "Agent v1 (baseline)", "task_type": "Valuation (comps)",
            "difficulty": "Easy", "target_id": "T-01", "prompt_summary": "Estimate EV",
            "expected_value_musd": 100.0, "agent_value_musd": 110.0, "expected_risks": None,
            "risks_identified": None, "reasoning_score": 4, "hallucination": False, "grader_notes": ""}
    base.update(kw)
    return base


def test_numeric_case_within_tolerance_passes():
    g = ae.grade_case(case())
    assert g["passed"] and g["error_pct"] == 10.0 and g["failure_mode"] is None


@pytest.mark.parametrize("agent_value, passed", [(115.0, True), (115.1, False), (84.9, False)])
def test_valuation_tolerance_boundary(agent_value, passed):
    assert ae.grade_case(case(agent_value_musd=agent_value))["passed"] is passed


def test_financial_statements_use_tighter_tolerance():
    g = ae.grade_case(case(task_type="Financial statement analysis", agent_value_musd=106.0))
    assert not g["passed"] and g["failure_mode"] == "Numerical error"


def test_missing_numeric_answer_fails():
    assert ae.grade_case(case(agent_value_musd=None))["failure_mode"] == "Numerical error"


def test_hallucination_is_reported_first():
    g = ae.grade_case(case(hallucination=True, agent_value_musd=200.0, reasoning_score=1))
    assert g["failure_mode"] == "Hallucinated fact"


@pytest.mark.parametrize("identified, passed", [(4, True), (3, False), (6, True)])
def test_risk_coverage(identified, passed):
    g = ae.grade_case(case(task_type="Due diligence risk scan", expected_value_musd=None, agent_value_musd=None,
                           expected_risks=5 if identified != 6 else 4, risks_identified=identified))
    assert g["passed"] is passed


def test_coverage_is_capped_at_100():
    g = ae.grade_case(case(task_type="Due diligence risk scan", expected_value_musd=None, agent_value_musd=None,
                           expected_risks=4, risks_identified=6))
    assert g["risk_coverage_pct"] == 100.0


def test_weak_reasoning_fails_memo():
    g = ae.grade_case(case(task_type="Investment memo summary", expected_value_musd=None, agent_value_musd=None,
                           reasoning_score=2))
    assert g["failure_mode"] == "Weak reasoning"


def _frame():
    rows = [
        case(case_id="EV-001", agent="A"), case(case_id="EV-001", agent="B", agent_value_musd=150.0),   # regression
        case(case_id="EV-002", agent="A", reasoning_score=2), case(case_id="EV-002", agent="B"),       # fixed
        case(case_id="EV-003", agent="A"), case(case_id="EV-003", agent="B"),                           # both pass
    ]
    return ae.grade(ae.cases_frame(rows))


def test_pass_rate_by_agent():
    pr = ae.pass_rate(_frame(), ["agent"]).set_index("agent")
    assert pr.loc["A", "pass_rate_pct"] == pytest.approx(66.7)
    assert pr.loc["B", "cases"] == 3


def test_paired_comparison_finds_fixes_and_regressions():
    pc = ae.paired_comparison(_frame(), "A", "B")
    assert pc["fixed"] == ["EV-002"] and pc["regressions"] == ["EV-001"]
    assert pc["baseline_pass_pct"] == pc["candidate_pass_pct"] == pytest.approx(66.7)


def test_failure_taxonomy():
    tax = ae.failure_taxonomy(_frame())
    assert set(zip(tax["agent"], tax["failure_mode"])) == {("A", "Weak reasoning"), ("B", "Numerical error")}


def test_missing_columns_raise():
    with pytest.raises(ValueError, match="hallucination"):
        ae.cases_frame([{k: v for k, v in case().items() if k != "hallucination"}])
