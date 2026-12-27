"""The deal: loans, note classes, parameters and the state carried between quarters.

Amounts are in EUR. Rates, prices and triggers are fractions (0.05 is 5%).
Everything here is immutable: a quarter produces a new state.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from engine.settlement import Settlement


@dataclass(frozen=True)
class Loan:
    id: str
    par: float
    margin: float
    rating: str = "B"
    price: float = 1.0
    purchase_price: float = 1.0
    defaulted: bool = False
    sector: str = ""
    settlement: Settlement | None = None  # only in the quarter it is bought


@dataclass(frozen=True)
class NoteClass:
    """A class of notes. Classes without triggers are tested with the next one that has them."""

    name: str
    balance: float
    margin: float
    deferrable: bool = False
    oc_trigger: float | None = None
    ic_trigger: float | None = None


@dataclass(frozen=True)
class DealParams:
    classes: tuple[NoteClass, ...]  # senior first
    equity_invested: float
    reinvestment_trigger: float
    reinvestment_cap: float = 0.50
    expense_rate: float = 0.0005
    senior_fee_rate: float = 0.0015
    sub_fee_rate: float = 0.0035
    incentive_hurdle: float = 0.12
    incentive_share: float = 0.20
    ccc_limit: float = 0.075
    discount_threshold: float = 0.80
    expected_recovery: float = 0.65


@dataclass(frozen=True)
class DealState:
    params: DealParams
    loans: tuple[Loan, ...]
    balances: tuple[float, ...]
    deferred: tuple[float, ...]
    principal_cash: float
    sub_fee_arrears: float
    equity_flows: tuple[tuple[int, float], ...]  # (days since closing, amount)
    day: int
    quarter: int  # quarters completed
    status: str  # "active", "closed" or "event_of_default"


def new_deal(params: DealParams, loans: Iterable[Loan]) -> DealState:
    loans = tuple(loans)
    if len({loan.id for loan in loans}) != len(loans):
        raise ValueError("Loan ids must be unique")
    return DealState(
        params=params,
        loans=loans,
        balances=tuple(c.balance for c in params.classes),
        deferred=(0.0,) * len(params.classes),
        principal_cash=0.0,
        sub_fee_arrears=0.0,
        equity_flows=((0, -params.equity_invested),),
        day=0,
        quarter=0,
        status="active",
    )


def standard_params() -> DealParams:
    """The capital structure in section 3 of SPEC.md."""
    m = 1_000_000
    return DealParams(
        classes=(
            NoteClass("A", 248 * m, 0.0130),
            NoteClass("B", 44 * m, 0.0190, oc_trigger=1.27, ic_trigger=1.20),
            NoteClass("C", 24 * m, 0.0230, deferrable=True, oc_trigger=1.185, ic_trigger=1.10),
            NoteClass("D", 28 * m, 0.0330, deferrable=True, oc_trigger=1.105, ic_trigger=1.05),
            NoteClass("E", 18 * m, 0.0575, deferrable=True, oc_trigger=1.06),
        ),
        equity_invested=38 * m,
        reinvestment_trigger=1.07,
    )
