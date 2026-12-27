"""The three fixed stories, and the frames the app plays."""

import json

import pytest

from engine.stories import STORIES, play
from engine.view import eur, story_view

RESULTS = {story.id: play(story) for story in STORIES}
VIEWS = {story.id: story_view(story) for story in STORIES}
ALL = pytest.mark.parametrize("story", list(RESULTS))


def equity(result):
    return sum(p.amount for p in result.payments if p.destination == "equity")


def failed(result):
    return {t.name for t in result.tests if t.stage == "interest" and not t.passed}


@ALL
def test_every_story_has_8_reinvestment_and_4_amortisation_quarters(story):
    results = RESULTS[story]
    assert len(results) == 12
    assert results[-1].state.status == "closed"


def test_calm_story_passes_every_test_and_always_pays_the_equity():
    results = RESULTS["calm"]
    assert all(not failed(r) for r in results)
    assert all(equity(r) > 0 for r in results)
    assert results[-1].state.balances == (0,) * 5


def test_recovery_story_cuts_the_equity_off_and_then_pays_it_again():
    results = RESULTS["recovery"]
    dry = [r.quarter for r in results if equity(r) == 0]
    assert dry and dry[0] > 2
    assert all(equity(r) > 0 for r in results if r.quarter > dry[-1])
    assert dry[-1] < 8
    # The early warning comes before the Class E test.
    first = {name: min(r.quarter for r in results if name in failed(r)) for name in ("Reinvestment", "E")}
    assert first["Reinvestment"] < first["E"]
    assert results[-1].state.balances == (0,) * 5


def test_crisis_story_reaches_the_ab_test_but_classes_a_and_b_are_repaid():
    results = RESULTS["crisis"]
    assert any("A/B" in failed(r) for r in results)
    assert any(r.state.deferred[2] > 0 for r in results)
    a, b, c, d, e = results[-1].state.balances
    assert (a, b) == (0, 0)
    assert e > 0
    assert sum(equity(r) for r in results) < 38_000_000


@ALL
def test_frames_contain_every_euro_paid(story):
    for quarter, result in zip(VIEWS[story]["quarters"], RESULTS[story], strict=True):
        shown = sum(f["amount"] for f in quarter["frames"] if f["kind"] == "payment")
        assert shown == pytest.approx(sum(p.amount for p in result.payments))


@ALL
def test_every_frame_has_a_sentence_and_a_full_picture(story):
    view = VIEWS[story]
    levels = [level["id"] for level in view["levels"]]
    for quarter in view["quarters"]:
        assert len(quarter["summary"]) == 3 and all(quarter["summary"])
        for f in quarter["frames"]:
            assert f["text"].endswith(".")
            assert list(f["levels"]) == levels
            assert all(0 <= x["fill"] <= 1 for x in f["levels"].values())
            assert 0 <= f["flow"] <= 1


@ALL
def test_a_failed_test_is_shown_before_the_cash_it_redirects(story):
    for quarter in VIEWS[story]["quarters"]:
        for before, f in zip(quarter["frames"], quarter["frames"][1:]):
            if f["kind"] == "payment" and f["diverted"]:
                assert before["kind"] == "test" or before["diverted"]


def test_the_crisis_ends_by_saying_who_gets_nothing():
    last = VIEWS["crisis"]["quarters"][-1]["frames"][-1]
    assert last["text"] == "The cash has run out. Class E, the manager and the owners get nothing more."


def test_view_is_valid_json():
    json.dumps(VIEWS, allow_nan=False)


@pytest.mark.parametrize(
    "amount, text",
    [(5_813_889, "€5.81m"), (248_000_000, "€248.0m"), (50_555, "€51k"), (999_999, "€1.00m"), (12, "€12"), (0, "€0")],
)
def test_amounts_are_easy_to_read(amount, text):
    assert eur(amount) == text
