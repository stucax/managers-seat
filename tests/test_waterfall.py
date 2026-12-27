"""Rules that the hand-built case does not exercise."""

import copy
from dataclasses import replace

import pytest

from engine.deal import NoteClass, new_deal
from engine.metrics import irr
from engine.rules import RULES
from engine.waterfall import QuarterEvents, run_quarter
from tests.helpers import M, loans, paid, run, small_params, test_of

Q = QuarterEvents(days=90, euribor=0.02)


def ids(*numbers):
    return frozenset(f"L{n:02d}" for n in numbers)


# ---------------------------------------------------------------- loans


def test_euribor_floor_applies_to_loans_and_notes():
    result = run(QuarterEvents(days=90, euribor=-0.01))
    assert result.interest_collected == pytest.approx(100 * M * 0.0375 / 4)
    assert paid(result, "interest:A") == pytest.approx(62 * M * 0.013 / 4)


def test_defaulted_loan_pays_nothing_now_or_later():
    first = run(replace(Q, defaults=ids(1), prices={"L01": 0.5}))
    second = run_quarter(first.state, Q)
    expected = 90 * M * 0.0575 / 4
    assert first.interest_collected == pytest.approx(expected)
    assert second.interest_collected == pytest.approx(expected)


def test_recovery_arrives_as_principal_and_removes_the_loan():
    first = run(replace(Q, defaults=ids(1), prices={"L01": 0.5}))
    second = run_quarter(first.state, replace(Q, recoveries={"L01": 6 * M}))
    assert second.principal_collected == 6 * M
    assert "L01" not in {loan.id for loan in second.state.loans}


@pytest.mark.parametrize(
    "events",
    [
        {"defaults": ids(99)},
        {"defaults": ids(1), "prepayments": ids(1)},
        {"recoveries": {"L01": 1.0}},
        {"prices": {"nope": 0.5}},
    ],
)
def test_impossible_events_are_refused(events):
    with pytest.raises(ValueError):
        run(replace(Q, **events))


# ---------------------------------------------------------------- A/B and IC tests


def test_failed_ab_test_leaves_class_c_unpaid_and_defers_its_interest():
    # Three defaults: N = 70 + 3 x 3 = 79, against 76 of A and B.
    events = replace(Q, defaults=ids(1, 2, 3), prices={i: 0.3 for i in ids(1, 2, 3)})
    result = run(events)
    due = 12 * M * 0.05 / 4
    assert not test_of(result, "A/B").passed
    assert paid(result, "interest:C") == 0
    assert result.state.deferred == (0, 0, pytest.approx(due))
    assert paid(result, to="equity") == 0


def test_deferred_interest_earns_interest_and_is_repaid():
    result = run(deferred=(0.0, 0.0, 100_000.0))
    assert paid(result, "interest:C") == pytest.approx(12_100_000 * 0.05 / 4)
    assert paid(result, "deferred:C") == pytest.approx(100_000)
    assert result.state.deferred == (0, 0, 0)


def test_deferred_interest_counts_as_debt_in_the_oc_test():
    result = run(deferred=(0.0, 0.0, 100_000.0))
    assert test_of(result, "C").debt == pytest.approx(88_100_000)


def ic_params(trigger):
    c = small_params().classes
    return small_params(classes=(c[0], replace(c[1], ic_trigger=trigger), c[2]))


def test_ic_cure_from_interest_brings_the_ratio_back_to_the_trigger():
    # At 90 days the A/B IC ratio is about 214%.
    result = run(params=ic_params(2.15))
    test = test_of(result, "A/B")
    assert not test.passed and test.oc_ratio > test.oc_trigger
    assert test.cure_paid == pytest.approx(test.cure_due)
    left = 62 * M - test.cure_paid
    due_after = left * 0.033 / 4 + 14 * M * 0.039 / 4
    assert test.interest_available / due_after == pytest.approx(2.15)


def test_when_two_tests_fail_the_largest_cure_is_paid():
    params = ic_params(2.15)
    c = params.classes
    params = replace(params, classes=(c[0], replace(c[1], oc_trigger=1.3158), c[2]))
    test = test_of(run(params=params), "A/B")
    oc_need = 76 * M - 100 * M / 1.3158
    assert oc_need > 0
    assert test.cure_due > oc_need
    assert test.oc_after > test.oc_trigger
    # The larger cure, not the sum of the two: the IC ratio ends exactly on its trigger.
    due_after = (62 * M - test.cure_paid) * 0.033 / 4 + 14 * M * 0.039 / 4
    assert test.interest_available / due_after == pytest.approx(2.15)


def test_class_c_ic_test_counts_the_ab_cure_as_already_paid():
    result = run(params=ic_params(2.15))
    ab, c = test_of(result, "A/B"), test_of(result, "C")
    expected = ab.interest_due - ab.cure_paid * 0.033 / 4 + 12 * M * 0.05 / 4
    assert ab.cure_paid > 0
    assert c.interest_due == pytest.approx(expected)


# ---------------------------------------------------------------- reinvestment test


def rein(trigger, **changes):
    return run(replace(Q, reinvesting=True, **changes), params=small_params(reinvestment_trigger=trigger))


