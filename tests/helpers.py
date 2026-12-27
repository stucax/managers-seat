from dataclasses import replace

from engine.deal import DealParams, Loan, NoteClass, new_deal
from engine.waterfall import QuarterEvents, run_quarter

M = 1_000_000


def small_params(**changes) -> DealParams:
    """The deal of the hand-built case: A and B tested together, then C."""
    base = DealParams(
        classes=(
            NoteClass("A", 62 * M, 0.013),
            NoteClass("B", 14 * M, 0.019, oc_trigger=1.22, ic_trigger=1.20),
            NoteClass("C", 12 * M, 0.030, deferrable=True, oc_trigger=1.10, ic_trigger=1.10),
        ),
        equity_invested=12 * M,
        reinvestment_trigger=1.11,
    )
    return replace(base, **changes)


def loans(count=10, par=10 * M, margin=0.0375, **kw):
    return tuple(Loan(f"L{i:02d}", par, margin, **kw) for i in range(1, count + 1))


def run(events=None, params=None, book=None, **state_changes):
    state = new_deal(params or small_params(), book or loans())
    if state_changes:
        state = replace(state, **state_changes)
    return run_quarter(state, events or QuarterEvents(days=90, euribor=0.02))


def paid(result, step=None, to=None):
    return sum(
        p.amount
        for p in result.payments
        if (step is None or p.step == step) and (to is None or p.destination == to)
    )


def test_of(result, name, stage="interest"):
    return next(t for t in result.tests if t.name == name and t.stage == stage)


test_of.__test__ = False
