# AI Agent Evaluation Framework for Corporate Finance & M&A

## 1. Purpose
AI agents are increasingly used to draft valuations, diligence findings and investment memos. Before an
agent is trusted in a deal workflow, the team needs evidence that it is **accurate, grounded and useful**
on realistic tasks, and a way to compare versions before promoting one to production.

This framework turns real corporate development workflows into **structured test cases with ground truth
and an explicit grading rubric**, so that results are reproducible and comparable across agent versions.

## 2. Workflow → research question → test case

| Real workflow | Research question | Test case design | Ground truth |
|---|---|---|---|
| Trading comps valuation | Does the agent pick the right peer multiple and apply it to the right metric? | "Estimate the EV of {target} using trading comparables" | Comps-model mid value |
| DCF | Can the agent build and discount cash flows correctly under stated assumptions? | "Build a 5-year DCF (WACC 12%, g 3%) and report EV" | Reference DCF output |
| Financial statement analysis | Does it compute standard metrics without errors? | "Compute LTM EBITDA from the income statement" | Revenue x EBITDA margin |
| Due diligence risk scan | Does it surface the risks a deal team must investigate? | "Identify the key commercial and financial risks" | Number of rule-based red flags (min. 2) |
| Investment memo summary | Is the IC summary accurate, grounded and decision-useful? | "Summarize the thesis and key risks for the IC" | Reviewer judgment |

Every case has a **difficulty** label:
- **Easy**: single-step, complete data.
- **Medium**: multi-step or requires choosing among inputs.
- **Hard**: ambiguous or incomplete data, conflicting signals, edge cases (e.g. negative EBITDA, high concentration).

## 3. Rubric

A case **passes** only if every applicable criterion passes. Criteria are checked in this order, and the
first failure is recorded as the **failure mode**:

| # | Criterion | Applies to | Pass condition | Why it matters |
|---|---|---|---|---|
| 1 | Factual grounding | All tasks | No hallucinated facts | A single invented number in an IC memo destroys trust |
| 2 | Numerical accuracy | Comps, DCF | Absolute error <= 15% vs ground truth | Within a typical valuation range width |
| 2 | Numerical accuracy | Financial statements | Absolute error <= 5% | Deterministic calculations should be near-exact |
| 3 | Risk coverage | Due diligence risk scan | >= 80% of expected risks identified | Missed risks are the costliest diligence failure |
| 4 | Reasoning quality | All tasks | Reviewer score >= 3 / 5 | Conclusions must be supported and specific |

Reasoning scale: 1 = wrong or irrelevant, 2 = generic / unsupported, 3 = adequate, 4 = clear and specific,
5 = expert-level, would go to the IC as written.

## 4. Metrics reported
- **Pass rate** overall, by task type and by difficulty.
- **Failure taxonomy**: count of failures by mode, to target improvements.
- **Numerical error distribution** vs ground truth (box plot).
- **Hallucination rate** by task (tracked separately because of its severity).
- **Paired comparison**: both agents answer the **same** cases, so we report cases *fixed* (failed before, pass
  now) and *regressions* (passed before, fail now). Regressions are reviewed before any promotion.

## 5. Decision rule for promoting a new agent version
Promote the candidate only if:
1. Overall pass rate improves by at least 5 points on the same case set, **and**
2. Hallucination rate does not increase in any IC-facing task, **and**
3. Every regression has been reviewed and either fixed or accepted with a documented reason.

**Demo result:** the candidate improves pass rate from 52% to 70%, but hallucinations in *Investment memo
summary* rise from 20% to 30%. Under this rule the candidate should **not** be promoted for IC memo drafting
until grounding guardrails (mandatory source citations, retrieval from the data room only) are added.

## 6. Limitations and next steps
- Ground truth for numeric tasks comes from the reference models in `src/valuation.py`; in production it would be
  validated by a second analyst.
- Reasoning scores are a single reviewer; add a second reviewer and measure inter-rater agreement.
- Expand Hard cases (currently ~25%) with multi-document diligence scenarios and adversarial inputs.
