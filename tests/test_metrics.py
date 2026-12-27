import pytest

from engine.metrics import hurdle_balance, irr


def test_irr_of_one_year():
    assert irr([(0, -100), (365, 112)]) == pytest.approx(0.12, abs=1e-9)


def test_irr_compounds_over_two_years():
    assert irr([(0, -100), (730, 121)]) == pytest.approx(0.10, abs=1e-9)


def test_negative_irr():
    assert irr([(0, -100), (365, 60)]) == pytest.approx(-0.40, abs=1e-9)


def test_total_loss_is_minus_100_percent():
    assert irr([(0, -100), (365, 0)]) == -1.0
    assert irr([(0, -100)]) == -1.0


def test_hurdle_balance_is_what_brings_the_irr_to_the_hurdle():
    flows = [(0, -100), (182, 5)]
    x = hurdle_balance(flows, 365, 0.12)
    assert irr(flows + [(365, x)]) == pytest.approx(0.12, abs=1e-9)


def test_hurdle_balance_is_zero_once_reached():
    assert hurdle_balance([(0, -100), (365, 200)], 400, 0.12) == 0
