# Valuation Methodology

All amounts in USD millions. Implemented in `src/valuation.py` and covered by `tests/test_valuation.py`.

## 1. Trading comparables

**Step 1. Sector base multiple (EV / LTM revenue)**

| Sector | Base multiple |
|---|---|
| AI tooling | 9.0x |
| Cybersecurity | 8.0x |
| Data infrastructure | 7.5x |
| Fintech infrastructure | 6.0x |
| Vertical SaaS | 5.0x |

These are illustrative benchmarks for private software targets in the demo. In a live mandate they would be
replaced by a curated public and precedent-transaction peer set (CapIQ, PitchBook).

**Step 2. Quality adjustment (Rule of 40)**

`Rule of 40 = revenue growth % + EBITDA margin %`

`Adjusted multiple = base x (1 + 2% x (Rule of 40 - 40))`, bounded between 0.4x and 2.0x the base,
so that one extreme metric cannot drive an unrealistic valuation.

**Step 3. Range**

`Fair value mid = adjusted multiple x LTM revenue`, with a **low / high range of -/+ 15%**.

**Price gap** = asking EV / fair value mid - 1. Targets above **+30%** are flagged as overpriced.

## 2. Discounted cash flow (5-year, unlevered)

| Item | Assumption (defaults, adjustable in the app) |
|---|---|
| Revenue growth | Fades linearly from current growth to terminal growth by year 5 |
| EBITDA margin | Moves linearly from current margin to a 25% target margin by year 5 |
| Taxes | 25% of EBITDA, only when EBITDA is positive |
| Reinvestment (capex + working capital) | 4% of revenue |
| WACC | 12% |
| Terminal growth | 3% (Gordon growth model) |

`Unlevered FCF = EBITDA - taxes - reinvestment`
`EV = sum of PV(FCF) + PV(terminal value)`, where `TV = FCF(year 5) x (1 + g) / (WACC - g)`.

The app shows the projection table, the share of EV that comes from the terminal value, and a
**WACC x terminal growth sensitivity table**.

## 3. Reading comps vs DCF
For high-growth, loss-making targets, the DCF is usually **below** comps: the 5-year forecast captures little of
the profit, and most value sits in the terminal value. A large gap is not an error; it shows how much future
growth the market multiple is pricing in, which the deal case must justify. The IC memo states this explicitly.

## 4. Screening score (0-100)

| Lens | Weight | Scale |
|---|---|---|
| Strategic fit | 30% | 1-5 rating mapped to 0-100 |
| Business quality | 25% | Rule of 40: 0 at <= 0, 100 at >= 60 |
| Valuation | 20% | 100 at a 30%+ discount, 0 at a 50%+ premium |
| Diligence risk | 25% | 100 at risk score 1, 0 at risk score 5 |
