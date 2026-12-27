import pytest

from engine.coverage import (
    adjusted_par,
    ic_cure,
    oc_cure_from_interest,
    oc_cure_from_principal,
    reinvestment_need,
)
from engine.deal import Loan


def value(loans, cash=0.0, recovery=0.65):
    return adjusted_par(loans, cash, recovery, ccc_limit=0.075, discount_threshold=0.80).total


def test_cure_amounts_from_the_spec():
    # SPEC 4.4: N = 360, D = 292, trigger 127%.
    assert oc_cure_from_interest(360, 292, 1.27) == pytest.approx(8.5354, abs=5e-5)
    assert oc_cure_from_principal(360, 292, 1.27) == pytest.approx(40.1481, abs=5e-5)


def test_no_cure_when_the_test_passes():
    assert oc_cure_from_interest(400, 292, 1.27) == 0
    assert oc_cure_from_principal(400, 292, 1.27) == 0


def test_reinvestment_need_adds_to_the_numerator():
    x = reinvestment_need(385, 362, 1.07)
    assert x == pytest.approx(2.34)
    assert (385 + x) / 362 == pytest.approx(1.07)


def test_ic_cure_within_the_senior_class():
    # Interest due is 1.0 + 0.5. With 1.2 available and a 120% trigger, only 1.0 may be due.
    x = ic_cure(1.2, 1.2, [(100, 0.01), (25, 0.02)])
    assert x == pytest.approx(50)


def test_ic_cure_continues_with_the_next_class():
    # 0.25 may be due: all of A (1.0) and half of B (0.25) must go.
    x = ic_cure(0.3, 1.2, [(100, 0.01), (25, 0.02)])
    assert x == pytest.approx(112.5)


def test_ic_cure_with_no_interest_repays_everything():
    assert ic_cure(0, 1.2, [(100, 0.01), (25, 0.02)]) == pytest.approx(125)


def test_performing_loans_count_at_par_and_cash_counts():
    assert value([Loan("a", 100, 0.04, price=0.9)], cash=7) == 107


@pytest.mark.parametrize("price, expected", [(0.55, 55), (0.80, 65)])
def test_defaulted_loan_counts_at_the_lower_of_price_and_recovery(price, expected):
    assert value([Loan("a", 100, 0.04, price=price, defaulted=True)]) == pytest.approx(expected)


@pytest.mark.parametrize("bought_at, expected", [(0.79, 79), (0.80, 100)])
def test_deep_discount_purchase_counts_at_its_price(bought_at, expected):
    assert value([Loan("a", 100, 0.04, purchase_price=bought_at)]) == pytest.approx(expected)


def test_only_the_ccc_excess_is_marked_to_market_cheapest_first():
    book = [
        Loan("good", 900, 0.04),
        Loan("c1", 50, 0.06, rating="CCC", price=0.70),
        Loan("c2", 50, 0.06, rating="CCC", price=0.90),
    ]
    # The limit is 7.5% of 1,000 = 75, so 25 is in excess, taken from the cheapest loan.
    assert value(book) == pytest.approx(1000 - 25 * 0.30)


def test_ccc_excess_can_span_several_loans():
    book = [
        Loan("good", 850, 0.04),
        Loan("c1", 50, 0.06, rating="CCC", price=0.70),
        Loan("c2", 100, 0.06, rating="CCC", price=0.90),
    ]
    assert value(book) == pytest.approx(1000 - 50 * 0.30 - 25 * 0.10)


def test_overlapping_haircuts_are_not_added_up():
    book = [
        Loan("good", 900, 0.04),
        Loan("c1", 100, 0.06, rating="CCC", price=0.60, purchase_price=0.75),
    ]
    # 25 of excess at the lower value (0.60), the other 75 at the purchase price.
    assert value(book) == pytest.approx(900 + 25 * 0.60 + 75 * 0.75)
