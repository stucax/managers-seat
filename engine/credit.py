"""The simulated world: what happens to every borrower, whatever the manager does.

One-factor threshold model: X = sqrt(rho) * M + sqrt(1 - rho) * e. M is the economy, shared by
all borrowers; e is each borrower's own luck. All luck is drawn at the start from the seed, one
stream per borrower, so no decision can change the fate of a loan.

Every parameter here is illustrative. None comes from a rating agency or an employer.
"""

import math
import random
from dataclasses import dataclass
from functools import lru_cache
from statistics import NormalDist

from engine.stories import EURIBOR, QUARTERS, RECOVERY_LAG, REINVESTMENT_QUARTERS

NORMAL = NormalDist()
RHO = 0.20  # correlation between borrowers' assets, not between defaults
OFFERS = 5  # loans offered each quarter
LOAN_SIZE = 5_000_000
OFFER_SIZE = 7_500_000  # larger, so that three trades are enough to sell and still reinvest
MAX_PRICE = 1.005  # borrowers can repay at par, so nobody pays much more

RATINGS = ("CCC", "B-", "B", "B+", "BB")  # worst first

# Odds for one quarter: default, then CCC up to BB.
MIGRATION = {
    "BB": (0.0003, 0.0002, 0.0010, 0.0045, 0.0300, 0.9640),
    "B+": (0.0008, 0.0017, 0.0060, 0.0300, 0.9265, 0.0350),
    "B": (0.0022, 0.0060, 0.0280, 0.9208, 0.0380, 0.0050),
    "B-": (0.0060, 0.0270, 0.9170, 0.0450, 0.0040, 0.0010),
    "CCC": (0.0450, 0.8740, 0.0700, 0.0100, 0.0010, 0.0000),
}

# Margin the market asks for in normal times.
REQUIRED = {"BB": 0.0275, "B+": 0.0325, "B": 0.0375, "B-": 0.0450, "CCC": 0.1000}


@dataclass(frozen=True)
class Scenario:
    name: str
    plain: str
    shift: tuple[float, ...]  # average of M in each quarter
    prepayment: float  # share of loans repaid early, per year


SCENARIOS = {
    "base": Scenario("Normal times", "Some borrowers fail, as always. Most keep paying.", (0.0,) * 12, 0.18),
    "recession": Scenario(
        "Recession", "The economy weakens after the first year, then recovers.",
        (0, 0, 0, -0.7, -1.0, -1.0, -0.7, -0.4, 0, 0, 0, 0), 0.10,
    ),
    "severe": Scenario(
        "Severe crisis", "A deep and long crisis. Protecting the lenders is already a good result.",
        (0, 0, -0.8, -1.5, -1.8, -1.8, -1.5, -1.1, -0.6, -0.3, 0, 0), 0.05,
    ),
}


@dataclass(frozen=True)
class Issuer:
    id: str
    name: str
    sector: str
    par: float
    margin: float
    rating: str  # when first seen
    life: float  # years to maturity when first seen
    counterparty: str = "bank"  # who sells it: "bank" or "fund"
    kyc_done: bool = True
    settlement_luck: float = 0.0  # standard normal


@dataclass(frozen=True)
class Path:
    """What happens to one borrower. Lists are indexed by quarters completed, 0 to 12."""

    start: int
    ratings: tuple[str, ...]  # "D" after a default
    prices: tuple[float, ...]  # middle of the market
    news: tuple[str, ...]  # "", "bad" or "good": a hint about the quarter that follows
    default_quarter: int | None
    prepay_quarter: int | None
    recovery: float  # share of par received in cash, if it defaults

    def alive(self, quarter: int) -> bool:
        """Still paying after this many quarters."""
        gone = self.default_quarter or self.prepay_quarter
        return gone is None or gone > quarter


# ---------------------------------------------------------------- borrowers

