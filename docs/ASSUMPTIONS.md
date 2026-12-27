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

## Open questions

These rules are not decided yet. Nothing in the engine may depend on them until the author decides.

### Before Phase 1

11. Which CCC loans count as the excess, and how overlapping haircuts combine.
12. How unsettled purchases count in adjusted par.
13. Compounding and day count of the 12% IRR hurdle.

### Before Phase 3

14. Whether the scenarios may lose their effect as asset correlation approaches zero.
15. Whether the 65% recovery is an average over the factor or over realised defaults.
16. Treatment of defaults whose recovery falls after the final quarter.
17. Whether to include loans maturing during the session.
18. Settlement targets, delayed compensation and trade dates within a quarter.
