"""What the game screen shows: every sentence and figure comes from the engine."""

import json
from dataclasses import replace

import pytest

from engine import headlines
from engine.credit import SCENARIOS, opening_book, world
from engine.deal import Loan
from engine.game import new_game
from engine.play import _meters, _played, expected_losses, handle
from tests.test_explain import JARGON, number

GAMES = [(seed, scenario) for scenario in SCENARIOS for seed in (1, 2, 3)]


def screen(seed, scenario, history=()):
    return handle({"kind": "screen", "seed": seed, "scenario": scenario, "history": [list(x) for x in history]})["screen"]


def draft(seed, scenario, history, actions):
    return handle({"kind": "draft", "seed": seed, "scenario": scenario, "history": history, "actions": actions})


def play(seed, scenario):
    """Sell the first loan that needs attention, buy the first offer, every quarter."""
    history, screens = [], [screen(seed, scenario)]
    while screens[-1]["end"] is None:
        now = screens[-1]
        actions = [f"sell:{x['id']}" for x in now["loans"] if x["attention"]][:1]
        actions += [f"buy:{x['id']}" for x in now["offers"]][:1]
        while not draft(seed, scenario, history, actions)["ok"]:
            actions.pop()
        history.append(actions)
        screens.append(screen(seed, scenario, history))
    return screens


PLAYED = {game: play(*game) for game in GAMES}
ALL = pytest.mark.parametrize("game", GAMES)


@ALL
def test_a_game_can_be_played_to_the_end(game):
    screens = PLAYED[game]
    json.dumps(screens, allow_nan=False)
    assert [s["quarter"] for s in screens[:-1]] == list(range(1, len(screens)))
    end = screens[-1]["end"]
    assert end["title"] and end["people"] and end["irr_text"].endswith("%")


@ALL
def test_everyone_who_put_money_in_is_told_what_happened(game):
    history = ()
    while _played(*game, history)[0].deal.status == "active":
        history += ((),)
    deal, end = _played(*game, history)[0].deal, screen(*game, history)["end"]
    owed = [b + d for b, d in zip(deal.balances, deal.deferred, strict=True)]
    assert [x["id"] for x in end["people"]] == ["A", "B", "C", "D", "E", "equity"]
    assert [x["mood"] == "worried" for x in end["people"][:-1]] == [x > 1 for x in owed]


@ALL
def test_every_quarter_played_can_be_shown_in_the_cascade(game):
    for s in PLAYED[game][1:]:
        frames = s["last"]["frames"]
        assert len(s["last"]["borrowers"]["each"]) == 80
        assert len(s["last"]["summary"]) == 3
        for f in frames:
            assert f["text"].endswith(".")
            assert f["kind"] == "kept" or f["detail"]


@ALL
def test_the_formulas_shown_are_right(game):
    for s in PLAYED[game][1:]:
        for f in s["last"]["frames"]:
            for line in (f["detail"] or {}).get("worked", []):
                if " = " in line:
                    left, right = line.split(": ", 1)[-1].split(" = ")
                    tolerance = 0.0001 if right.endswith("%") else 200
                    assert number(left) == pytest.approx(number(right), abs=tolerance, rel=2e-5), line


