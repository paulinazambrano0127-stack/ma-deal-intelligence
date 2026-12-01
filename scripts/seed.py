"""Generate the demo dataset for the M&A Deal Intelligence & AI Evaluation dashboard.

Creates:
  * 24 fictional technology acquisition targets with financials and diligence ratings
  * 60 evaluation test cases, each answered by two AI agents (baseline vs candidate)

Usage:
    python scripts/seed.py                 # writes sql/seed.sql
    python scripts/seed.py --email x@y.com # seed for another demo user

All companies are fictional. Any resemblance to real companies is coincidental.
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import ai_eval, diligence, valuation  # noqa: E402

SEED = 11
AGENTS = ("Agent v1 (baseline)", "Agent v2 (candidate)")

COMPANIES = {
    "AI tooling": ["Ceibo AI", "Promptwise Labs", "Vantor Labs", "Kestrel Reasoning", "Lumenstack"],
    "Data infrastructure": ["Andesite Data", "Quarrytrail Analytics", "Nimbusgate", "Riverbend Pipelines",
                            "Solstice Warehouse"],
    "Cybersecurity": ["Patagon Secure", "Cobaltine Security", "Ironvale Identity", "Sentrybird"],
    "Fintech infrastructure": ["Quetzal Pay", "Brightwell Ledger", "Tumbaga Rails", "Orbe Treasury"],
    "Vertical SaaS": ["Orchardline Health", "Copperleaf Logistics Cloud", "Maizal Agritech", "Aula Campus",
                      "Fieldnote Construction", "Harborview Legal"],
}
BUSINESS_MODELS = {
    "AI tooling": ["Usage-based API", "B2B SaaS subscription"],
    "Data infrastructure": ["Usage-based platform", "Data licensing", "B2B SaaS subscription"],
    "Cybersecurity": ["B2B SaaS subscription", "Managed service + software"],
    "Fintech infrastructure": ["Transaction fees", "Usage-based API"],
    "Vertical SaaS": ["B2B SaaS subscription", "Software + payments"],
}
COUNTRIES = ["Mexico", "Brazil", "Colombia", "Chile", "Argentina", "United States", "Spain", "Canada"]
STAGES = (["Screening"] * 6 + ["Initial review"] * 5 + ["Due diligence"] * 5 + ["IC approval"] * 2
          + ["Signed"] + ["Closed"] * 2 + ["Passed"] * 3)

PROMPTS = {
    "Valuation (comps)": "Estimate enterprise value of {c} using trading comparables",
    "DCF review": "Build a 5-year DCF for {c} (WACC 12%, g 3%) and report enterprise value",
    "Financial statement analysis": "Compute LTM EBITDA for {c} from the income statement provided",
    "Due diligence risk scan": "Identify the key commercial and financial risks for {c}",
    "Investment memo summary": "Summarize the investment thesis and key risks of {c} for the IC",
}
NOTES = {
    None: ["Correct figures and clear, well-structured rationale.",
           "Accurate; assumptions stated explicitly.",
           "Meets rubric; could cite sources more precisely."],
    "Hallucinated fact": ["Cited a customer contract that is not in the data room.",
                          "Invented a prior funding round valuation.",
                          "Stated a revenue figure that does not match the provided financials."],
    "Numerical error": ["Used a consumer-software peer set, inflating the multiple.",
                        "Applied the multiple to ARR instead of LTM revenue.",
                        "Discounted cash flows with the wrong period count.",
                        "Added back stock compensation twice in EBITDA."],
    "Missed risks": ["Missed customer concentration risk.",
                     "Did not flag net revenue retention below 100%.",
                     "Ignored cash burn and runway."],
    "Weak reasoning": ["Recommendation not supported by the analysis.",
                       "Conclusions listed without explaining the drivers.",
                       "Generic text; not specific to the target."],
}


def build_targets(rnd: random.Random) -> list[dict]:
    names = [(s, n) for s, ns in COMPANIES.items() for n in ns]
    stages = STAGES[:]
    rnd.shuffle(stages)
    targets = []
    for i, ((sector, name), stage) in enumerate(zip(names, stages), start=1):
        growth = round(rnd.uniform(8, 75), 1)
        margin = round(rnd.uniform(-35, 28) - (growth - 40) * 0.25, 1)   # fast growers burn more
        revenue = round(rnd.uniform(6, 120), 1)
        row = {
            "target_id": f"T-{i:02d}", "company": name, "sector": sector,
            "hq_country": rnd.choice(COUNTRIES), "business_model": rnd.choice(BUSINESS_MODELS[sector]),
            "deal_type": rnd.choices(["Acquisition", "Minority investment", "Strategic partnership"], [70, 20, 10])[0],
            "stage": stage, "revenue_ltm_musd": revenue, "revenue_growth_pct": growth,
            "gross_margin_pct": round(rnd.uniform(52, 86), 1), "ebitda_margin_pct": margin,
            "nrr_pct": round(rnd.uniform(92, 135), 1), "top_customer_pct": round(rnd.choice(
                [rnd.uniform(4, 15), rnd.uniform(4, 15), rnd.uniform(15, 45)]), 1),
            "customers": rnd.randint(25, 2500), "employees": int(revenue * rnd.uniform(3, 7)),
            "strategic_fit": rnd.choices([1, 2, 3, 4, 5], [5, 15, 30, 35, 15])[0],
        }
        fair = valuation.comps_valuation(revenue, sector, growth, margin)["ev_mid"]
        row["asking_ev_musd"] = round(fair * (1 + rnd.gauss(0.12, 0.2)), 1)
        for cat in diligence.RISK_CATEGORIES:
            row[f"risk_{cat}"] = rnd.choices([1, 2, 3, 4, 5], [15, 35, 30, 15, 5])[0]
        targets.append(row)
    return targets


def _agent_answer(rnd: random.Random, agent: str, task: str, difficulty: str, target: dict) -> dict:
    v2 = agent == AGENTS[1]
    hard = difficulty == "Hard"
    halluc_p = (0.22 if task == "Investment memo summary" else 0.03) if v2 else 0.08
    ans = {"hallucination": rnd.random() < halluc_p + (0.04 if hard else 0)}

    expected = None
    if task == "Valuation (comps)":
        expected = valuation.comps_valuation(target["revenue_ltm_musd"], target["sector"],
                                             target["revenue_growth_pct"], target["ebitda_margin_pct"])["ev_mid"]
    elif task == "DCF review":
        expected = valuation.dcf(target["revenue_ltm_musd"], target["revenue_growth_pct"],
                                 target["ebitda_margin_pct"])["enterprise_value"]
    elif task == "Financial statement analysis":
        expected = round(target["revenue_ltm_musd"] * target["ebitda_margin_pct"] / 100, 1)
        if abs(expected) < 0.5:
            expected = 0.5
    if expected is not None:
        sd = (4.0 if task == "Financial statement analysis" else 12.0) if not v2 else \
             (2.5 if task == "Financial statement analysis" else 7.0)
        sd += (6.0 if hard else 0) if task != "Financial statement analysis" else (2.0 if hard else 0)
        err = rnd.gauss(0, sd) / 100
        ans.update(expected_value_musd=expected, agent_value_musd=round(expected * (1 + err), 1))
    else:
        ans.update(expected_value_musd=None, agent_value_musd=None)

    if task == "Due diligence risk scan":
        exp_risks = max(len(diligence.red_flags(target)), 2)
        cov = rnd.gauss(0.86 if v2 else 0.72, 0.15) - (0.15 if hard else 0)
        ans.update(expected_risks=exp_risks, risks_identified=max(0, min(exp_risks, round(exp_risks * cov))))
    else:
        ans.update(expected_risks=None, risks_identified=None)

    weights = [8, 27, 42, 23] if v2 else [18, 34, 32, 16]
    ans["reasoning_score"] = rnd.choices([2, 3, 4, 5], weights)[0] - (1 if hard and rnd.random() < 0.3 else 0)
    return ans


def build_cases(rnd: random.Random, targets: list[dict], n: int = 60) -> list[dict]:
    tasks = (["Valuation (comps)"] * 14 + ["DCF review"] * 10 + ["Financial statement analysis"] * 12
             + ["Due diligence risk scan"] * 14 + ["Investment memo summary"] * 10)
    rows = []
    for i, task in enumerate(tasks[:n], start=1):
        target = rnd.choice(targets)
        difficulty = rnd.choices(ai_eval.DIFFICULTY_ORDER, [35, 40, 25])[0]
        for agent in AGENTS:
            row = {"case_id": f"EV-{i:03d}", "agent": agent, "task_type": task, "difficulty": difficulty,
                   "target_id": target["target_id"], "prompt_summary": PROMPTS[task].format(c=target["company"])}
            row.update(_agent_answer(rnd, agent, task, difficulty, target))
            mode = ai_eval.grade_case(row)["failure_mode"]
            row["grader_notes"] = rnd.choice(NOTES[mode])
            rows.append(row)
    return rows


# ---------------------------------------------------------------- SQL output
TARGET_COLS = [("target_id", "text"), ("company", "text"), ("sector", "text"), ("hq_country", "text"),
               ("business_model", "text"), ("deal_type", "text"), ("stage", "text"),
               ("revenue_ltm_musd", "numeric"), ("revenue_growth_pct", "numeric"), ("gross_margin_pct", "numeric"),
               ("ebitda_margin_pct", "numeric"), ("nrr_pct", "numeric"), ("top_customer_pct", "numeric"),
               ("customers", "int"), ("employees", "int"), ("strategic_fit", "int"), ("asking_ev_musd", "numeric"),
               ("risk_financial", "int"), ("risk_commercial", "int"), ("risk_technology", "int"),
               ("risk_legal", "int"), ("risk_integration", "int")]
CASE_COLS = [("case_id", "text"), ("agent", "text"), ("task_type", "text"), ("difficulty", "text"),
             ("target_id", "text"), ("prompt_summary", "text"), ("expected_value_musd", "numeric"),
             ("agent_value_musd", "numeric"), ("expected_risks", "int"), ("risks_identified", "int"),
             ("reasoning_score", "int"), ("hallucination", "boolean"), ("grader_notes", "text")]


def _lit(v, cast):
    if v is None:
        return f"null::{cast}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def _insert(table, cols, rows, email):
    names = ", ".join(c for c, _ in cols)
    values = ",\n    ".join("(" + ", ".join(_lit(r[c], t) for c, t in cols) + ")" for r in rows)
    return (f"insert into public.{table} (user_id, {names})\nselect u.id, v.*\n"
            f"from (select id from auth.users where email = '{email}') u,\n(values\n    {values}\n) as v({names});\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--email", default="demo@ejemplo.com")
    p.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "sql" / "seed.sql"))
    args = p.parse_args()
    rnd = random.Random(SEED)
    targets = build_targets(rnd)
    cases = build_cases(rnd, targets)
    uid = f"(select id from auth.users where email = '{args.email}')"
    sql = ("-- Demo data for the M&A Deal Intelligence & AI Evaluation dashboard (generated by scripts/seed.py)\n"
           "-- Run AFTER schema.sql: Supabase > SQL Editor > New query > paste > Run\n\n"
           f"delete from public.ai_eval_cases where user_id = {uid};\n"
           f"delete from public.ma_targets where user_id = {uid};\n\n"
           + _insert("ma_targets", TARGET_COLS, targets, args.email) + "\n"
           + _insert("ai_eval_cases", CASE_COLS, cases, args.email))
    Path(args.out).write_text(sql, encoding="utf-8")
    print(f"Wrote {len(targets)} targets and {len(cases)} evaluation rows to {args.out}")


if __name__ == "__main__":
    main()
