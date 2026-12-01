# Due Diligence Checklist and Red-Flag Rules

## 1. Automated first-pass red flags (`src/diligence.py`)

| Area | Rule | Why it matters |
|---|---|---|
| Customer concentration | Top customer > 25% of revenue | Loss of one account can break the investment case |
| Retention | Net revenue retention < 100% | Existing customers are shrinking; growth depends on new logos |
| Cash burn | EBITDA margin < -20% | Funding needs post-close; integration may be harder |
| Unit economics | Gross margin < 60% | Services-heavy model; lower multiple justified |
| Price | Asking EV > 30% above comps fair value | Overpaying risk; consider earn-outs or structure |
| Diligence ratings | Any category rated 4 or 5 out of 5 | Specialist workstream flagged a material issue |

## 2. Weighted risk score (1 = low, 5 = high)
Financial 25% · Commercial 25% · Technology 20% · Legal 15% · Integration 15%.

## 3. Workstream checklist

**Financial**
- Quality of earnings: revenue recognition, one-offs, EBITDA adjustments
- Monthly cohort and churn analysis; ARR bridge
- Working capital normalization and net debt items

**Commercial**
- Top 10 customer calls; contract terms, renewal dates, change-of-control clauses
- Pipeline quality and win rates; pricing power
- Market size and competitive positioning

**Technology**
- Architecture, scalability and technical debt review
- Security posture, incidents, certifications (SOC 2, ISO 27001)
- Data rights: ownership and permitted use of customer data, especially for AI products

**Legal**
- IP ownership and open-source licence compliance
- Litigation, regulatory exposure, data-privacy compliance (GDPR, LGPD, LFPDPPP)

**Integration**
- Key-person retention plan
- Product and go-to-market overlap; synergy case and integration costs
- 100-day post-merger integration plan