def sentences(value):
    """Every piece of text meant for the simple view. The compliance table and "pro" are for professionals."""
    if isinstance(value, dict):
        for key, inner in value.items():
            if key not in ("detail", "table", "rating", "period", "compliance", "pro"):
                yield from sentences(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from sentences(inner)
    elif isinstance(value, str) and " " in value:
        yield value


@ALL
def test_the_screen_uses_everyday_words(game):
    assert [t for s in PLAYED[game] for t in sentences(s) if JARGON.search(t)] == []


def test_every_choice_says_what_it_can_gain_and_risk():
    s = screen(1, "base")
    for row in s["loans"] + s["offers"]:
        assert row["gain"].endswith(".") and row["danger"].endswith(".")
        assert 0 <= row["risk"] <= 5


def test_draft_shows_the_effect_without_playing():
    s = screen(1, "base")
    got = draft(1, "base", [], [f"sell:{s['loans'][0]['id']}"])
    assert got["ok"]
    effects = {e["id"]: e for e in got["draft"]["effects"]}
    assert effects["cash"]["before"] == "€0" and effects["cash"]["after"] != "€0"
    assert effects["interest"]["verdict"] == "worse"
    assert screen(1, "base") == s


def test_selling_a_fragile_loan_shows_the_risk_that_goes_away():
    fragile = next(x for x in screen(1, "base")["loans"] if x["risk"] == 5)
    got = draft(1, "base", [], [f"sell:{fragile['id']}"])
    effects = {e["id"]: e for e in got["draft"]["effects"]}
    assert effects["losses"]["verdict"] == "better"


def test_losses_to_expect_by_hand():
    """EUR 5m rated CCC. 0.955^4 = 0.831790, so 16.8210% fail in a year; 35% of that is lost: EUR 294,368."""
    loan = Loan("x", 5_000_000, 0.05, "CCC")
    assert expected_losses([loan]) == pytest.approx(5_000_000 * (1 - 0.955**4) * 0.35)
    assert expected_losses([loan]) == pytest.approx(294_368, abs=1)
    assert expected_losses([replace(loan, defaulted=True)]) == 0  # already lost


def test_a_trade_that_is_not_allowed_explains_why():
    s = screen(1, "base")
    got = draft(1, "base", [], [f"buy:{s['offers'][0]['id']}"])
    assert not got["ok"] and "cash" in got["error"]


def test_every_sector_has_good_and_bad_headlines():
    sectors = {i.sector for i in opening_book()}
    assert set(headlines.BAD) == set(headlines.GOOD) == sectors
    every = [text for group in (headlines.BAD, headlines.GOOD) for texts in group.values() for text in texts]
    assert len(set(every)) == len(every)


@ALL
def test_every_piece_of_news_has_a_headline_that_fits(game):
    count = 0
    for s in PLAYED[game]:
        for row in s["loans"] + s["offers"]:
            assert bool(row["headline"]) == bool(row["news"])
            if row["news"]:
                count += 1
                assert row["headline"] in {"bad": headlines.BAD, "good": headlines.GOOD}[row["news"]][row["sector"]]
            assert (row["flag"] == "bad") <= (row["news"] == "bad")
    assert count > 10


def test_headlines_do_not_depend_on_what_happens_next():
    """They use only the seed, the company, the quarter and the hint already shown."""
    assert headlines.headline(1, "L01", "Food", 3, "bad") == headlines.headline(1, "L01", "Food", 3, "bad")
    assert headlines.headline(1, "L01", "Food", 3, "") == ""


def test_a_check_repaired_to_its_minimum_is_open():
    """A repair stops exactly at the minimum, and that passes."""
    game = new_game(1, "base")
    owed = 362_000_000 * 1.06
    par = owed / 80
    deal = replace(game.deal, loans=tuple(replace(x, par=par, rating="B") for x in game.deal.loans))
    room = next(m for m in _meters(replace(game, deal=deal)) if m["id"] == "room")
    assert room["word"] == "Tight" and room["state"] == "warn"
    less = replace(deal, loans=deal.loans[1:])
    assert next(m for m in _meters(replace(game, deal=less)) if m["id"] == "room")["word"] == "Gate closed"


def test_nonsense_is_refused():
    assert not draft(1, "base", [], ["steal:L01"])["ok"]


def test_the_screen_does_not_reveal_the_future():
    text = json.dumps(screen(2, "severe"))
    assert "recovery" not in text and "luck" not in text


def test_news_reports_what_happened_last_quarter():
    for game in GAMES:
        for s in PLAYED[game][1:-1]:
            stopped = any("stopped paying" in line and "had stopped" not in line for line in s["last"]["summary"])
            assert stopped == any("stopped paying" in n["text"] for n in s["news"])


def test_money_recovered_does_not_include_loans_repaid_early():
    checked = 0
    for (seed, scenario), screens in PLAYED.items():
        w = world(seed, scenario)
        for s in screens[1:]:
            line = s["last"]["summary"][0]
            if "was recovered" in line:
                back = [i for i, p in w.paths.items() if p.default_quarter and p.default_quarter + 4 == s["last"]["quarter"]]
                most = sum(w.issuers[i].par * w.paths[i].recovery for i in back)
                assert float(line.split("m was")[0].removeprefix("€")) * 1e6 <= most + 5e3
                checked += 1
    assert checked
