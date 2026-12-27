"""The four portfolio quality tests, and the compliance table of the professional view."""

import json
import re
from dataclasses import replace

import pytest

from engine import policy, quality
from engine.credit import MIGRATION, RATINGS, SCENARIOS, opening_book, world
from engine.game import Buy, Sell, TradeError, events_of, new_game, observe, preview, step
from engine.play import handle
from engine.quality import Holding, Quality, check, limits, measure
from engine.waterfall import run_quarter
from tests.test_explain import JARGON, number

M = 1_000_000

# ---------------------------------------------------------------- the measures, by hand


def test_scores_are_the_odds_of_failing_in_a_year():
    """BB: 1 - 0.9997^4 = 0.0012, so 12 in 10,000. CCC: 1 - 0.955^4 = 0.1682, so 1,682."""
    assert quality.SCORE == {"BB": 12, "B+": 32, "B": 88, "B-": 238, "CCC": 1682}
    for rating in RATINGS:
        assert quality.SCORE[rating] == pytest.approx(10_000 * (1 - (1 - MIGRATION[rating][0]) ** 4), abs=0.5)


def test_measures_of_two_loans():
    """EUR 10m of B at 4% for 4 years, and EUR 30m of BB at 3% for 6 years.

    Score: (10 x 88 + 30 x 12) / 40 = 31. Margin: (0.4 + 0.9) / 40 = 3.25%.
    Life: (10 x 4 + 30 x 6) / 40 = 5.5. Companies: 40^2 / (10^2 + 30^2) = 1.6.
    """
    got = measure([Holding("a", 10 * M, 0.04, "B", 4.0), Holding("b", 30 * M, 0.03, "BB", 6.0)])
    assert got.score == pytest.approx(31)
    assert got.margin == pytest.approx(0.0325)
    assert got.life == pytest.approx(5.5)
    assert got.companies == pytest.approx(1.6)


def test_equal_loans_count_one_each():
    assert measure([Holding(str(n), 5 * M, 0.04, "B", 4.0) for n in range(80)]).companies == pytest.approx(80)


def test_no_loans_no_measures():
    assert measure([]) is None


def test_the_opening_portfolio_passes_with_known_values():
    got = quality.of_deal(new_game(1, "base").deal, world(1, "base"))
    assert got.score == pytest.approx((8 * 12 + 16 * 32 + 36 * 88 + 18 * 238 + 2 * 1682) / 80)
    assert got.margin == pytest.approx(0.0375)
    assert got.life == pytest.approx(5.125)
    assert got.companies == pytest.approx(80)
    assert quality.failing(got, 0) == []


def test_time_passes_for_every_loan():
    g = new_game(1, "base")
    w = world(1, "base")
    loan = observe(g).loans[0]
    later = observe(step(step(g, []).game, []).game)
    assert next(x for x in later.loans if x.id == loan.id).life == pytest.approx(loan.life - 0.5)
    assert w.life("Q3-1", 2) == w.issuers["Q3-1"].life  # its clock starts when it is offered
    assert w.life("Q3-1", 4) == pytest.approx(w.issuers["Q3-1"].life - 0.5)


def test_the_life_limit_falls_as_the_deal_ages():
    assert limits(0).life - limits(4).life == pytest.approx(1.0)


# ---------------------------------------------------------------- maintain or improve


def bad(measure_, by):
    """A portfolio that fails one measure by this much. Lower is better for score and life."""
    ok = limits(0)
    sign = 1 if measure_ in ("score", "life") else -1
    return replace(ok, **{measure_: getattr(ok, measure_) + sign * by})


@pytest.mark.parametrize(("name", "by"), [("score", 5.0), ("margin", 0.001), ("life", 0.2), ("companies", 2.0)])
def test_a_failed_measure_may_not_get_worse(name, by):
    exact = limits(0)
    check(exact, exact, 0)  # exactly at the limit passes
    check(bad(name, 2 * by), bad(name, by), 0)  # still failing, but better
    check(bad(name, by), bad(name, by), 0)  # no worse
    with pytest.raises(quality.QualityError):
        check(bad(name, by), bad(name, 2 * by), 0)
    with pytest.raises(quality.QualityError):
        check(exact, bad(name, by), 0)  # it passed, and now it fails


def test_a_purchase_that_breaks_a_measure_is_refused_in_plain_words():
    g = new_game(1, "base")
    # Everything fragile: the score fails, and the riskiest offer makes it worse.
    weak = tuple(replace(loan, rating="B-") for loan in g.deal.loans)
    g = replace(g, deal=replace(g.deal, loans=weak))
    offers = observe(g).offers
    risky, safe = (f(offers, key=lambda o: quality.SCORE[o.rating]) for f in (max, min))
    assert quality.SCORE[safe.rating] < quality.SCORE["B-"]
    sale = Sell(weak[0].id)
    preview(g, [sale])  # selling is always allowed
    preview(g, [sale, Buy(safe.id)])
    g = replace(g, deal=replace(g.deal, loans=tuple(replace(loan, rating="B-" if n else "BB") for n, loan in enumerate(weak))))
    assert quality.SCORE[risky.rating] >= quality.SCORE["B-"]
    with pytest.raises(TradeError) as refused:
        preview(g, [Sell(weak[0].id), Buy(risky.id)])
    assert "risk" in str(refused.value) and not JARGON.search(str(refused.value))