SECTORS = {
    "Healthcare": "Care", "Software": "Systems", "Food": "Foods", "Retail": "Stores",
    "Packaging": "Packaging", "Telecoms": "Networks", "Chemicals": "Chemicals", "Leisure": "Leisure",
    "Education": "Learning", "Logistics": "Freight", "Construction": "Building", "Business services": "Services",
}
# Invented words: 120 different names, one per borrower.
FIRST = ("Vel", "Tar", "Osk", "Bren", "Lum", "Kal", "Dros", "Fen", "Mir", "Zan")
LAST = ("dova", "vix", "lune", "marra", "tessa", "holm", "brix", "quen", "sorra", "nivo", "retta", "gard")


def _name(n: int, sector: str) -> str:
    return f"{FIRST[n % 10]}{LAST[(n // 10 + n) % 12]} {SECTORS[sector]}"


@lru_cache(maxsize=1)
def opening_book() -> tuple[Issuer, ...]:
    """80 loans of EUR 5m in 12 sectors, with an average margin of exactly 3.75%."""
    ratings = ["BB"] * 8 + ["B+"] * 16 + ["B"] * 36 + ["B-"] * 18 + ["CCC"] * 2
    margins = REQUIRED | {"CCC": 0.0500}
    book = []
    for n in range(80):
        rating = ratings[(n * 7) % 80]
        sector = list(SECTORS)[n % 12]
        nudge = 0.0025 if (n * 7) % 80 % 2 else -0.0025  # half a little above, half a little below
        book.append(
            Issuer(
                f"L{n + 1:02d}", _name(n, sector), sector, LOAN_SIZE,
                margins[rating] + nudge, rating, 3.25 + (n * 11 % 16) * 0.25,
            )
        )
    return tuple(book)


def _offers(seed: int, quarter: int) -> list[Issuer]:
    """Five loans for sale: a safe one, two ordinary ones, a cheap one and a slow one."""
    rng = random.Random(f"{seed}/offers/{quarter}")
    slots = (
        (("BB", "B+"), 0.0, 0.1),
        (("B+", "B"), 0.0, 0.2),
        (("B", "B-"), 0.0025, 0.2),
        (("B-", "CCC"), 0.0, 0.3),
        (("B", "B-"), 0.0075, 0.9),  # pays more, but is slow to arrive
    )
    offers = []
    for k, (ratings, extra, slow) in enumerate(slots):
        n = 80 + (quarter - 1) * OFFERS + k
        rating = ratings[rng.random() < 0.5]
        sector = list(SECTORS)[int(rng.random() * 12)]
        margin = min(REQUIRED[rating], 0.0500) + extra + (int(rng.random() * 5) - 2) * 0.0025
        life = 4 + int(rng.random() * 13) * 0.25
        fund, pending, luck = rng.random() < max(slow, 0.3), rng.random() < slow, _normal(rng)
        offers.append(
            Issuer(
                f"Q{quarter}-{k + 1}", _name(n, sector), sector, OFFER_SIZE, margin, rating, life,
                "fund" if fund else "bank", not pending, luck,
            )
        )
    return offers


# ---------------------------------------------------------------- market


def fair_price(margin: float, rating: str, life: float, stress: float) -> float:
    """Par, plus or minus the value of earning more or less than the market asks for."""
    required = REQUIRED[rating] * math.exp(0.35 * stress)
    discount = EURIBOR + required
    annuity = (1 - (1 + discount) ** -life) / discount
    return 1 + (margin - required) * annuity


def _normal(rng: random.Random) -> float:
    return NORMAL.inv_cdf(min(max(rng.random(), 1e-12), 1 - 1e-12))


def _thresholds(rating: str) -> list[float]:
    total, limits = 0.0, []
    for odds in MIGRATION[rating][:-1]:
        total += odds
        limits.append(NORMAL.inv_cdf(total) if total < 1 - 1e-12 else math.inf)
    return limits


THRESHOLDS = {rating: _thresholds(rating) for rating in RATINGS}


def _next_rating(rating: str, x: float) -> str:
    for new, limit in zip(("D", *RATINGS), THRESHOLDS[rating], strict=False):
        if x < limit:
            return new
    return RATINGS[-1]


