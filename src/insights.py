"""Loading helpers, headline KPIs and plain-language insights for stakeholders."""

from __future__ import annotations

import pandas as pd

from src import ai_eval, diligence

TARGET_COLUMNS = [
    "target_id", "company", "sector", "hq_country", "business_model", "deal_type", "stage",
    "revenue_ltm_musd", "revenue_growth_pct", "gross_margin_pct", "ebitda_margin_pct", "nrr_pct",
    "top_customer_pct", "customers", "employees", "strategic_fit", "asking_ev_musd",
    "risk_financial", "risk_commercial", "risk_technology", "risk_legal", "risk_integration",
]
NUMERIC = TARGET_COLUMNS[7:]
BASELINE, CANDIDATE = "Agent v1 (baseline)", "Agent v2 (candidate)"


def targets_frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=TARGET_COLUMNS) if not rows else pd.DataFrame(rows)
    missing = set(TARGET_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = df[TARGET_COLUMNS].copy()
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c]).astype(float)
    return df


def deal_kpis(targets: pd.DataFrame) -> dict:
    active = targets[targets["stage"].isin(diligence.ACTIVE_STAGES)]
    return {
        "active_targets": int(len(active)),
        "in_due_diligence": int((targets["stage"] == "Due diligence").sum()),
        "pipeline_asking_ev_musd": round(float(active["asking_ev_musd"].sum()), 1),
        "median_multiple": round(float(active["implied_multiple"].median()), 1) if len(active) else None,
        "overpriced_targets": int((active["price_gap_pct"] > diligence.PREMIUM_LIMIT_PCT).sum()),
    }


def ai_kpis(cases: pd.DataFrame) -> dict:
    out = {}
    for label, agent in [("baseline", BASELINE), ("candidate", CANDIDATE)]:
        sub = cases[cases["agent"] == agent]
        out[f"{label}_pass_pct"] = round(100 * float(sub["passed"].mean()), 1) if len(sub) else None
        out[f"{label}_hallucination_pct"] = round(100 * float(sub["hallucination"].mean()), 1) if len(sub) else None
    return out


def deal_insights(targets: pd.DataFrame) -> list[str]:
    if targets.empty:
        return ["No targets for the selected filters."]
    out = []
    active = targets[targets["stage"].isin(diligence.ACTIVE_STAGES)]

    fair_priced = active[active["price_gap_pct"] <= diligence.PREMIUM_LIMIT_PCT]
    top = fair_priced.sort_values("attractiveness", ascending=False).head(3)
    if len(top):
        names = ", ".join(f"{r.company} ({r.attractiveness:.0f})" for r in top.itertuples())
        out.append(f"Highest-scoring active targets with a reasonable asking price: {names}. "
                   f"Prioritize them for the next IC discussion.")

    pricey = active[active["price_gap_pct"] > diligence.PREMIUM_LIMIT_PCT].sort_values("price_gap_pct", ascending=False)
    if len(pricey):
        names = ", ".join(f"{r.company} (+{r.price_gap_pct:.0f}%)" for r in pricey.itertuples())
        out.append(f"{len(pricey)} active target(s) ask more than {diligence.PREMIUM_LIMIT_PCT}% above comps-based "
                   f"fair value: {names}. Negotiate price or structure (earn-outs) before proceeding.")

    flags = active["red_flags"].explode().dropna()
    if len(flags):
        themes = flags.str.split(":| \\(").str[0].str.replace(r"High (\w+) risk rated in diligence",
                                                               r"High \1 risk", regex=True)
        theme, count = themes.value_counts().index[0], int(themes.value_counts().iloc[0])
        out.append(f"Most common red flag in the active pipeline: {theme.lower()} ({count} targets). "
                   f"Add it to the standard diligence request list.")

    passed = targets[targets["stage"] == "Passed"].sort_values("attractiveness", ascending=False)
    if len(passed) and len(active) and passed["attractiveness"].iloc[0] > active["attractiveness"].median():
        r = passed.iloc[0]
        out.append(f"{r['company']} was passed on but scores {r['attractiveness']:.0f}, above the active "
                   f"pipeline median. Consider revisiting if the original concerns have changed.")
    return out or ["No significant findings for the selected filters."]


def ai_insights(cases: pd.DataFrame) -> list[str]:
    if cases.empty:
        return ["No evaluation cases for the selected filters."]
    out = []
    pc = ai_eval.paired_comparison(cases, BASELINE, CANDIDATE)
    if pc["cases"]:
        delta = pc["candidate_pass_pct"] - pc["baseline_pass_pct"]
        out.append(f"On the same {pc['cases']} test cases, the candidate agent passes {pc['candidate_pass_pct']:.0f}% "
                   f"vs {pc['baseline_pass_pct']:.0f}% for the baseline ({delta:+.0f} pts): "
                   f"{len(pc['fixed'])} cases fixed, {len(pc['regressions'])} regressions to review.")

    hr = ai_eval.hallucination_rate(cases, ["agent", "task_type"])
    piv = hr.pivot(index="task_type", columns="agent", values="hallucination_rate_pct")
    if {BASELINE, CANDIDATE} <= set(piv.columns):
        worse = (piv[CANDIDATE] - piv[BASELINE]).sort_values(ascending=False)
        if len(worse) and worse.iloc[0] >= 5:
            task = worse.index[0]
            out.append(f"Risk: hallucinations in '{task}' rose from {piv.loc[task, BASELINE]:.0f}% to "
                       f"{piv.loc[task, CANDIDATE]:.0f}% with the candidate. Require source citations and human "
                       f"review before using it for IC-facing documents.")

    cand = cases[cases["agent"] == CANDIDATE]
    if len(cand):
        by_task = ai_eval.pass_rate(cand, ["task_type"]).sort_values("pass_rate_pct")
        weakest = by_task.iloc[0]
        out.append(f"Weakest task for the candidate: '{weakest['task_type']}' ({weakest['pass_rate_pct']:.0f}% pass "
                   f"rate). Add more test cases and targeted instructions for this workflow.")
        by_diff = ai_eval.pass_rate(cand, ["difficulty"]).set_index("difficulty")["pass_rate_pct"]
        if {"Easy", "Hard"} <= set(by_diff.index) and by_diff["Easy"] - by_diff["Hard"] >= 15:
            out.append(f"Performance drops on hard cases ({by_diff['Hard']:.0f}% vs {by_diff['Easy']:.0f}% on easy "
                       f"ones). Expand the benchmark with more complex, multi-step deal scenarios.")
    return out or ["No significant findings for the selected filters."]