# ---------------------------------------------------------------- the compliance table


def ask(kind, seed, scenario, history, **more):
    return handle({"kind": kind, "seed": seed, "scenario": scenario, "history": history, **more})


def played(seed, scenario):
    """The automatic manager's game, one screen per decision."""
    game, history, screens = new_game(seed, scenario), [], []
    while game.deal.status == "active":
        screens.append((game, history[:], ask("screen", seed, scenario, history)["screen"]))
        actions = policy.decide(game)
        history.append([f"sell:{a.loan}" if isinstance(a, Sell) else f"buy:{a.offer}" for a in actions])
        game = step(game, actions).game
    return screens


GAMES = {(seed, s): played(seed, s) for s in SCENARIOS for seed in (1, 2)}
ALL = pytest.mark.parametrize("game", GAMES)


def rows(screen):
    return {r["id"]: r for r in screen["compliance"]}


@ALL
def test_every_row_shows_its_rule_formula_and_values(game):
    for _, _, screen in GAMES[game]:
        json.dumps(screen["compliance"], allow_nan=False)
        for r in screen["compliance"]:
            assert r["name"] and r["value"] and r["limit"] and r["cushion"]
            assert r["detail"]["plain"].endswith(".") and r["detail"]["formula"] and r["detail"]["inputs"]


@ALL
def test_the_formulas_of_the_table_are_right(game):
    checked = 0
    for _, _, screen in GAMES[game]:
        for r in screen["compliance"]:
            for line in r["detail"]["worked"]:
                left, right = line.split(" = ")
                tolerance = 0.0001 if right.endswith("%") else 0.12
                assert number(left) == pytest.approx(number(right), abs=tolerance, rel=1e-3), line
                assert number(right) == pytest.approx(number(r["value"].split(" ")[0]), rel=6e-3, abs=0.001), r
                checked += 1
    assert checked


@ALL
def test_oc_and_ic_are_those_the_cascade_would_test_today(game):
    """Run the coming quarter with no event: the first tests of the waterfall must agree."""
    for g, _, screen in GAMES[game]:
        nothing = replace(events_of(g, g.deal), defaults=frozenset(), prepayments=frozenset(), recoveries={}, prices={}, ratings={}, liquidate=False)
        first = next(t for t in run_quarter(g.deal, nothing).tests)
        table = rows(screen)
        if "oc:A/B" not in table:
            assert first.oc_ratio is None
            continue
        assert table["oc:A/B"]["value"] == f"{first.oc_ratio:.2%}"
        assert table["ic:A/B"]["value"] == f"{first.ic_ratio:.2%}"


@ALL
def test_the_table_and_the_simple_view_agree(game):
    """Both views come from the same figures, whatever they are called."""
    for _, _, screen in GAMES[game]:
        table = rows(screen)
        meters = {m["id"]: m for m in screen["meters"]}
        closed = any(r["state"] == "bad" for i, r in table.items() if i.startswith("oc:") and i != "oc:Reinvestment")
        assert closed == (meters["room"]["word"] == "Gate closed")
        simple = {r["id"]: r for r in screen["rules"]}
        assert set(simple) == {"score", "margin", "life", "companies"}
        for key, r in simple.items():
            assert (r["value"], r["state"]) == (table[key]["value"], table[key]["state"])
            assert not JARGON.search(f"{r['name']} {r['plain']}")


def test_a_draft_shows_the_table_after_the_trades():
    screen = ask("screen", 1, "base", [])["screen"]
    risky = next(x for x in screen["loans"] if x["rating"] == "CCC")
    after = {r["id"]: r for r in ask("draft", 1, "base", [], actions=[f"sell:{risky['id']}"])["draft"]["compliance"]}
    before = rows(screen)
    assert set(after) == set(before)
    assert after["score"]["verdict"] == "better" and after["score"]["value"] != before["score"]["value"]
    assert after["companies"]["verdict"] == "worse"
    assert after["oc:A/B"]["verdict"] == "worse"  # sold below par


def test_professional_words_for_a_loan():
    screen = ask("screen", 1, "base", [])["screen"]
    for row in screen["loans"]:
        assert re.fullmatch(r"E\+\d+", row["pro"]["margin"]) and re.fullmatch(r"\d+\.\d\d", row["pro"]["price"])
        assert row["pro"]["life"].endswith("y")
    for row in screen["offers"]:
        assert row["pro"]["settles"].startswith("T+")


def test_the_opening_book_is_the_one_the_scores_describe():
    assert {i.rating for i in opening_book()} == set(quality.SCORE)
    assert isinstance(limits(0), Quality)
