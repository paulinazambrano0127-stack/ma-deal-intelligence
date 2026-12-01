# Data Dictionary

Database: Supabase (PostgreSQL). Both tables use Row Level Security: users only read and insert their own rows.
All companies and evaluation cases are fictional / synthetic.

## Table `ma_targets`

| Column | Type | Description |
|---|---|---|
| target_id | text | Target identifier, e.g. `T-07` |
| company | text | Company name (fictional) |
| sector | text | AI tooling, Data infrastructure, Cybersecurity, Fintech infrastructure, Vertical SaaS |
| hq_country | text | Headquarters country |
| business_model | text | e.g. B2B SaaS subscription, Usage-based API, Transaction fees |
| deal_type | text | Acquisition, Minority investment, Strategic partnership |
| stage | text | Screening → Initial review → Due diligence → IC approval → Signed → Closed, or Passed |
| revenue_ltm_musd | numeric | Last-twelve-months revenue, USD m |
| revenue_growth_pct | numeric | Year-over-year revenue growth, % |
| gross_margin_pct | numeric | Gross margin, % |
| ebitda_margin_pct | numeric | EBITDA margin, % (negative = burning cash) |
| nrr_pct | numeric | Net revenue retention, % |
| top_customer_pct | numeric | Largest customer as % of revenue |
| customers / employees | integer | Counts |
| strategic_fit | integer | 1-5, set by the corporate development team |
| asking_ev_musd | numeric | Seller's asking enterprise value, USD m |
| risk_financial ... risk_integration | integer | Diligence workstream ratings, 1 (low) - 5 (high) |

## Table `ai_eval_cases` (one row per test case and agent)

| Column | Type | Description |
|---|---|---|
| case_id | text | Test case id; the same id is answered by both agents |
| agent | text | `Agent v1 (baseline)` or `Agent v2 (candidate)` |
| task_type | text | Valuation (comps), DCF review, Financial statement analysis, Due diligence risk scan, Investment memo summary |
| difficulty | text | Easy, Medium, Hard |
| target_id | text | Target the task refers to |
| prompt_summary | text | Short description of the task given to the agent |
| expected_value_musd | numeric | Ground truth for numeric tasks |
| agent_value_musd | numeric | Value produced by the agent |
| expected_risks | integer | Number of risks the agent should identify (diligence tasks) |
| risks_identified | integer | Number of expected risks the agent found |
| reasoning_score | integer | Reviewer score, 1-5 |
| hallucination | boolean | Agent stated a fact not supported by the provided data |
| grader_notes | text | Reviewer comment |

## Derived fields (calculated in Python, not stored)
`implied_multiple`, `ev_low / ev_mid / ev_high`, `price_gap_pct`, `rule_of_40`, `risk_score`, `red_flags`,
`attractiveness` (see `docs/valuation-methodology.md`); `error_pct`, `risk_coverage_pct`, `passed`,
`failure_mode` (see `docs/ai-evaluation-framework.md`).
