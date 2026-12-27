"""Fixed cases with known events."""

from engine.deal import DealParams, Loan, NoteClass, new_deal
from engine.waterfall import QuarterEvents, QuarterResult, run_quarter


def hand_case() -> list[QuarterResult]:
    """The case worked out in tests/golden/hand_case.xlsx."""
    m = 1_000_000
    params = DealParams(
        classes=(
            NoteClass("A", 62 * m, 0.013),
            NoteClass("B", 14 * m, 0.019, oc_trigger=1.22, ic_trigger=1.20),
            NoteClass("C", 12 * m, 0.030, deferrable=True, oc_trigger=1.10, ic_trigger=1.10),
        ),
        equity_invested=12 * m,
        reinvestment_trigger=1.11,
    )
    margins = [0.0325, 0.035, 0.035, 0.0375, 0.0375, 0.0375, 0.0375, 0.04, 0.04, 0.0425]
    book = [Loan(f"L{i:02d}", 10 * m, margin) for i, margin in enumerate(margins, 1)]
    quarters = [
        QuarterEvents(days=91, euribor=0.02, reinvesting=True),
        QuarterEvents(
            days=92, euribor=0.02, reinvesting=True,
            defaults=frozenset({"L10"}), prepayments=frozenset({"L01"}), prices={"L10": 0.55},
        ),
        QuarterEvents(days=92, euribor=0.02, prepayments=frozenset({"L02"})),
        QuarterEvents(
            days=91, euribor=0.02, liquidate=True,
            prices={f"L{i:02d}": 0.98 for i in range(3, 10)},
        ),
    ]
    state, results = new_deal(params, book), []
    for events in quarters:
        results.append(run_quarter(state, events))
        state = results[-1].state
    return results