def test_reinvestment_test_keeps_what_it_needs():
    result = rein(1.137)  # needs 1.137 x 88m - 100m = 56,000
    assert paid(result, "reinvestment") == pytest.approx(56_000)
    assert result.state.principal_cash == pytest.approx(56_000)
    assert paid(result, to="equity") > 0
    assert test_of(result, "Reinvestment").oc_after == pytest.approx(1.137)
    # The cash kept is an asset in the tests that follow.
    assert test_of(result, "C", "principal").adjusted_par == pytest.approx(100_056_000)


def test_reinvestment_test_takes_at_most_half():
    result = rein(1.30)
    left_before = paid(result, "reinvestment") + paid(result, "sub_fee") + paid(result, to="equity")
    assert paid(result, "reinvestment") == pytest.approx(left_before / 2)


def test_reinvestment_test_is_off_in_the_amortisation_period():
    result = run(params=small_params(reinvestment_trigger=1.30))
    assert paid(result, "reinvestment") == 0


# ---------------------------------------------------------------- principal


def test_principal_covers_a_senior_interest_shortfall():
    # Every loan prepaid last quarter: there is cash, but no interest.
    book = loans(1, par=1.0)
    result = run(params=small_params(), book=book, principal_cash=100.0 * M)
    assert paid(result, "interest:A") == pytest.approx(62 * M * 0.033 / 4)
    assert paid(result, "interest:B") == pytest.approx(14 * M * 0.039 / 4)
    assert result.state.status == "active"
    # The principal used is no longer an asset in the tests that follow.
    used = sum(p.amount for p in result.payments if p.rule == "shortfall")
    assert test_of(result, "A/B", "principal").adjusted_par == pytest.approx(100 * M + 1 - used)


def test_deferred_interest_is_repaid_before_the_principal_of_its_class():
    # No interest, and enough cash to repay A, B and only part of C.
    book = loans(1, par=1.0)
    result = run(book=book, principal_cash=80.0 * M, deferred=(0.0, 0.0, 100_000.0))
    assert result.state.balances[:2] == (0, 0)
    assert result.state.deferred[2] == 0
    assert 0 < result.state.balances[2] < 12 * M


def test_amortisation_pays_the_notes_in_order():
    result = run(replace(Q, prepayments=ids(*range(1, 8))))
    assert result.state.balances == (0, pytest.approx(6 * M), 12 * M)


def test_reinvestment_period_keeps_principal_as_cash():
    result = run(replace(Q, reinvesting=True, prepayments=ids(1)))
    assert result.state.principal_cash == pytest.approx(10 * M)
    assert result.state.balances[0] == 62 * M


# ---------------------------------------------------------------- end of the deal


def test_missing_class_a_interest_ends_the_deal():
    everything = frozenset(loan.id for loan in loans())
    result = run(replace(Q, defaults=everything, prices={i: 0.5 for i in everything}))
    assert result.state.status == "event_of_default"
    assert result.state.loans == ()
    # 50m of proceeds: fees and Class A only.
    assert paid(result, to="A") > 49 * M
    assert paid(result, to="B") == 0
    assert paid(result, to="equity") == 0
    with pytest.raises(ValueError):
        run_quarter(result.state, Q)


def test_liquidation_pays_everyone_and_closes_the_deal():
    result = run(replace(Q, liquidate=True))
    assert result.sale_proceeds == 100 * M
    assert result.state.balances == (0, 0, 0)
    assert result.state.status == "closed"


def test_no_incentive_fee_below_the_hurdle():
    result = run(replace(Q, liquidate=True, prices={loan.id: 0.98 for loan in loans()}))
    assert paid(result, "incentive_fee") == 0


def test_incentive_fee_is_20_percent_above_the_hurdle():
    result = run(replace(Q, liquidate=True, prices={loan.id: 1.05 for loan in loans()}))
    fee = paid(result, "incentive_fee")
    hurdle = 12 * M * 1.12 ** (90 / 365)
    total = paid(result, to="equity") + fee
    assert fee == pytest.approx(0.20 * (total - hurdle))
    assert irr(result.state.equity_flows) > 0.12


def test_incentive_fee_also_applies_to_interest():
    # An equity that has already been repaid twice over is above the hurdle.
    result = run(equity_flows=((0, -12.0 * M), (0, 24.0 * M)))
    fee = paid(result, "incentive_fee")
    assert fee > 0
    assert fee == pytest.approx(0.25 * paid(result, to="equity"))


# ---------------------------------------------------------------- records


def test_every_payment_has_a_known_rule_formula_and_inputs():
    result = run(replace(Q, defaults=ids(1), prepayments=ids(2), prices={"L01": 0.3}))
    assert result.payments
    for p in result.payments:
        assert RULES[p.rule].plain and RULES[p.rule].formula
        assert p.inputs
        assert p.source and p.destination


def test_the_input_state_is_not_changed():
    state = new_deal(small_params(), loans())
    before = copy.deepcopy(state)
    run_quarter(state, replace(Q, defaults=ids(1), prices={"L01": 0.4}))
    assert state == before


def test_deal_without_triggers_on_the_last_class():
    classes = (*small_params().classes, NoteClass("D", 1 * M, 0.05, deferrable=True))
    result = run(params=small_params(classes=classes))
    assert paid(result, "interest:D") == pytest.approx(1 * M * 0.07 / 4)
    assert [t.name for t in result.tests if t.stage == "interest"] == ["A/B", "C"]
