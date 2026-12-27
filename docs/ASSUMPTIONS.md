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
- Rule 12 applies from the day of the trade: the loan counts at par and its price has already left the cash.

## The three stories

The defaults, prices, recoveries and rating changes in the stories were chosen by Claude to show each mechanism clearly. They are illustrative: not a forecast, and not based on a real deal.

## The simulated world (Phase 3)

Chosen by Claude. All figures are illustrative.

14. **Scenarios and correlation.** A scenario moves the average of the common factor, so its effect would vanish with zero correlation. Asset correlation is therefore fixed at 20% in the game and is not a player choice.
15. **Recoveries.** The 65% is the average over the defaults that actually happen in normal times. Recoveries are lower when the economy is bad, and stay between 10% and 95%.
16. **Price of a defaulted loan.** It starts at a market guess of about 60%, lower under stress, and approaches the cash finally recovered over 4 quarters, discounted by 3% per quarter.
17. **Maturities.** All loans last longer than the 3 years of the game, so none matures. Early repayments are at par, at the end of the quarter.
18. **Settlement.** The target is 10 business days for par trades and 20 for distressed ones (price below 90%).
    - Until the loan arrives, the deal earns nothing on it.
    - If it arrives after the target, the deal receives the interest of the late days and pays Euribor on the price for the same days. Example: EUR 5m bought at 99, at Euribor 2% plus 4%, arriving on day 42 instead of day 14. Interest of 23,333.33 less funding of 7,700.00 gives compensation of 15,633.33.
    - Based on public law-firm descriptions of European (LMA) terms. It leaves out fees, the choice between trading with or without accrued interest, and negative rates.
    - Funds and pending KYC checks take longer. How much longer is an illustrative opinion, not data.
    - Sales settle at once, which favours the seller.
19. **Portfolio quality tests.** Four limits on the loans still paying, weighted by size:
    - Average rating score (WARF): at most 200. The score of a rating is its odds of a default within a year, in 10,000, from this game's own migration table: BB 12, B+ 32, B 88, B- 238, CCC 1,682. It is not any agency's scale.
    - Average margin (WAS): at least 3.60%.
    - Average years left (WAL): at most 5.50 at closing, falling by 0.25 each quarter. Real deals also let this limit fall as they age. Early repayments are not forecast.
    - Effective number of companies: at least 60. It is 1 divided by the sum of the squared shares, a simple public measure of concentration, in place of an agency's diversity score.
20. **Maintain or improve.** A purchase may not break a quality limit, or make a broken one worse. All the trades of a quarter are compared with the portfolio before them. Sales alone are always allowed. Real documents have more cases, such as trading between several sets of limits (a collateral quality matrix), which are left out.

Also:

- **Order of play.** The player trades at the start of the quarter, using the cash left after the previous payment date. This applies rule 1: that cash is what remains after shortfalls and cures.
- No purchases while an OC test fails at today's prices. IC tests are not checked at this point.
- Sales are always allowed. Purchases must respect the limits of 2.5% per company, 15% per sector and 7.5% in CCC, or leave an exceeded limit no worse.
- Loans on offer are EUR 7.5m, larger than the opening EUR 5m, so that three trades a quarter are enough to sell and still reinvest.
- "Losses to expect in a year" uses only the default odds of each rating over four quarters and a 35% loss. It ignores news and rating changes.
- "Owners" adds what they have received to what a sale of everything today would leave them, after repaying the lenders.
- A purchase is reduced to the cash available, with a minimum of EUR 1m.
- Selling or buying costs 0.4 points for loans near par, 1 point below 95 and 2 points below 80 or after a default.
- Prices depend on rating, margin, remaining life and market stress. They do not rise above 100.5, because borrowers can repay at par.
- The professional view shows every test as of today, before the coming quarter. Its interest coverage assumes that every loan held pays for the whole quarter, because the player does not know when a purchase will arrive.
- News mixes the coming quarter with noise: useful, but often wrong. In normal times, about 1 in 8 high-risk companies with bad news stops paying in the next quarter, and fewer than 1 in 100 without it.
- Headlines are invented. They give words to the hint and carry no extra information.
- A loan bought and lost in the same quarter pays no interest and no compensation.

The final report:

- **The automatic manager** sees only what the player sees. It sells CCC loans with bad news, sells B- loans with bad news if a trade is left, and buys the offers without bad news that pay most after expected losses. It is a reasonable opponent, not the best possible one.
- **The effect of a decision** is the cash the owners received, less what they would have received in the same game without that one trade. Later decisions stay when the rules still allow them. If the deal lasts longer without the trade, nothing more is done in the extra quarters.
- These effects do not add up to the total result, because trades affect each other. The timing of the cash is ignored.
- A decision is shown only when its effect is at least EUR 50,000.
- **The cost of slow deliveries** is the interest missed before each loan arrived, less the compensation. It counts the whole wait, also the normal one, and is measured for the deal: the owners bear most of it, but not always all.
- The comparison looks first at whether the lenders were all repaid, and then at the owners' return.

The short decisions:

- **Possible futures.** Each future keeps the past, today's prices and the news already published. The luck from the coming quarter on is drawn again, in a way that agrees with that news: a company with bad news stays more likely to fail. A loan that has already defaulted keeps its recovery.
- Both choices face the same 1,000 futures, and the automatic manager plays the rest of the game in both. The result therefore measures the choice together with that manager's later decisions.
- Two futures count as level when the owners receive within EUR 50,000 of each other. The timing of the cash is ignored.
- "Give or take" is a 95% margin of error for the average. It covers the luck of the draw, not the simplifications of the model.
- The three situations were picked by hand from a search of many games, because both choices win often there. They are not typical moments, and their percentages say nothing about how often a sale or a cheap loan pays off in general.

The trade checker:

- It uses the same coverage, haircut and delivery rules as the game. Real documents have many more tests and exceptions.
- A purchase may not break a test, or make a failing one worse. Sales alone are always allowed, with a warning. When sales and purchases are checked together, the portfolio before all of them is compared with the one after all of them.
- Every trade counts as settled at once in the tests. The wait only changes the cost shown.
- The cost of the wait is the interest missed until the chosen day, less delayed compensation after T+10 business days (T+20 below 90). Business days are turned into calendar days.
- Interest coverage assumes that every loan pays for a whole quarter of 91 days, with no floor on Euribor.
- Any rating is read as one of five groups: BB and above, B+, B, B- and CCC. The scores are this project's own, unless the file has a Score column.
- Loans are added up by company name and by sector name, ignoring capital letters. Sectors are the reader's own words, not an agency's.
- Loans in default count at the lower of market price and 65% in the coverage tests, and are left out of the averages.
- If every amount is below 1,000, the file is read as millions, and the page says so.

The study of slow deliveries:

- Each game keeps the trades the automatic manager made with the usual delivery times. Only the wait changes: every purchase arrives after the same number of days, from 0 to 56.
- The cost is what the owners receive with no wait, less what they receive with it. The return is measured in points a year.
- "Without compensation" means the buyer gets nothing for days after the target. It is a comparison, not a description of the market.
- The cash is paid on the trade date and earns nothing while the loan is on its way. In practice the buyer pays on delivery and may earn some interest until then, so the cost is probably overstated.
- Fees, staff time, failed trades and slow sales are left out.
- The margin of error is 95% and covers only the luck of the games. It is small because each game is compared with itself.
