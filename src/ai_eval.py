"""Evaluation framework for AI agents working on corporate-finance / M&A tasks.

Each test case is graded with a transparent rubric (docs/ai-evaluation-framework.md):

| Criterion            | Applies to                                  | Pass condition                         |
|----------------------|---------------------------------------------|----------------------------------------|
| Factual grounding    | all tasks                                   | no hallucinated facts                  |
| Numerical accuracy   | Valuation, DCF review, Financial statements | abs. error <= 15% (5% for statements)  |
| Risk coverage        | Due diligence risk scan                     | >= 80% of expected risks identified    |
| Reasoning quality    | all tasks                                   | reviewer score >= 3 / 5                |

A case passes only if every applicable criterion passes. The first failed criterion
(in the order above) is recorded as the failure mode.
"""

from __future__ import annotations

import pandas as pd

TASK_TYPES = ["Valuation (comps)", "DCF review", "Financial statement analysis",
              "Due diligence risk scan", "Investment memo summary"]
NUMERIC_TASKS = {"Valuation (comps)": 15.0, "DCF review": 15.0, "Financial statement analysis": 5.0}
MIN_RISK_COVERAGE_PCT = 80.0
MIN_REASONING_SCORE = 3
DIFFICULTY_ORDER = ["Easy", "Medium", "Hard"]
FAILURE_MODES = ["Hallucinated fact", "Numerical error", "Missed risks", "Weak reasoning"]

CASE_COLUMNS = ["case_id", "agent", "task_type", "difficulty", "target_id", "prompt_summary",
                "expected_value_musd", "agent_value_musd", "expected_risks", "risks_identified",
                "reasoning_score", "hallucination", "grader_notes"]


def cases_frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=CASE_COLUMNS) if not rows else pd.DataFrame(rows)
    missing = set(CASE_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = df[CASE_COLUMNS].copy()
    for c in ["expected_value_musd", "agent_value_musd"]:
        df[c] = pd.to_numeric(df[c]).astype(float)
    for c in ["expected_risks", "risks_identified", "reasoning_score"]:
        df[c] = pd.to_numeric(df[c]).astype("Int64")
    df["hallucination"] = df["hallucination"].fillna(False).astype(bool)
    return df


def grade_case(row: pd.Series | dict) -> dict:
    """Apply the rubric to one case. Returns error %, coverage %, pass flag and failure mode."""
    task = row["task_type"]
    error_pct = coverage_pct = None
    failures = []

    if row["hallucination"]:
        failures.append("Hallucinated fact")

    if task in NUMERIC_TASKS:
        exp, got = row["expected_value_musd"], row["agent_value_musd"]
        if pd.isna(exp) or pd.isna(got) or exp == 0:
            failures.append("Numerical error")
        else:
            error_pct = round(100 * abs(got - exp) / abs(exp), 1)
            if error_pct > NUMERIC_TASKS[task]:
                failures.append("Numerical error")

    if task == "Due diligence risk scan":
        exp, got = row["expected_risks"], row["risks_identified"]
        if pd.isna(exp) or pd.isna(got) or exp == 0:
            failures.append("Missed risks")
        else:
            coverage_pct = round(100 * min(got, exp) / exp, 1)
            if coverage_pct < MIN_RISK_COVERAGE_PCT:
                failures.append("Missed risks")

    if pd.isna(row["reasoning_score"]) or row["reasoning_score"] < MIN_REASONING_SCORE:
        failures.append("Weak reasoning")

    return {"error_pct": error_pct, "risk_coverage_pct": coverage_pct, "passed": not failures,
            "failure_mode": failures[0] if failures else None}


def grade(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.assign(error_pct=pd.Series(dtype=float), risk_coverage_pct=pd.Series(dtype=float),
                         passed=pd.Series(dtype=bool), failure_mode=pd.Series(dtype=object))
    graded = df.apply(grade_case, axis=1, result_type="expand")
    return pd.concat([df, graded], axis=1)


def pass_rate(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Pass rate (%) and number of cases, grouped by the given columns."""
    if df.empty:
        return pd.DataFrame(columns=by + ["cases", "pass_rate_pct"])
    out = df.groupby(by)["passed"].agg(cases="count", passed="sum").reset_index()
    out["pass_rate_pct"] = (100 * out["passed"] / out["cases"]).round(1)
    return out.drop(columns="passed")


def failure_taxonomy(df: pd.DataFrame) -> pd.DataFrame:
    """Count of failed cases per agent and failure mode."""
    failed = df[~df["passed"]]
    if failed.empty:
        return pd.DataFrame(columns=["agent", "failure_mode", "cases"])
    return (failed.groupby(["agent", "failure_mode"]).size().reset_index(name="cases")
            .sort_values(["agent", "cases"], ascending=[True, False]).reset_index(drop=True))


def hallucination_rate(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    out = df.groupby(by)["hallucination"].agg(cases="count", hallucinations="sum").reset_index()
    out["hallucination_rate_pct"] = (100 * out["hallucinations"] / out["cases"]).round(1)
    return out


def paired_comparison(df: pd.DataFrame, baseline: str, candidate: str) -> dict:
    """Compare two agents on the same test cases: improvements and regressions."""
    a = df[df["agent"] == baseline].set_index("case_id")["passed"]
    b = df[df["agent"] == candidate].set_index("case_id")["passed"]
    common = a.index.intersection(b.index)
    a, b = a[common], b[common]
    return {
        "cases": int(len(common)),
        "baseline_pass_pct": round(100 * float(a.mean()), 1) if len(common) else None,
        "candidate_pass_pct": round(100 * float(b.mean()), 1) if len(common) else None,
        "fixed": sorted(common[(~a) & b].tolist()),        # failed before, pass now
        "regressions": sorted(common[a & (~b)].tolist()),  # passed before, fail now
    }
