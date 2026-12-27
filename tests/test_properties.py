"""Things that must hold for any deal and any sequence of events."""

import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from engine.deal import Loan, new_deal
from engine.waterfall import QuarterEvents, run_quarter
from tests.helpers import M, small_params

unit = st.floats(0, 1)


@st.composite
def histories(draw):
    count = draw(st.integers(2, 10))
    book = [
        Loan(
            f"L{i}",
            draw(st.floats(1, 20)) * M,
            draw(st.floats(0.02, 0.07)),
            rating=draw(st.sampled_from(["B", "CCC"])),
            price=draw(st.floats(0.3, 1.05)),
            purchase_price=draw(st.floats(0.6, 1.0)),
        )
        for i in range(count)
    ]
    params = small_params(reinvestment_trigger=draw(st.floats(1.0, 1.4)))
    quarters = []
    alive, defaulted = [loan.id for loan in book], []
    total = draw(st.integers(1, 5))
    for q in range(total):
        fate = {i: draw(st.sampled_from(["ok", "ok", "ok", "default", "prepay"])) for i in alive}
        recovered = {i: draw(unit) * M for i in defaulted if draw(st.booleans())}
        defaults = frozenset(i for i, f in fate.items() if f == "default")
        prepaid = frozenset(i for i, f in fate.items() if f == "prepay")
        quarters.append(
            QuarterEvents(
                days=draw(st.integers(89, 93)),
                euribor=draw(st.floats(-0.01, 0.06)),
                reinvesting=q < total // 2,
                liquidate=q == total - 1,
                defaults=defaults,
                prepayments=prepaid,
                recoveries=recovered,
            )
        )
        alive = [i for i in alive if fate[i] == "ok"]
        defaulted = [i for i in defaulted if i not in recovered] + sorted(defaults)
    return new_deal(params, book), quarters


def play(state, quarters):
    results = []
    for events in quarters:
        if state.status != "active":
            break
        result = run_quarter(state, events)
        results.append((state, result))
        state = result.state
    return results


@settings(max_examples=400, deadline=None)
@given(histories())
def test_cash_in_equals_cash_out_plus_change_in_cash(history):
    for before, r in play(*history):
        cash_in = r.interest_collected + r.principal_collected + r.sale_proceeds
        out = sum(p.amount for p in r.payments if p.destination != "principal_cash")
        change = r.state.principal_cash - before.principal_cash
        assert cash_in == pytest.approx(out + change, abs=0.001)


@settings(max_examples=400, deadline=None)
@given(histories())
def test_nothing_is_negative(history):
    for _, r in play(*history):
        s = r.state
        assert min(*s.balances, *s.deferred, s.principal_cash, s.sub_fee_arrears) >= 0
        assert all(p.amount >= 0 for p in r.payments)


@settings(max_examples=400, deadline=None)
@given(histories())
def test_no_principal_to_a_class_while_a_senior_one_is_owed(history):
    for before, r in play(*history):
        s = r.state
        for j in range(1, len(s.balances)):
            if s.balances[j] < before.balances[j]:
                assert all(s.balances[i] + s.deferred[i] < 0.001 for i in range(j))


@settings(max_examples=400, deadline=None)
@given(histories())
def test_a_full_oc_cure_ends_on_the_trigger(history):
    for _, r in play(*history):
        for t in r.tests:
            if t.binding == "oc" and t.cure_due > 0 and t.cure_paid == t.cure_due and t.oc_after:
                assert t.oc_after == pytest.approx(t.oc_trigger, rel=1e-6)


@settings(max_examples=400, deadline=None)
@given(histories())
def test_equity_and_class_c_get_no_interest_until_the_ab_test_is_cured(history):
    for _, r in play(*history):
        t = next((t for t in r.tests if t.name == "A/B" and t.stage == "interest"), None)
        if t and t.cure_paid < t.cure_due:
            late = [p for p in r.payments if p.source == "interest" and p.destination in ("C", "equity", "manager_sub")]
            assert sum(p.amount for p in late) == 0


@settings(max_examples=50, deadline=None)
@given(histories())
def test_same_events_same_result_and_valid_json(history):
    a = [r.to_dict() for _, r in play(*history)]
    b = [r.to_dict() for _, r in play(*history)]
    assert a == b
    json.dumps(a, allow_nan=False)
