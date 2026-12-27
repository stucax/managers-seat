"""The same past and many futures: what the challenges compare."""

from dataclasses import replace

import pytest

from engine import policy
from engine.credit import SCENARIOS, Future, World, world
from engine.game import new_game, observe, step


def reached(seed, scenario, quarter):
    game = new_game(seed, scenario)
    while game.deal.quarter < quarter:
        game = step(game, policy.decide(game)).game
    return game


@pytest.mark.parametrize("scenario", list(SCENARIOS))
@pytest.mark.parametrize("quarter", [0, 3, 6])
def test_every_future_starts_from_what_the_player_sees(scenario, quarter):
    game = reached(3, scenario, quarter)
    seen = repr(observe(game))
    ends = set()
    for n in range(5):
        other = replace(game, future=Future(quarter, n))
        assert repr(observe(other)) == seen
        ends.add(repr(step(other, []).result.principal_collected) + repr(step(other, []).game.deal.loans))
    assert len(ends) == 5  # and then they part


def test_the_past_does_not_change():
    past, other = world(5, "recession"), world(5, "recession", Future(4, 1))
    assert other.economy[:4] == past.economy[:4] and other.economy[4:] != past.economy[4:]
    for key, path in past.paths.items():
        if path.start <= 4:
            assert other.paths[key].ratings[:5] == path.ratings[:5]
            if not path.prepay_quarter or path.prepay_quarter > 4:  # a repaid loan has no price
                assert other.paths[key].prices[:5] == path.prices[:5]
        if path.default_quarter and path.default_quarter <= 4:
            assert other.paths[key].recovery == path.recovery


def test_a_future_is_always_the_same():
    a, b = (World(7, "base", future=Future(2, 9)) for _ in range(2))
    assert a.paths == b.paths


def test_futures_are_as_risky_as_the_game():
    """Averaged over many games, the next quarter must have the same share of defaults.

    About 80 loans in each game. Futures that ignored the news, or used it twice, would differ
    for the loans with bad news.
    """
    counts = {False: [0, 0], True: [0, 0]}  # defaults, for loans without and with bad news
    loans = {False: 0, True: 0}
    for seed in range(700):
        real = World(seed, "recession")
        other = World(seed, "recession", future=Future(3, 0))
        for key, path in real.paths.items():
            if path.start <= 3 and path.alive(3):
                bad = path.news[3] == "bad"
                loans[bad] += 1
                counts[bad][0] += path.default_quarter == 4
                counts[bad][1] += other.paths[key].default_quarter == 4
    for bad, (a, b) in counts.items():
        rate, again = a / loans[bad], b / loans[bad]
        assert again == pytest.approx(rate, rel=0.2), (bad, rate, again)
    assert counts[True][0] / loans[True] > 4 * counts[False][0] / loans[False]
