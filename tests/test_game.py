"""Trades, settlement and the game loop."""

from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from engine import game
from engine.credit import SCENARIOS, opening_book, world
from engine.deal import Loan
from engine.game import Buy, Sell, TradeError, new_game, observe, preview, step
from engine.settlement import Settlement, first_quarter_interest, settlement_for
from engine.waterfall import QuarterEvents
from tests.helpers import M, loans, run

# ---------------------------------------------------------------- settlement


def test_a_loan_that_settles_on_time_earns_from_the_day_it_arrives():
    """EUR 5m at 2% + 4%, target day 14, arrives on day 14 of 91: 77 days of interest."""
    got = first_quarter_interest(5 * M, 0.99, 0.02, 0.04, 91, Settlement(target_day=14, day=14))
    assert got.interest == pytest.approx(5 * M * 0.06 * 77 / 360)
    assert got.compensation == 0
    assert got.missed == pytest.approx(5 * M * 0.06 * 14 / 360)


def test_a_late_loan_pays_compensation_from_the_target_day():
    """Target day 14, arrives on day 42: 28 late days.

    The buyer receives the interest of those days, 5m x 6% x 28/360 = 23,333.33, and pays the cost
    of funding the price, 4.95m x 2% x 28/360 = 7,700.00. Compensation: 15,633.33.
    """
    got = first_quarter_interest(5 * M, 0.99, 0.02, 0.04, 91, Settlement(target_day=14, day=42))
    assert got.interest == pytest.approx(5 * M * 0.06 * 49 / 360)
    assert got.compensation == pytest.approx(15_633.33, abs=0.005)
    assert got.missed == pytest.approx(5 * M * 0.06 * 42 / 360 - 15_633.33, abs=0.005)


def test_arriving_early_is_not_compensated():
    got = first_quarter_interest(5 * M, 0.99, 0.02, 0.04, 91, Settlement(target_day=14, day=7))
    assert got.compensation == 0
    assert got.interest == pytest.approx(5 * M * 0.06 * 84 / 360)


def test_targets_are_10_business_days_for_par_and_20_for_distressed():
    issuer = opening_book()[0]
    assert settlement_for(issuer, price=0.99).target_day == 14
    assert settlement_for(issuer, price=0.89).target_day == 28


def test_funds_and_pending_kyc_are_slower():
    bank = opening_book()[0]
    assert settlement_for(replace(bank, counterparty="fund"), 0.99).day > settlement_for(bank, 0.99).day
    assert settlement_for(replace(bank, kyc_done=False), 0.99).day > settlement_for(bank, 0.99).day


def test_the_engine_uses_the_settlement_of_a_new_loan():
    late = Settlement(target_day=14, day=42)
    book = (*loans(9), replace(loans(10)[9], settlement=late, purchase_price=0.99))
    r = run(QuarterEvents(days=90, euribor=0.02), book=book)
    whole = 9 * 10 * M * 0.0575 * 90 / 360
    new = first_quarter_interest(10 * M, 0.99, 0.02, 0.0375, 90, late)
    assert r.interest_collected == pytest.approx(whole + new.interest + new.compensation)
    assert r.settlement_cost == pytest.approx(new.missed)
    assert all(loan.settlement is None for loan in r.state.loans)  # a normal loan from now on


# ---------------------------------------------------------------- trades


def fresh(seed=1, scenario="base"):
    return new_game(seed, scenario)


def test_selling_turns_a_loan_into_principal_cash_at_the_bid():
    g = fresh()
    view = observe(g)
    line = view.loans[0]
    after = preview(g, [Sell(line.id)])
    assert after.cash == pytest.approx(line.par * line.bid)
    assert line.bid < world(1, "base").paths[line.id].prices[0]
    assert line.id not in {loan.id for loan in after.deal.loans}


def test_buying_uses_only_the_cash_available():
    g = fresh()
    first, second = observe(g).loans[:2]
    offer = observe(g).offers[0]
    after = preview(g, [Sell(first.id), Buy(offer.id)])
    cash = first.par * first.bid
    bought = next(loan for loan in after.deal.loans if loan.id == offer.id)
    assert bought.par == pytest.approx(min(offer.par, cash / offer.ask))
    assert bought.purchase_price == offer.ask
    assert after.cash == pytest.approx(cash - bought.par * offer.ask)


def test_nothing_can_be_bought_without_cash():
    g = fresh()
    with pytest.raises(TradeError, match="cash"):
        preview(g, [Buy(observe(g).offers[0].id)])


def test_three_actions_at_most():
    g = fresh()
    with pytest.raises(TradeError, match="3"):
        preview(g, [Sell(line.id) for line in observe(g).loans[:4]])


def test_a_loan_cannot_be_sold_twice_or_invented():
    g = fresh()
    one = Sell(observe(g).loans[0].id)
    with pytest.raises(TradeError):
        preview(g, [one, one])
    with pytest.raises(TradeError):
        preview(g, [Sell("L99")])
    with pytest.raises(TradeError):
        preview(g, [Buy("Q2-1")])  # not offered yet


