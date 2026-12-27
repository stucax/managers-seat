"""The automatic manager and the final report."""

import json
from dataclasses import replace

import pytest

from engine import policy
from engine.credit import SCENARIOS, world
from engine.game import Buy, Sell, new_game, observe, step
from engine.play import handle
from engine.report import decisions, finish
from tests.test_explain import JARGON
from tests.test_play import sentences

GAMES = [(seed, scenario) for scenario in SCENARIOS for seed in (1, 2)]
ALL = pytest.mark.parametrize("game", GAMES)


def played(seed, scenario):
    """A player who sells the first loan with bad news and buys the first offers."""
    game, history = new_game(seed, scenario), []
    while game.deal.status == "active":
        view = observe(game)
        wanted = [Sell(x.id) for x in view.loans if x.news == "bad"][:1] + [Buy(o.id) for o in view.offers]
        history.append(policy.allowed(game, wanted))
        game = step(game, history[-1]).game
    return history, game


def texts(history):
    return [[f"sell:{a.loan}" if isinstance(a, Sell) else f"buy:{a.offer}" for a in q] for q in history]


def asked(seed, scenario, history, kind="report"):
    return handle({"kind": kind, "seed": seed, "scenario": scenario, "history": history})


# ---------------------------------------------------------------- automatic manager


@ALL
def test_the_manager_always_respects_the_rules_and_finishes(game):
    outcome = finish(new_game(*game), policy.decide)
    assert all(len(q) <= 3 for q in outcome.trades)
    assert outcome == finish(new_game(*game), policy.decide)


def test_the_manager_sells_the_weakest_with_bad_news_and_avoids_bad_news_when_buying():
    view = observe(new_game(1, "base"))
    loans = [replace(x, news="", rating="B") for x in view.loans]
    loans[5] = replace(loans[5], news="bad", rating="CCC")
    loans[6] = replace(loans[6], news="bad", rating="B")
    offers = [replace(view.offers[0], news="bad"), *(replace(o, news="") for o in view.offers[1:])]
    actions = policy.manager(replace(view, loans=tuple(loans), offers=tuple(offers), cash=20_000_000.0))
    assert [a for a in actions if isinstance(a, Sell)] == [Sell(loans[5].id)]
    assert Buy(offers[0].id) not in actions


# ---------------------------------------------------------------- decisions


@ALL
def test_the_outcome_is_the_one_the_player_saw(game):
    history, end = played(*game)
    outcome, found = decisions(*game, history)
    assert outcome.received == pytest.approx(sum(a for _, a in end.deal.equity_flows[1:]))
    assert len(found) == sum(map(len, history))


def test_the_effect_of_a_decision_is_the_game_with_it_less_the_game_without():
    """One single trade: the game without it is the game where nothing is done."""
    seed, scenario = 3, "base"
    sale = Sell(observe(new_game(seed, scenario)).loans[7].id)
    history = [[sale]] + [[]] * 11
    outcome, [only] = decisions(seed, scenario, history)
    nothing = finish(new_game(seed, scenario), lambda g: [])
    assert only.effect == pytest.approx(outcome.received - nothing.received)
    assert only.quarter == 1 and only.trade.loan == sale.loan


def test_selling_just_before_a_default_is_a_good_decision():
    checked = 0
    for seed in range(40):
        w = world(seed, "base")
        early = [i for i, p in w.paths.items() if p.default_quarter == 1 and p.recovery < 0.6]
        for loan in early:
            _, [only] = decisions(seed, "base", [[Sell(loan)]] + [[]] * 11)
            assert only.effect > 0
            checked += 1
    assert checked


# ---------------------------------------------------------------- report


@ALL
def test_the_report_is_complete_and_plain(game):
    history, _ = played(*game)
    r = asked(*game, texts(history))["report"]
    json.dumps(r, allow_nan=False)
    assert [x["name"] for x in r["table"]] == ["You", "Automatic manager", "Doing nothing"]
    assert [t for t in sentences(r) if JARGON.search(t)] == []
    end = asked(*game, texts(history), "screen")["screen"]["end"]
    assert r["table"][0]["irr"] == end["irr_text"]


def test_a_game_without_trades_has_no_costly_decision():
    r = asked(1, "base", [[]] * 12)["report"]
    assert r["costliest"] is None and r["best"] is None
    assert r["table"][0]["irr"] == r["table"][2]["irr"]


@pytest.mark.parametrize(
    "request_",
    [
        {"seed": "x"}, {"seed": -1}, {"seed": None}, {"scenario": "moon"}, {"scenario": ["base"]}, {"history": "sell"},
        {"history": [["sell:L01"]] * 2}, {"history": [[]] * 13}, {"history": [[1]]}, {"history": [["sell:L01"] * 4]},
        {"history": None}, {"history": [[]] * 3},  # not finished: there is nothing to report
    ],
)
def test_a_broken_link_is_refused_politely(request_):
    got = handle({"kind": "report", "seed": 1, "scenario": "base", "history": [[]] * 12} | request_)
    assert not got["ok"] and got["error"].endswith(".")
