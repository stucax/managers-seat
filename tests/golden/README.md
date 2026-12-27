# Hand-built case

A small CLO worked out in Excel, line by line. The engine reproduces it to the cent: see `tests/test_golden.py`.

It has 3 classes and subordinated notes, 10 loans and 4 quarters. Loan 10 defaults in Q2, the Class C test fails, and the cure takes both interest and principal. The portfolio is sold in Q4.

- `hand_case.xlsx`: the workbook, with live formulas. Start with the `Guide` and `Story` sheets.
- `hand_case.csv`: the values of its `Export` sheet, for the tests to read. Amounts are in euros and ratios are fractions. If the workbook changes, export this file again.

It follows [SPEC.md](../../SPEC.md) and [ASSUMPTIONS.md](../../docs/ASSUMPTIONS.md).

## How far to trust it

Claude built the workbook before the engine existed. The main figures were recalculated separately with exact fractions and agree to the cent. That catches slips in the formulas, but not a rule that was misunderstood from the start, so it does not replace a review by a CLO professional.

The case does not cover deferred interest, failing A/B or IC tests, cash kept by the reinvestment test, CCC excess, loan purchases or the incentive fee. Except for loan purchases, which come in Phase 3, those have their own tests in `tests/test_waterfall.py` and `tests/test_coverage.py`.
