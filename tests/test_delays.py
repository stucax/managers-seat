"""The study of slow deliveries: the rule it changes, and whether it can be repeated."""

import json

import pytest

from engine.game import Buy, new_game, step
from engine.settlement import Delivery, Settlement, first_quarter_interest
from research.delays import DAYS_TO_ARRIVE, OUTPUT, SAMPLE, SCENARIOS, plan_of, replay, sample
from tests.test_explain import JARGON

SAVED = json.loads(OUTPUT.read_text(encoding="utf-8"))

TARGET = Settlement(target_day=14, day=40)


def missed(s: Settlement) -> float:
    return first_quarter_interest(5_000_000, 0.99, 0.02, 0.04, 91, s).missed


def test_a_chosen_delivery_changes_the_day_and_keeps_the_target():
    assert Delivery(21).of(TARGET) == Settlement(14, 21)


def test_after_the_target_each_day_costs_only_the_funding():
    # By hand: interest of a day is 5m * 6% / 360 = 833.33; Euribor on the price is 4.95m * 2% / 360 = 275.
    assert missed(Delivery(0).of(TARGET)) == 0
    assert missed(Delivery(14).of(TARGET)) == pytest.approx(14 * 833.3333, abs=0.01)
    assert missed(Delivery(15).of(TARGET)) - missed(Delivery(14).of(TARGET)) == pytest.approx(275)


def test_without_compensation_each_day_costs_all_its_interest():
    late = Delivery(42, compensated=False).of(TARGET)
    assert missed(late) == pytest.approx(42 * 833.3333, abs=0.01)


def test_the_game_uses_the_chosen_delivery():
    first = plan_of(3, "base")[0]
    assert any(isinstance(action, Buy) for action in first)
    costs = [step(new_game(3, "base", Delivery(day)), first).result.settlement_cost for day in (0, 28)]
    assert costs[0] == 0 < costs[1]


def test_every_version_makes_the_same_purchases_and_is_repeatable():
    plan = plan_of(3, "base")
    runs = [replay(3, "base", plan, Delivery(d)) for d in DAYS_TO_ARRIVE]
    assert len({r.bought for r in runs}) == 1
    assert [r.missed for r in runs] == sorted(r.missed for r in runs)
    assert replay(3, "base", plan, Delivery(28)) == runs[DAYS_TO_ARRIVE.index(28)]


def test_the_saved_results_can_be_repeated():
    assert SAVED["sample"] == [sample(s, seed) for s in SCENARIOS for seed in range(SAMPLE)], (
        "Run: uv run python -m research.delays"
    )


@pytest.mark.parametrize("row", SAVED["check"], ids=lambda r: r["scenario"])
def test_the_conclusions_hold_in_both_economies(row):
    paid, unpaid = (dict(zip(DAYS_TO_ARRIVE, row[k], strict=True)) for k in ("paid", "unpaid"))
    assert paid[7] - paid[0] > paid[28] - paid[14]  # a week before the target against two weeks after it
    assert unpaid[56] > 1.8 * paid[56]
    assert row["largest_error"] < 0.05 * paid[56]


def test_the_page_uses_everyday_words():
    texts = [SAVED["headline"], SAVED["scale"], *(f["title"] + f["text"] for f in SAVED["findings"])]
    assert [t for t in texts if JARGON.search(t)] == []
