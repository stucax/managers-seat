"""The simulated world: ratings, defaults, recoveries and prices."""

from statistics import NormalDist, mean

import pytest

from engine import credit
from engine.credit import MIGRATION, QUARTERS, RATINGS, SCENARIOS, World, opening_book, world

ALL = pytest.mark.parametrize("scenario", list(SCENARIOS))


def test_every_row_of_the_matrix_adds_up_to_one():
    for rating, row in MIGRATION.items():
        assert len(row) == len(RATINGS) + 1  # default comes first
        assert sum(row) == pytest.approx(1)
        assert min(row) >= 0, rating


def test_worse_ratings_default_more():
    odds = [MIGRATION[r][0] for r in RATINGS]
    assert odds == sorted(odds, reverse=True)  # RATINGS goes from worst to best


def test_opening_book_matches_the_specification():
    book = opening_book()
    assert len(book) == 80
    assert sum(i.par for i in book) == 400_000_000
    assert mean(i.margin for i in book) == pytest.approx(0.0375)
    assert len({i.sector for i in book}) == 12
    assert len({i.name for i in book}) == 80
    assert all(3 < i.life <= 7 for i in book)  # none matures during the 3 years
    ccc = sum(i.par for i in book if i.rating == "CCC") / 400_000_000
    assert ccc < 0.075


def test_same_seed_same_world():
    assert World(7, "base").paths == World(7, "base").paths
    assert World(7, "base").paths != World(8, "base").paths


@ALL
def test_every_path_is_complete(scenario):
    w = world(3, scenario)
    assert len(w.issuers) == 80 + 5 * credit.REINVESTMENT_QUARTERS
    assert len({i.name for i in w.issuers.values()}) == len(w.issuers)
    for path in w.paths.values():
        assert len(path.ratings) == len(path.prices) == QUARTERS + 1
        assert all(0 < p <= credit.MAX_PRICE for p in path.prices)
        if path.default_quarter:
            assert path.prepay_quarter is None or path.prepay_quarter < path.default_quarter
            assert 0.1 <= path.recovery <= 0.95


def test_a_worse_scenario_never_improves_a_rating():
    """The luck is the same in every scenario; only the economy changes."""
    order = {r: n for n, r in enumerate(("D", *RATINGS))}
    good, bad = world(5, "base"), world(5, "severe")
    for key in good.issuers:
        for a, b in zip(good.paths[key].ratings, bad.paths[key].ratings, strict=True):
            assert order[b] <= order[a]


def test_without_correlation_defaults_match_the_matrix():
    """With rho = 0 and many issuers, the simulated rate approaches the theoretical one."""
    defaults = trials = 0
    for seed in range(60):
        w = World(seed, "base", rho=0.0)
        for i in opening_book():
            if i.rating == "B-":
                trials += 1
                defaults += w.paths[i.id].ratings[1] == "D"
    p = MIGRATION["B-"][0]
    assert abs(defaults / trials - p) < 4 * (p * (1 - p) / trials) ** 0.5


def test_correlation_leaves_the_average_default_rate_unchanged():
    p, rho = MIGRATION["CCC"][0], credit.RHO
    threshold = NormalDist().inv_cdf(p)
    # Average the conditional probability over the common factor.
    steps = [NormalDist().inv_cdf((n + 0.5) / 4000) for n in range(4000)]
    average = mean(NormalDist().cdf((threshold - rho**0.5 * m) / (1 - rho) ** 0.5) for m in steps)
    assert average == pytest.approx(p, rel=0.01)


def test_default_rates_rise_with_the_scenario():
    rates = [credit.expected_default_rate(s) for s in ("base", "recession", "severe")]
    assert rates == sorted(rates)
    assert rates[0] < 0.12 and rates[2] > 0.20


def test_simulated_defaults_agree_with_the_rate_shown():
    for scenario in SCENARIOS:
        rates = []
        for seed in range(150):
            w = World(seed, scenario)
            rates.append(sum(w.paths[i.id].ratings[-1] == "D" for i in opening_book()) / 80)
        assert mean(rates) == pytest.approx(credit.expected_default_rate(scenario), rel=0.12)


def test_recoveries_average_65_per_cent_over_defaults_in_the_base_scenario():
    got = [p.recovery for seed in range(150) for p in World(seed, "base").paths.values() if p.default_quarter]
    assert mean(got) == pytest.approx(0.65, abs=0.02)


def test_recoveries_are_lower_when_the_economy_is_bad():
    def average(scenario):
        return mean(p.recovery for s in range(80) for p in World(s, scenario).paths.values() if p.default_quarter)

    assert average("severe") < average("base") - 0.05


def test_price_falls_with_risk_and_with_market_stress():
    calm = [credit.fair_price(0.04, r, 5, stress=0.0) for r in RATINGS]
    assert calm == sorted(calm)
    assert credit.fair_price(0.0375, "B", 5, stress=1.5) < credit.fair_price(0.0375, "B", 5, stress=0.0)
    assert credit.fair_price(0.0375, "B", 5, stress=0.0) == pytest.approx(1.0)


def test_a_defaulted_price_gets_closer_to_the_cash_recovered():
    gaps = [[], [], [], []]
    for seed in range(40):
        for path in World(seed, "severe").paths.values():
            if path.default_quarter and path.default_quarter + 3 <= QUARTERS:
                for age in range(4):
                    gaps[age].append(abs(path.prices[path.default_quarter + age] - path.recovery))
    average = [mean(g) for g in gaps]
    assert average == sorted(average, reverse=True)
    assert average[3] < 0.06


def test_news_is_useful_but_imperfect():
    """Bad news must raise the odds of a default a lot, and still be wrong most of the time."""
    hit = {True: [0, 0], False: [0, 0]}
    for seed in range(150):
        w = World(seed, "base")
        for path in w.paths.values():
            for t in range(QUARTERS):
                if path.ratings[t] in ("B-", "CCC") and path.start <= t:
                    bad = path.news[t] == "bad"
                    hit[bad][0] += path.ratings[t + 1] == "D"
                    hit[bad][1] += 1
    with_news, without = (hit[k][0] / hit[k][1] for k in (True, False))
    assert with_news > 3 * without
    assert with_news < 0.5


def test_what_the_game_says_about_news_is_true():
    """1 in 8 high-risk companies with bad news stops paying next, and fewer than 1 in 100 without."""
    count = {}
    for seed in range(200):
        for path in World(seed, "base").paths.values():
            for t in range(path.start, QUARTERS):
                now, then = path.ratings[t], path.ratings[t + 1]
                if now == "D" or (path.prepay_quarter and path.prepay_quarter <= t):
                    continue
                row = count.setdefault((now in ("B-", "CCC"), path.news[t] == "bad"), [0, 0, 0])
                row[0] += 1
                row[1] += path.default_quarter == t + 1
                row[2] += then != "D" and RATINGS.index(then) < RATINGS.index(now)
    fragile, quiet, safer = count[True, True], count[True, False], count[False, True]
    assert 1 / 9 < fragile[1] / fragile[0] < 1 / 7
    assert quiet[1] / quiet[0] < 1 / 100
    assert safer[2] > 5 * safer[1]