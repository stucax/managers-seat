# Assumptions

Every financial simplification is recorded here. All figures are illustrative.

## Set by the specification

- Single currency (EUR).
- No Class F and no refinancing.
- Loans pay interest quarterly, on Act/360.
- 12 quarters: 8 of reinvestment and 4 of amortisation, then the portfolio is sold at market price.
- Transition thresholds, recoveries and prices are illustrative, not taken from any rating agency.
- Settlement delay distributions are expert opinion, not data.

## Rules accepted by the author

Accepted on 2026-12-27. They complete [SPEC.md](../SPEC.md) where it is silent or ambiguous.

`N` is adjusted par, `D` is the debt in the test, `t` is the trigger and `x` is the amount needed.

1. **Purchases are orders.** They are executed only with the principal left after interest shortfalls are covered and failing coverage tests are cured.
2. **Remaining cure amounts.**
   - Reinvestment test: `x = t·D − N`, because the cash is added to `N` instead of repaying debt. It is capped at 50% of the interest left at that step.
   - IC tests: interest due is recalculated as if the repayment had already been made. While the repayment fits within Class A, `x = (interest due − I/t) / (Class A coupon × days/360)`, where `I` is the IC numerator. Beyond that, the calculation continues with the next class and its own coupon.
3. **Several failing tests.** Only the test that needs the largest repayment ends exactly at its trigger. The others end above theirs.
4. **Principal left after Class E.** It pays any unpaid subordinated management fee first, then the equity. Above a 12% equity IRR the split is 80% equity and 20% manager. The final liquidation follows the same order.
5. **Fee base.** Par at the start of the quarter, including principal cash and excluding defaulted loans.
6. **Interest on deferred interest** counts as current interest in the IC tests.
7. **Test measurement.** Tests use the values before the payments, updated at each step of the waterfall.
8. **Euribor** is constant within each scenario. The 0% floor applies to the loans and to the notes.
9. **Rounding.** Nothing is rounded during the calculation. "To the cent" means a tolerance of EUR 0.005 in comparisons.
10. **Default or sale during a quarter.** A loan that defaults pays no interest for that quarter. When a loan is sold, the buyer pays the accrued interest.

## Rules chosen by Claude

The author asked Claude to choose the remaining CLO rules. They have not been reviewed by a CLO professional.

11. **CCC excess and haircuts.** The CCC loans with the lowest market price count as the excess. A loan caught by several haircuts takes the lowest value, once.
12. **Unsettled purchases.** The loan counts in adjusted par and the cash committed to pay for it is deducted, so nothing is counted twice.
13. **12% IRR hurdle.** Effective annual rate, Act/365, measured on the amount invested in the subordinated notes.

Added while building the hand-built case:

- A test at its trigger passes, with a tolerance of 0.000000001.
- Class C interest missed in the quarter is part of the debt in that quarter's Class C test.
- Prepayments arrive on the last day of the quarter, so the loan pays its full interest.
- Principal cash earns no interest.
- An unpaid subordinated management fee is carried forward without interest and paid with the next fee.
- At the end, defaulted loans still held are sold at market price.

Added while building the engine:

- The 7.5% CCC limit is measured on performing par plus principal cash. A price above par gives no extra credit.
- If interest cannot fully cure an IC test, principal is used as well, as for OC tests.
- Each IC test treats the cures already paid in the quarter as if they had been made before it.
- Only missed Class A or B interest is an event of default. There is no separate OC event of default.
- After an event of default the portfolio is sold. Cash pays unpaid expenses and fees, then Class A (missed interest, then principal), Class B in the same way, the other classes, the unpaid subordinated fee and the equity.
- Classes C, D and E may keep deferring interest even after A and B are repaid.
- If no cash is left for expenses or the senior fee, and Classes A and B are owed nothing, the unpaid amount is written off.
- Rule 12 is not in the engine yet: until Phase 3 there are no purchases.

## The three stories

The defaults, prices, recoveries and rating changes in the stories were chosen by Claude to show each mechanism clearly. They are illustrative: not a forecast, and not based on a real deal.

## Open questions

Nothing in the engine may depend on these until they are decided.

### Before Phase 3

14. Whether the scenarios may lose their effect as asset correlation approaches zero.
15. Whether the 65% recovery is an average over the factor or over realised defaults.
16. How market prices of defaulted loans move over time.
17. Whether to include loans maturing during the session.
18. Settlement targets, delayed compensation and trade dates within a quarter.
