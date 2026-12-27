# Assumptions

Every financial simplification is recorded here. All figures are illustrative.

## Set by the specification

- Single currency (EUR).
- No Class F and no refinancing.
- Loans pay interest quarterly, on Act/360.
- 12 quarters: 8 of reinvestment and 4 of amortisation, then the portfolio is sold at market price.
- Transition thresholds, recoveries and prices are illustrative, not taken from any rating agency.
- Settlement delay distributions are expert opinion, not data.

## Open questions

These rules are not decided yet. Nothing in the engine may depend on them until the author decides.

### Before the hand-built case

1. Do purchases wait until the coverage tests have been cured with principal?
2. Cure amounts for the reinvestment test and for the IC tests.
3. Which test must sit exactly at its trigger after a cure, when several fail together?
4. Where the incentive fee and unpaid subordinated fees sit in the principal waterfall and in the final liquidation.
5. Par balance used as the fee base.
6. Does interest on deferred interest count as current interest in the IC test?
7. When the test inputs are measured.
8. Euribor path, and whether the 0% floor also applies to the notes.
9. Rounding and the tolerance behind "to the cent".
10. Interest in the quarter of a default or a sale.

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
