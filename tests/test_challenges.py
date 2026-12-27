"""The three short decisions. The page shows saved results, so they must be those of today's engine."""

import json

import pytest

from engine.game import preview
from research.challenges import CHALLENGES, FUTURES, OUTPUT, SAMPLE, actions, described, play, start
from tests.test_explain import JARGON

SAVED = json.loads(OUTPUT.read_text(encoding="utf-8"))
ALL = pytest.mark.parametrize("c", CHALLENGES, ids=lambda c: c.id)
AGAIN = "Run: uv run python -m research.challenges"


def saved(c):
    return next(x for x in SAVED["challenges"] if x["id"] == c.id)


@ALL
def test_both_choices_are_allowed(c):
    for choice in c.choices:
        preview(start(c), actions(choice))


@ALL
def test_the_saved_text_is_the_one_the_engine_gives(c):
    found = saved(c)
    assert {k: v for k, v in found.items() if k != "result"} == described(c), AGAIN


@ALL
def test_the_saved_results_can_be_repeated(c):
    for choice, received in zip(c.choices, saved(c)["result"]["sample"], strict=True):
        assert [round(play(c, choice, n).received) for n in range(SAMPLE)] == received, AGAIN


@ALL
def test_the_dilemma_is_real(c):
    """Each choice is the better one in at least a quarter of the futures, and all futures are counted."""
    bands = saved(c)["result"]["bands"]
    assert sum(b["share"] for b in bands) == pytest.approx(1)
    for side in (0, 1):
        assert sum(b["share"] for b in bands if b["side"] == side) > 0.25


@ALL
def test_the_question_uses_everyday_words(c):
    found = saved(c)
    asked = [found["title"], found["teaser"], *found["situation"]]
    asked += [text for choice in found["choices"] for text in choice.values()]
    assert [t for t in asked if JARGON.search(t)] == []


def test_the_page_says_how_many_futures_there_are():
    assert SAVED["futures"] == f"{FUTURES:,}"
