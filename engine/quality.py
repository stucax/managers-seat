"""Portfolio quality tests: average risk, margin and life, and how spread out the loans are.

A purchase may not break one of them, or make a failing one worse. Market practice calls this
"maintain or improve". The scale and the limits are illustrative, and ours: no agency's method is used.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from engine.credit import MIGRATION, World
from engine.deal import DealState

# The score of a rating is its odds of a default within a year, in 10,000. It uses the game's own table.
SCORE = {rating: round(10_000 * (1 - (1 - odds[0]) ** 4)) for rating, odds in MIGRATION.items()}

HIGHEST_SCORE = 200
LOWEST_MARGIN = 0.0360
LONGEST_LIFE = 5.50  # at closing; it falls as the deal ages
FEWEST_COMPANIES = 60
TOLERANCE = 1e-9


class QualityError(ValueError):
    """The message is written for the player."""


@dataclass(frozen=True)
class Holding:
    id: str
    par: float
    margin: float
    rating: str
    life: float  # years left


@dataclass(frozen=True)
class Quality:
    score: float
    margin: float
    life: float
    companies: float  # how many equal loans would be as spread out


HIGHER_IS_BETTER = {"score": False, "margin": True, "life": False, "companies": True}

WHY = {
    "score": "the average risk of your loans would be too high. Buy a safer loan, or sell a risky one too",
    "margin": "your loans would pay too little on average. Buy one with a higher margin",
    "life": "your loans would take too long to be repaid, on average. Buy one with less time left",
    "companies": "your money would depend on too few companies. Sell fewer loans",
}


def measure(holdings: Iterable[Holding]) -> Quality | None:
    """Averages weighted by the size of each loan. None when there are no loans."""
    held = tuple(holdings)
    par = sum(h.par for h in held)
    if par <= 0:
        return None
    return Quality(
        score=sum(h.par * SCORE[h.rating] for h in held) / par,
        margin=sum(h.par * h.margin for h in held) / par,
        life=sum(h.par * h.life for h in held) / par,
        companies=par**2 / sum(h.par**2 for h in held),
    )


def holdings(deal: DealState, w: World) -> list[Holding]:
    """The loans still paying. Loans in default are left out."""
    return [
        Holding(loan.id, loan.par, loan.margin, loan.rating, w.life(loan.id, deal.quarter))
        for loan in deal.loans if not loan.defaulted
    ]


def of_deal(deal: DealState, w: World) -> Quality | None:
    return measure(holdings(deal, w))


def limits(quarter: int) -> Quality:
    """The limits after this many quarters."""
    return Quality(HIGHEST_SCORE, LOWEST_MARGIN, LONGEST_LIFE - quarter / 4, FEWEST_COMPANIES)


def _worse(name: str, a: float, b: float) -> bool:
    """Is a worse than b?"""
    return (b - a if HIGHER_IS_BETTER[name] else a - b) > TOLERANCE


def failing(q: Quality, quarter: int) -> list[str]:
    limit = limits(quarter)
    return [name for name in HIGHER_IS_BETTER if _worse(name, getattr(q, name), getattr(limit, name))]


def check(before: Quality | None, after: Quality | None, quarter: int) -> None:
    if before is None or after is None:
        return
    for name in failing(after, quarter):
        if _worse(name, getattr(after, name), getattr(before, name)):
            raise QualityError(f"This breaks a rule for what you buy: {WHY[name]}.")
