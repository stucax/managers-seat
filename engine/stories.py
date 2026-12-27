"""Three fixed stories for the Cascade. The events are chosen by hand, not drawn at random."""

from collections.abc import Mapping
from dataclasses import dataclass, field

from engine.deal import Loan, new_deal, standard_params
from engine.waterfall import QuarterEvents, QuarterResult, run_quarter

QUARTERS = 12
REINVESTMENT_QUARTERS = 8
RECOVERY_LAG = 4  # quarters
EURIBOR = 0.02
DAYS = 91


@dataclass(frozen=True)
class Story:
    id: str
    title: str
    plain: str
    sale_price: float  # price of performing loans when the deal is closed
    default_price: float = 0.45  # market price just after a default
    recovery: float = 0.65  # cash recovered, as a share of par
    defaults: Mapping[int, range] = field(default_factory=dict)  # quarter -> loan numbers
    prepayments: Mapping[int, range] = field(default_factory=dict)
    downgrades: Mapping[int, range] = field(default_factory=dict)  # to CCC
    ccc_price: float = 0.75


STORIES = (
    Story(
        "calm",
        "All goes well",
        "Every borrower pays. See how the cash is shared when nothing goes wrong.",
        sale_price=0.985,
        prepayments={9: range(1, 7), 10: range(7, 13), 11: range(13, 19)},
    ),
    Story(
        "recovery",
        "A test fails, then recovers",
        "Seven borrowers stop paying. Watch the owners lose their income, and get it back.",
        sale_price=0.98,
        defaults={3: range(70, 75), 4: range(75, 77)},
        prepayments={9: range(1, 7), 10: range(7, 13), 11: range(13, 19)},
    ),
    Story(
        "crisis",
        "A severe crisis",
        "One borrower in four stops paying. See which investors are protected, and which are not.",
        sale_price=0.92,
        default_price=0.30,
        recovery=0.40,
        defaults={3: range(61, 67), 4: range(67, 73), 5: range(73, 78), 6: range(78, 81)},
        prepayments={10: range(1, 5), 11: range(5, 9)},
        downgrades={4: range(40, 50)},
    ),
)


def loan_id(number: int) -> str:
    return f"Loan {number:02d}"


def _ids(schedule: Mapping[int, range], quarter: int) -> list[str]:
    return [loan_id(n) for n in schedule.get(quarter, ())]


def portfolio() -> list[Loan]:
    """80 loans of EUR 5m, bought at 99, with an average margin of 3.75%."""
    margins = (0.0325, 0.0350, 0.0375, 0.0400, 0.0425)
    return [Loan(loan_id(n), 5_000_000, margins[n % 5], purchase_price=0.99) for n in range(1, 81)]


def events(story: Story, quarter: int) -> QuarterEvents:
    last = quarter == QUARTERS
    defaults, downgrades = _ids(story.defaults, quarter), _ids(story.downgrades, quarter)
    recovered = _ids(story.defaults, quarter - RECOVERY_LAG)
    prices = dict.fromkeys(defaults, story.default_price) | dict.fromkeys(downgrades, story.ccc_price)
    if last:
        gone = {n for s in (story.defaults, story.prepayments) for r in s.values() for n in r}
        prices |= {loan_id(n): story.sale_price for n in range(1, 81) if n not in gone}
    return QuarterEvents(
        days=DAYS,
        euribor=EURIBOR,
        reinvesting=quarter <= REINVESTMENT_QUARTERS,
        liquidate=last,
        defaults=frozenset(defaults),
        prepayments=frozenset(_ids(story.prepayments, quarter)),
        recoveries=dict.fromkeys(recovered, 5_000_000 * story.recovery),
        prices=prices,
        ratings=dict.fromkeys(downgrades, "CCC"),
    )


def play(story: Story) -> list[QuarterResult]:
    state, results = new_deal(standard_params(), portfolio()), []
    for quarter in range(1, QUARTERS + 1):
        results.append(run_quarter(state, events(story, quarter)))
        state = results[-1].state
    return results
