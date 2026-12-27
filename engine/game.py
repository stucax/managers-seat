"""The game: the manager trades at the start of each quarter, then the quarter happens.

`observe` returns everything the player may know. The automatic manager gets the same and no more.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from engine import coverage, quality
from engine.compliance import ISSUER_LIMIT, SECTOR_LIMIT
from engine.credit import REINVESTMENT_QUARTERS, Future, Issuer, World, opening_book, world
from engine.deal import DealState, Loan, new_deal, standard_params
from engine.settlement import Delivery, settlement_for
from engine.stories import DAYS, EURIBOR, QUARTERS, RECOVERY_LAG
from engine.waterfall import QuarterEvents, QuarterResult, run_quarter

MAX_ACTIONS = 3
CCC_LIMIT = 0.075
SMALLEST_PURCHASE = 1_000_000


class TradeError(ValueError):
    """The trade is not allowed. The message is written for the player."""


@dataclass(frozen=True)
class Sell:
    loan: str


@dataclass(frozen=True)
class Buy:
    offer: str


Action = Sell | Buy


@dataclass(frozen=True)
class Trade:
    kind: str  # "sell" or "buy"
    loan: str
    par: float
    price: float
    cash: float  # received (positive) or paid (negative)


@dataclass(frozen=True)
class Game:
    seed: int
    scenario: str
    deal: DealState
    future: Future | None = None  # only to study what else could have happened
    delivery: Delivery | None = None  # only to study the cost of delays


@dataclass(frozen=True)
class Turn:
    game: Game
    trades: tuple[Trade, ...]
    result: QuarterResult


@dataclass(frozen=True)
class Line:
    """One loan of the portfolio, as the player sees it."""

    id: str
    name: str
    sector: str
    par: float
    margin: float
    rating: str
    before: str  # rating one quarter ago
    defaulted: bool
    bid: float  # price if sold now
    news: str
    life: float  # years left


@dataclass(frozen=True)
class Offer:
    id: str
    name: str
    sector: str
    par: float
    margin: float
    rating: str
    ask: float  # price if bought now
    news: str
    seller: str
    kyc_done: bool
    life: float


@dataclass(frozen=True)
class View:
    quarter: int  # the one about to start
    reinvesting: bool
    cash: float
    loans: tuple[Line, ...]
    offers: tuple[Offer, ...]


def _half_spread(price: float, defaulted: bool = False) -> float:
    """Selling costs a little, and more when buyers are scarce."""
    return 0.02 if defaulted or price < 0.80 else 0.01 if price < 0.95 else 0.004


def _bid(price: float, defaulted: bool) -> float:
    return price - _half_spread(price, defaulted)


def _ask(price: float) -> float:
    return price + _half_spread(price)


def _as_loan(issuer: Issuer, price: float, **changes) -> Loan:
    return Loan(issuer.id, issuer.par, issuer.margin, issuer.rating, price, sector=issuer.sector, **changes)


def new_game(seed: int, scenario: str, delivery: Delivery | None = None) -> Game:
    paths = world(seed, scenario).paths
    book = [_as_loan(i, paths[i.id].prices[0], purchase_price=0.99) for i in opening_book()]
    return Game(seed, scenario, new_deal(standard_params(), book), delivery=delivery)


def _offered(w: World, quarter: int) -> list[tuple[Issuer, float]]:
    return [(i, _ask(w.paths[i.id].prices[quarter - 1])) for i in w.offers.get(quarter, ())]


def observe(game: Game) -> View:
    w, t = world(game.seed, game.scenario, game.future), game.deal.quarter
    lines = []
    for loan in game.deal.loans:
        issuer, path = w.issuers[loan.id], w.paths[loan.id]
        lines.append(
            Line(
                loan.id, issuer.name, issuer.sector, loan.par, loan.margin, loan.rating,
                path.ratings[max(t - 1, 0)], loan.defaulted, _bid(loan.price, loan.defaulted),
                "" if loan.defaulted else path.news[t], w.life(loan.id, t),
            )
        )
    offers = tuple(
        Offer(i.id, i.name, i.sector, i.par, i.margin, i.rating, ask, w.paths[i.id].news[t], i.counterparty, i.kyc_done, i.life)
        for i, ask in _offered(w, t + 1)
    )
    return View(t + 1, t < REINVESTMENT_QUARTERS, game.deal.principal_cash, tuple(lines), offers)


# ---------------------------------------------------------------- trades


def failing_test(deal: DealState) -> str | None:
    """The first class whose OC test fails with today's loans, if any."""
    p = deal.params
    n = coverage.adjusted_par(
        deal.loans, deal.principal_cash, p.expected_recovery, p.ccc_limit, p.discount_threshold
    ).total
    debt = 0.0
    for note, balance, deferred in zip(p.classes, deal.balances, deal.deferred, strict=True):
        debt += balance + deferred
        if note.oc_trigger is not None and not coverage.passes(n, debt, note.oc_trigger):
            return note.name
    return None


def _shares(loans: Sequence[Loan], cash: float) -> dict[tuple[str, str], float]:
    healthy = [loan for loan in loans if not loan.defaulted]
    total = sum(loan.par for loan in healthy) + cash
    shares: dict[tuple[str, str], float] = {}
    for loan in healthy:
        keys = [("issuer", loan.id), ("sector", loan.sector)] + [("ccc", "")] * (loan.rating == "CCC")
        for key in keys:
            shares[key] = shares.get(key, 0.0) + loan.par / total
    return shares


