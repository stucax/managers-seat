"""A second waterfall, written again from sections 3 and 4 of SPEC.md without using the engine's formulas.

Both versions play the same quarters and must agree to the cent. This finds slips in the code. It cannot
find a rule that was misread in the specification itself.
"""

import pytest

from engine import policy
from engine.game import events_of, new_game, preview, step

GAMES = 15  # per scenario

# Margin, OC trigger and IC trigger of each class.
CLASSES = {
    "A": (0.0130, None, None), "B": (0.0190, 1.27, 1.20), "C": (0.0230, 1.185, 1.10),
    "D": (0.0330, 1.105, 1.05), "E": (0.0575, 1.06, None),
}
TERMS = list(CLASSES.values())


class Pot:
    def __init__(self, amount: float):
        self.left = amount

    def take(self, wanted: float) -> float:
        paid = min(wanted, self.left)
        self.left -= paid
        return paid


def adjusted_par(loans, cash):
    """`loans`: (par, price, rating, defaulted, purchase price)."""
    good = [x for x in loans if not x[3]]
    paying = sum(x[0] for x in good)
    total = paying + cash + sum(x[0] * min(x[1], 0.65) for x in loans if x[3])
    total -= sum(x[0] * (1 - x[4]) for x in good if x[4] < 0.80)
    ccc = sorted((x for x in good if x[2] == "CCC"), key=lambda x: x[1])
    excess = max(0.0, sum(x[0] for x in ccc) - 0.075 * (paying + cash))
    for par, price, _, _, bought in ccc:
        part = min(excess, par)
        excess -= part
        total -= part * max(0.0, (bought if bought < 0.80 else 1.0) - price)
    return total


def second_version(deal, events) -> dict:
    year, euribor = events.days / 360, max(events.euribor, 0.0)
    rates = [(euribor + margin) * year for margin, _, _ in TERMS]
    paying = [x for x in deal.loans if not x.defaulted]
    base = sum(x.par for x in paying) + deal.principal_cash

    income = principal = 0.0
    kept = []
    for x in deal.loans:
        if not x.defaulted and x.id not in events.defaults:
            daily = x.par * (euribor + x.margin) / 360
            wait = min(x.settlement.day, events.days) if x.settlement else 0
            late = max(0, wait - x.settlement.target_day) if x.settlement else 0
            income += daily * (events.days - wait) + late * (daily - x.par * x.purchase_price * euribor / 360)
        if x.id in events.prepayments:
            principal += x.par
        elif x.id in events.recoveries:
            principal += events.recoveries[x.id]
        else:
            failed = x.defaulted or x.id in events.defaults
            kept.append((
                x.par, events.prices.get(x.id, x.price), events.ratings.get(x.id, x.rating), failed, x.purchase_price,
            ))

    n = adjusted_par(kept, deal.principal_cash + principal)
    balance, deferred = list(deal.balances), list(deal.deferred)
    opening = [b + d for b, d in zip(balance, deferred, strict=True)]
    repaid, received = [0.0] * 5, [0.0] * 5

    def repay(amount: float) -> float:
        done = 0.0
        for i in range(5):
            part = min(amount - done, balance[i] + deferred[i])
            old = min(part, deferred[i])
            deferred[i] -= old
            balance[i] -= part - old
            repaid[i] += part
            received[i] += part
            done += part
        return done

    def cure(i: int, coverage_income: float, with_principal: bool) -> float:
        _, oc, ic = TERMS[i]
        debt, need = sum(balance[: i + 1]) + sum(deferred[: i + 1]), 0.0
        if debt > 0 and n / debt < oc - 1e-9:
            need = (oc * debt - n) / (oc - 1) if with_principal else debt - n / oc
        if ic:
            left = [max(0.0, opening[j] - repaid[j]) for j in range(i + 1)]
            due = sum(owed * rates[j] for j, owed in enumerate(left))
            if due > 0 and coverage_income / due < ic - 1e-9:
                excess, repay_first = due - max(0.0, coverage_income) / ic, 0.0
                for j, owed in enumerate(left):
                    part = min(owed, max(0.0, excess) / rates[j])
                    repay_first += part
                    excess -= part * rates[j]
                need = max(need, repay_first)
        return min(need, debt)

    # Interest.
    pot = Pot(income)
    expenses, senior_fee = base * 0.0005 * year, base * 0.0015 * year
    covered = income - expenses - senior_fee
    short = [(None, due - pot.take(due)) for due in (expenses, senior_fee)]
    for i in range(5):
        due = opening[i] * rates[i]
        paid = pot.take(due)
        received[i] += paid
        if i < 2:
            short.append((i, due - paid))
        else:
            deferred[i] += due - paid
        if i > 0:
            pot.left -= repay(min(cure(i, covered, False), pot.left))
        old = pot.take(deferred[i])
        deferred[i] -= old
        received[i] += old
    cash = Pot(deal.principal_cash + principal)
    debt = sum(balance) + sum(deferred)
    if events.reinvesting and debt > 0 and n / debt < 1.07 - 1e-9:
        moved = pot.take(min(1.07 * debt - n, pot.left / 2))
        cash.left += moved
        n += moved
    fee = base * 0.0035 * year + deal.sub_fee_arrears
    arrears = fee - pot.take(fee)

    # Equity: all of it up to 12% a year, then 80%.
    flows, day, equity = list(deal.equity_flows), deal.day + events.days, 0.0

    def pay_equity(amount: float) -> float:
        to_hurdle = max(0.0, -sum(x * 1.12 ** ((day - when) / 365) for when, x in flows))
        paid = min(amount, to_hurdle) + 0.8 * max(0.0, amount - to_hurdle)
        flows.append((day, paid))
        return paid

    equity += pay_equity(pot.left)

    # Principal.
    for who, missing in short:
        paid = cash.take(missing)
        n -= paid
        if who is not None:
            received[who] += paid
            assert missing - paid < 1e-6, "Class A or B missed interest: not covered by this version"
    for i in range(1, 5):
        paid = repay(min(cure(i, covered, True), cash.left))
        cash.left -= paid
        n -= paid
    if events.liquidate:
        cash.left += sum(x[0] * x[1] for x in kept)
    if events.liquidate or not events.reinvesting:
        cash.left -= repay(cash.left)
        arrears -= cash.take(arrears)
        equity += pay_equity(cash.left)
        cash.left = 0.0
    return {
        "balances": balance, "deferred": deferred, "cash": [cash.left], "arrears": [arrears],
        "equity": [equity], "received": received,
    }


@pytest.mark.parametrize("scenario", ["base", "recession", "severe"])
def test_both_versions_agree_to_the_cent(scenario):
    closed = 0
    for seed in range(GAMES):
        game = new_game(seed, scenario)
        while game.deal.status == "active":
            actions = policy.decide(game)
            before = preview(game, actions).deal
            mine = second_version(before, events_of(game, before))
            turn = step(game, actions)
            game, payments, after = turn.game, turn.result.payments, turn.game.deal

            def to(name: str, payments=payments) -> float:
                return sum(p.amount for p in payments if p.destination == name)

            engine = {
                "balances": after.balances, "deferred": after.deferred, "cash": [after.principal_cash],
                "arrears": [after.sub_fee_arrears], "equity": [to("equity")], "received": [to(c) for c in CLASSES],
            }
            closed += any(p.step.startswith("cure") and p.amount > 0 for p in payments)
            for key, values in engine.items():
                assert mine[key] == pytest.approx(values, abs=0.005), (scenario, seed, after.quarter, key)
    assert closed > 0  # the comparison includes quarters with closed gates
