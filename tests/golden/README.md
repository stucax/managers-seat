# Hand-built case

The author builds this small CLO in Excel, without using the engine. In Phase 1 the engine must reproduce it to the cent.

The workbook follows [SPEC.md](../../SPEC.md) and rules 1 to 10 in [ASSUMPTIONS.md](../../docs/ASSUMPTIONS.md). Keep the case away from open questions 11 to 13: no CCC excess, no unsettled purchases and an equity IRR that stays below 12%.

## What the workbook must contain

- [ ] 3 classes and subordinated notes, over 4 quarters.
- [ ] A few loans, so that every line can be checked by eye.
- [ ] One default, with the quarter in which it happens and its value in adjusted par.
- [ ] One coverage test that fails and is cured.
- [ ] At least one quarter in which every test passes, for comparison.
- [ ] All inputs in one sheet: balances, coupons, spreads, Euribor, days, triggers and fees.
- [ ] Live formulas, not pasted values.

## What to show for each quarter

- [ ] Interest collected and principal collected.
- [ ] Each step of the interest waterfall: amount due, amount paid, cash remaining.
- [ ] Each step of the principal waterfall, in the same way.
- [ ] Numerator, denominator, ratio and trigger of each test, before and after the cure.
- [ ] Opening and closing balance of each class, including deferred interest.
- [ ] A check that cash in equals cash out plus the change in cash.

## Files

- `hand_case.xlsx`: the workbook.
- `hand_case.csv`: the results, exported from the workbook, for the tests to read. One row per number, amounts in euros, a full stop as the decimal separator:

```csv
quarter,section,item,amount
1,interest_waterfall,class_a_interest_paid,0.00
```

The row above only shows the format; it is not an expected value.