def test_no_purchases_after_the_reinvestment_period():
    g = fresh()
    for _ in range(8):
        g = step(g, []).game
    view = observe(g)
    assert view.offers == ()
    with pytest.raises(TradeError):
        preview(g, [Sell(view.loans[0].id), Buy("Q8-1")])
    step(g, [Sell(view.loans[0].id)])  # selling is still possible


def test_no_purchases_while_a_coverage_test_fails():
    g = fresh()
    weak = replace(g.deal, loans=g.deal.loans[:70])  # 350m of loans for 362m of debt
    with pytest.raises(TradeError, match="safety check"):
        preview(replace(g, deal=weak), [Sell(weak.loans[0].id), Buy(observe(g).offers[0].id)])


def test_limits_block_a_trade_that_makes_things_worse():
    g = fresh()
    offer = observe(g).offers[0]
    sold = observe(g).loans[0]
    # Move enough loans to the sector of the offer to pass 15%.
    crowded = tuple(
        replace(loan, sector=offer.sector if n < 14 else "Other") for n, loan in enumerate(g.deal.loans)
    )
    g = replace(g, deal=replace(g.deal, loans=crowded))
    other = next(loan.id for loan in crowded if loan.sector == "Other" and loan.id != sold.id)
    same = [loan.id for loan in crowded if loan.sector == offer.sector][:2]
    with pytest.raises(TradeError, match="15%"):
        preview(g, [Sell(other), Buy(offer.id)])
    preview(g, [*map(Sell, same), Buy(offer.id)])  # EUR 10m out, 7.5m in: the sector does not grow


def test_ccc_limit():
    g = fresh()
    book = tuple(replace(loan, rating="CCC" if n < 8 else "B") for n, loan in enumerate(g.deal.loans))
    g = replace(g, deal=replace(g.deal, loans=book))
    with pytest.raises(TradeError, match="CCC"):
        game.check_limits(book, (*book[:-1], replace(book[-1], id="x", rating="CCC")), 0.0, 0.0)
    game.check_limits(book, (*book[1:], replace(book[0], id="x")), 0.0, 0.0)  # one CCC for another


# ---------------------------------------------------------------- the loop


def test_first_quarter_without_events_matches_the_specification():
    """Same totals as section 5 of SPEC.md, if nobody defaults in the first quarter."""
    seed = next(s for s in range(100) if not any(p.default_quarter == 1 for p in world(s, "base").paths.values()))
    r = step(fresh(seed), []).result
    assert r.interest_collected == pytest.approx(5_813_889, abs=1)


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_a_game_ends_after_12_quarters_or_on_default(scenario):
    for seed in range(10):
        g, count = fresh(seed, scenario), 0
        while g.deal.status == "active":
            g, count = step(g, []).game, count + 1
        assert count == 12 or g.deal.status == "event_of_default"
        with pytest.raises(ValueError):
            step(g, [])


def test_decisions_do_not_change_the_fate_of_other_loans():
    a = b = fresh(4, "recession")
    victim = observe(a).loans[3].id
    b = step(b, [Sell(victim)]).game
    a = step(a, []).game
    for _ in range(6):
        rest = {loan.id: loan.rating for loan in a.deal.loans if loan.id != victim}
        assert {loan.id: loan.rating for loan in b.deal.loans} == rest
        a, b = step(a, []).game, step(b, []).game


def test_step_does_not_change_the_game_it_receives():
    g = fresh()
    before = repr(g)
    step(g, [Sell(observe(g).loans[0].id)])
    assert repr(g) == before


def test_the_player_sees_no_future():
    """What is shown must not contain the paths, only what is known today."""
    text = repr(observe(fresh(2, "severe")))
    for word in ("default_quarter", "recovery", "luck", "settlement"):
        assert word not in text


@settings(max_examples=60, deadline=None)
@given(seed=st.integers(0, 10_000), scenario=st.sampled_from(list(SCENARIOS)), data=st.data())
def test_no_cash_is_created_or_lost_whatever_the_player_does(seed, scenario, data):
    g = fresh(seed, scenario)
    while g.deal.status == "active":
        view = observe(g)
        actions = []
        for _ in range(data.draw(st.integers(0, 3))):
            pool = [Sell(x.id) for x in view.loans] + [Buy(x.id) for x in view.offers]
            pick = data.draw(st.sampled_from(pool)) if pool else None
            try:
                if pick:
                    preview(g, [*actions, pick])
                    actions.append(pick)
            except TradeError:
                pass
        before, turn = g, step(g, actions)
        g, r = turn.game, turn.result
        traded = sum(t.cash for t in turn.trades)
        cash_in = traded + r.interest_collected + r.principal_collected + r.sale_proceeds
        out = sum(p.amount for p in r.payments if p.destination != "principal_cash")
        assert cash_in == pytest.approx(out + g.deal.principal_cash - before.deal.principal_cash, abs=0.01)
        assert min(*g.deal.balances, *g.deal.deferred, g.deal.principal_cash) >= 0
        assert all(isinstance(loan, Loan) and loan.par > 0 for loan in g.deal.loans)
