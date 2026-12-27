"""Coverage tests: adjusted par and the amounts needed to cure a failing test."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from engine.deal import Loan

# A test at its trigger passes, despite floating-point noise.
TOLERANCE = 1e-9


@dataclass(frozen=True)
class AdjustedPar:
    performing: float  # full par
    cash: float
    defaulted: float  # value given to defaulted loans
    discount_haircut: float
    ccc_haircut: float

    @property
    def total(self) -> float:
        return self.performing + self.cash + self.defaulted - self.discount_haircut - self.ccc_haircut


def adjusted_par(
    loans: Iterable[Loan],
    cash: float,
    expected_recovery: float,
    ccc_limit: float,
    discount_threshold: float,
) -> AdjustedPar:
    loans = tuple(loans)
    healthy = [loan for loan in loans if not loan.defaulted]
    performing = sum(loan.par for loan in healthy)

    def carrying(loan: Loan) -> float:
        return loan.purchase_price if loan.purchase_price < discount_threshold else 1.0

    ccc = sorted((loan for loan in healthy if loan.rating == "CCC"), key=lambda loan: loan.price)
    excess = max(0.0, sum(loan.par for loan in ccc) - ccc_limit * (performing + cash))
    ccc_haircut = 0.0
    for loan in ccc:
        part = min(excess, loan.par)
        ccc_haircut += part * max(0.0, carrying(loan) - loan.price)
        excess -= part

    return AdjustedPar(
        performing=performing,
        cash=cash,
        defaulted=sum(loan.par * min(loan.price, expected_recovery) for loan in loans if loan.defaulted),
        discount_haircut=sum(loan.par * (1.0 - carrying(loan)) for loan in healthy),
        ccc_haircut=ccc_haircut,
    )


def passes(numerator: float, denominator: float, trigger: float) -> bool:
    return denominator <= 0 or numerator / denominator >= trigger - TOLERANCE


def oc_cure_from_interest(n: float, d: float, trigger: float) -> float:
    """Interest is not part of N, so repaying debt with it only lowers D."""
    return max(0.0, d - n / trigger)


def oc_cure_from_principal(n: float, d: float, trigger: float) -> float:
    """Principal cash is part of N, so repaying debt with it lowers N and D together."""
    return max(0.0, (trigger * d - n) / (trigger - 1))


def reinvestment_need(n: float, d: float, trigger: float) -> float:
    """The cash stays in the deal and adds to N."""
    return max(0.0, trigger * d - n)


def ic_cure(available: float, trigger: float, claims: Sequence[tuple[float, float]]) -> float:
    """Debt to repay, senior first, so that the interest due falls to available / trigger.

    `claims` holds (balance, rate for the quarter) for each class in the test.
    """
    excess = sum(balance * rate for balance, rate in claims) - max(0.0, available) / trigger
    repaid = 0.0
    for balance, rate in claims:
        if excess <= 0:
            break
        part = min(balance, excess / rate) if rate > 0 else balance
        repaid += part
        excess -= part * rate
    return repaid