def expected_default_rate(scenario: str) -> float:
    """Share of the opening loans expected to default in the 3 years, ignoring early repayments."""
    odds = {r: sum(i.rating == r for i in opening_book()) / 80 for r in RATINGS}
    gone = 0.0
    for shift in SCENARIOS[scenario].shift:
        moved = dict.fromkeys(RATINGS, 0.0)
        for rating, share in odds.items():
            below = 0.0
            for new, limit in zip(("D", *RATINGS), [*THRESHOLDS[rating], math.inf], strict=True):
                total = NORMAL.cdf(limit - math.sqrt(RHO) * shift) if limit < math.inf else 1.0
                if new == "D":
                    gone += share * total
                else:
                    moved[new] += share * (total - below)
                below = total
        odds = moved
    return gone


# ---------------------------------------------------------------- the world

# A hint is part truth, part noise.
HINT, NOISE = 0.7, 0.714
BAD, GOOD = -1.45, 1.9


def _hint(x: float, noise: float) -> str:
    sign = HINT * x + NOISE * noise
    return "bad" if sign < BAD else "good" if sign > GOOD else ""


@dataclass(frozen=True)
class Future:
    """Another way the same game could continue: everything up to `after` stays as it was."""

    after: int  # quarters already played
    number: int


class World:
    """All that will happen, fixed by the seed and the scenario. The player never sees it whole."""

    def __init__(self, seed: int, scenario: str, rho: float = RHO, future: "Future | None" = None):
        self.seed, self.scenario = seed, SCENARIOS[scenario]
        self.rho, self.future = rho, future
        rng = random.Random(f"{seed}/economy")
        self.economy = [shift + _normal(rng) for shift in self.scenario.shift]
        if future:
            self.past = World(seed, scenario, rho)
            self._redraw_economy()
        self.stress = [0.0]  # how nervous the market is after each quarter
        for m in self.economy:
            self.stress.append(0.7 * self.stress[-1] - 0.3 * m)

        self.offers = {q: _offers(seed, q) for q in range(1, REINVESTMENT_QUARTERS + 1)}
        self.issuers = {i.id: i for i in opening_book()}
        self.paths = {i.id: self._path(i, 0) for i in opening_book()}
        for quarter, offers in self.offers.items():
            for issuer in offers:
                self.issuers[issuer.id] = issuer
                self.paths[issuer.id] = self._path(issuer, quarter - 1)

    def life(self, loan: str, quarter: int) -> float:
        """Years left on a loan after this many quarters."""
        return max(0.25, self.issuers[loan].life - (quarter - self.paths[loan].start) / 4)

    def _path(self, issuer: Issuer, start: int) -> Path:
        rng = random.Random(f"{self.seed}/{issuer.id}")
        # Always the same number of draws, in the same order.
        own, hint, wobble = ([_normal(rng) for _ in range(QUARTERS + 1)] for _ in range(3))
        early = [rng.random() for _ in range(QUARTERS + 1)]
        severity = _normal(rng)
        if self.future:
            severity = self._redraw_luck(issuer, start, own, hint, wobble, early, severity)

        x = [math.sqrt(self.rho) * m + math.sqrt(1 - self.rho) * e for m, e in zip(self.economy, own, strict=False)]
        prepay_odds = 1 - (1 - self.scenario.prepayment) ** 0.25

        ratings, rating = [issuer.rating] * (start + 1), issuer.rating
        default_quarter = prepay_quarter = None
        for q in range(start + 1, QUARTERS + 1):
            if rating != "D":
                rating = _next_rating(rating, x[q - 1])
                if rating == "D":
                    default_quarter = q
                elif prepay_quarter is None and rating != "CCC" and early[q] < prepay_odds:
                    prepay_quarter = q
            ratings.append(rating)
        if prepay_quarter:
            default_quarter = None  # repaid before anything went wrong

        # Hints mix the coming quarter with noise. Good news is rarer.
        news = []
        for t in range(QUARTERS + 1):
            news.append(_hint(x[t], hint[t]) if t < QUARTERS else "")

        # Lower when the economy is bad. The constant makes defaults in the base scenario average 65%.
        economy = self.economy[default_quarter - 1] if default_quarter else 0.0
        recovery = min(0.95, max(0.10, 0.71 + 0.07 * economy + 0.10 * severity))

        prices = []
        for t in range(QUARTERS + 1):
            if default_quarter and t >= default_quarter:
                prices.append(self._defaulted_price(recovery, t - default_quarter, self.stress[t]))
                continue
            good = ratings[t] if ratings[t] != "D" else ratings[prepay_quarter]
            life = max(0.25, issuer.life - (t - start) / 4)
            price = fair_price(issuer.margin, good, life, self.stress[t])
            fragile = {"CCC": 3.0, "B-": 1.5}.get(good, 1.0)
            price += 0.004 * fragile * wobble[t]
            price += {"bad": -0.010 * fragile, "good": 0.004, "": 0.0}[news[t]]
            prices.append(min(MAX_PRICE, max(0.20, price)))
        return Path(
            start, tuple(ratings), tuple(prices), tuple(news), default_quarter, prepay_quarter, recovery,
        )

    # ------------------------------------------------------------ other futures

    def _redraw_economy(self) -> None:
        """New luck from the coming quarter on. That quarter must fit the news already published."""
        t, rng = self.future.after, random.Random(f"{self.seed}/{self.scenario.name}/{self.future}/economy")
        published = [p.news[t] for p in self.past.paths.values() if p.start <= t and p.alive(t)]
        grid = [self.scenario.shift[t] + n / 20 for n in range(-100, 101)]
        pull, noise = HINT * math.sqrt(self.rho), math.sqrt(HINT**2 * (1 - self.rho) + NOISE**2)
        weights = []
        for m in grid:
            low, high = NORMAL.cdf((BAD - pull * m) / noise), 1 - NORMAL.cdf((GOOD - pull * m) / noise)
            odds = {"bad": low, "good": high, "": 1 - low - high}
            weights.append(
                -((m - self.scenario.shift[t]) ** 2) / 2 + sum(math.log(max(odds[n], 1e-300)) for n in published)
            )
        top = max(weights)
        self.economy[t] = rng.choices(grid, [math.exp(w - top) for w in weights])[0]
        for q in range(t + 1, QUARTERS):
            self.economy[q] = self.scenario.shift[q] + _normal(rng)

    def _redraw_luck(self, issuer: Issuer, start: int, own, hint, wobble, early, severity: float) -> float:
        """Change the lists in place, after the quarters already played."""
        t, rng = self.future.after, random.Random(f"{self.seed}/{self.scenario.name}/{self.future}/{issuer.id}")
        before = self.past.paths[issuer.id]
        told = before.news[t] if start <= t and before.alive(t) else None
        while True:
            own[t], hint[t] = _normal(rng), _normal(rng)
            x = math.sqrt(self.rho) * self.economy[t] + math.sqrt(1 - self.rho) * own[t]
            if told is None or _hint(x, hint[t]) == told:
                break
        for q in range(t + 1, QUARTERS + 1):
            own[q], hint[q], wobble[q], early[q] = _normal(rng), _normal(rng), _normal(rng), rng.random()
        known = before.default_quarter is not None and before.default_quarter <= t
        return severity if known else _normal(rng)

    @staticmethod
    def _defaulted_price(recovery: float, age: int, stress: float) -> float:
        """At first the market guesses; as the cash gets closer, the price approaches it."""
        known = min(1.0, age / RECOVERY_LAG)
        guess = 0.60 - 0.05 * max(0.0, stress)
        value = known * recovery + (1 - known) * guess
        return max(0.05, value * 0.97 ** (RECOVERY_LAG - min(age, RECOVERY_LAG)))


@lru_cache(maxsize=32)
def world(seed: int, scenario: str, future: Future | None = None) -> World:
    return World(seed, scenario, future=future)