def check_limits(before: Sequence[Loan], after: Sequence[Loan], cash_before: float, cash_after: float) -> None:
    """A limit may be exceeded only if the trades leave it no worse than it was."""
    old, new = _shares(before, cash_before), _shares(after, cash_after)
    limits = {
        "issuer": (ISSUER_LIMIT, "more than 2.5% of the loans would depend on one company"),
        "sector": (SECTOR_LIMIT, "more than 15% of the loans would be in one sector"),
        "ccc": (CCC_LIMIT, "more than 7.5% of the loans would be rated CCC, the weakest"),
    }
    for key, share in new.items():
        limit, why = limits[key[0]]
        if share > limit + 1e-9 and share > old.get(key, 0.0) + 1e-9:
            raise TradeError(f"This breaks a limit: {why}.")


def _trade(game: Game, actions: Sequence[Action]) -> tuple[DealState, tuple[Trade, ...]]:
    """Sales first, then purchases with the cash there is."""
    if len(actions) > MAX_ACTIONS:
        raise TradeError(f"You can make at most {MAX_ACTIONS} trades in a quarter.")
    if len(set(actions)) != len(actions):
        raise TradeError("The same trade appears twice.")
    deal, w = game.deal, world(game.seed, game.scenario, game.future)
    loans, cash, trades = {loan.id: loan for loan in deal.loans}, deal.principal_cash, []

    for action in actions:
        if isinstance(action, Sell):
            loan = loans.pop(action.loan, None)
            if loan is None:
                raise TradeError("This loan is not in the portfolio.")
            price = _bid(loan.price, loan.defaulted)
            trades.append(Trade("sell", loan.id, loan.par, price, loan.par * price))
            cash += loan.par * price

    offers = {issuer.id: (issuer, ask) for issuer, ask in _offered(w, deal.quarter + 1)}
    buys = [action for action in actions if isinstance(action, Buy)]
    if buys and (failed := failing_test(deal)):
        raise TradeError(f"No purchases while a safety check fails (Class {failed}). The cash must repay debt first.")
    for action in buys:
        if action.offer not in offers:
            raise TradeError("This loan is not for sale this quarter.")
        issuer, price = offers[action.offer]
        par = min(issuer.par, cash / price)
        if par < SMALLEST_PURCHASE:
            raise TradeError("There is not enough cash. Sell a loan first, or wait for one to be repaid.")
        mid = w.paths[issuer.id].prices[deal.quarter]
        settlement = settlement_for(issuer, price)
        if game.delivery:
            settlement = game.delivery.of(settlement)
        loans[issuer.id] = replace(
            _as_loan(issuer, mid, purchase_price=price, settlement=settlement), par=par
        )
        trades.append(Trade("buy", issuer.id, par, price, -par * price))
        cash = max(0.0, cash - par * price)

    after = replace(deal, loans=tuple(loans.values()), principal_cash=cash)
    if buys:
        check_limits(deal.loans, after.loans, deal.principal_cash, cash)
        try:
            quality.check(quality.of_deal(deal, w), quality.of_deal(after, w), deal.quarter)
        except quality.QualityError as error:
            raise TradeError(str(error)) from None
    return after, tuple(trades)


@dataclass(frozen=True)
class Preview:
    deal: DealState
    trades: tuple[Trade, ...]
    cash: float


def preview(game: Game, actions: Sequence[Action]) -> Preview:
    """The deal right after the trades, before anything else happens."""
    deal, trades = _trade(game, actions)
    return Preview(deal, trades, deal.principal_cash)


# ---------------------------------------------------------------- the quarter


def events_of(game: Game, deal: DealState) -> QuarterEvents:
    """What the coming quarter brings to `deal`, the portfolio after the trades."""
    w = world(game.seed, game.scenario, game.future)
    q = deal.quarter + 1
    paths = {loan.id: w.paths[loan.id] for loan in deal.loans}
    healthy = {loan.id for loan in deal.loans if not loan.defaulted}
    par = {loan.id: loan.par for loan in deal.loans}
    return QuarterEvents(
        days=DAYS,
        euribor=EURIBOR,
        reinvesting=q <= REINVESTMENT_QUARTERS,
        liquidate=q == QUARTERS,
        defaults=frozenset(i for i in healthy if paths[i].default_quarter == q),
        prepayments=frozenset(i for i in healthy if paths[i].prepay_quarter == q),
        recoveries={
            i: par[i] * p.recovery
            for i, p in paths.items()
            if i not in healthy and q == p.default_quarter + RECOVERY_LAG
        },
        prices={i: p.prices[q] for i, p in paths.items()},
        ratings={i: p.ratings[q] for i, p in paths.items() if i in healthy and p.ratings[q] != "D"},
    )


def step(game: Game, actions: Sequence[Action]) -> Turn:
    """Trade, then live through the quarter. The game received is not changed."""
    if game.deal.status != "active":
        raise ValueError(f"The deal has ended: {game.deal.status}")
    deal, trades = _trade(game, actions)
    result = run_quarter(deal, events_of(game, deal))
    return Turn(replace(game, deal=result.state), trades, result)
