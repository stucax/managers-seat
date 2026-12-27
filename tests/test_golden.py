"""The engine against the Excel workbook and against the figures in SPEC.md."""

import csv
from pathlib import Path

import pytest

from engine.deal import Loan, new_deal, standard_params
from engine.examples import hand_case
from engine.metrics import irr
from engine.waterfall import QuarterEvents, run_quarter
from tests.helpers import M, paid, test_of

CENT = 0.005
CSV = Path(__file__).parent / "golden" / "hand_case.csv"

with CSV.open(encoding="utf8") as f:
    EXCEL = {(int(r["quarter"]), r["item"]): float(r["amount"]) for r in csv.DictReader(f)}

RESULTS = hand_case()


def engine_values(quarter):
    r = RESULTS[quarter - 1]
    before = RESULTS[quarter - 2].state if quarter > 1 else None
    ab, c = test_of(r, "A/B"), test_of(r, "C")
    ab_p, c_p = test_of(r, "A/B", "principal"), test_of(r, "C", "principal")
    amounts = {
        "interest_collected": r.interest_collected,
        "principal_collected": r.principal_collected,
        "principal_cash_open": before.principal_cash if before else 0,
        "performing_par": r.adjusted_par.performing,
        "principal_cash": r.adjusted_par.cash,
        "defaulted_value": r.adjusted_par.defaulted,
        "adjusted_par": r.adjusted_par.total,
        "expenses_paid": paid(r, "expenses"),
        "senior_fee_paid": paid(r, "senior_fee"),
        "a_interest_paid": paid(r, "interest:A"),
        "b_interest_paid": paid(r, "interest:B"),
        "c_interest_paid": paid(r, "interest:C"),
        "c_deferred_paid": paid(r, "deferred:C"),
        "ab_debt": ab.debt,
        "c_debt": c.debt,
        "ab_cure_due": ab.cure_due,
        "ab_cure_paid": ab.cure_paid,
        "c_cure_due": c.cure_due,
        "c_cure_paid": c.cure_paid,
        "ab_pcure_paid": ab_p.cure_paid,
        "c_pcure_due": c_p.cure_due,
        "c_pcure_paid": c_p.cure_paid,
        "rein_paid": paid(r, "reinvestment"),
        "sub_fee_paid": sum(p.amount for p in r.payments if p.step == "sub_fee" and p.source == "interest"),
        "equity_interest": sum(p.amount for p in r.payments if p.destination == "equity" and p.source == "interest"),
        "equity_principal": sum(p.amount for p in r.payments if p.destination == "equity" and p.source != "interest"),
        "equity_total": paid(r, to="equity"),
        "a_repaid": paid(r, "principal:A"),
        "b_repaid": paid(r, "principal:B"),
        "c_repaid": paid(r, "principal:C"),
        "sale_proceeds": r.sale_proceeds,
        "principal_cash_close": r.state.principal_cash,
        "a_close": r.state.balances[0],
        "b_close": r.state.balances[1],
        "c_close": r.state.balances[2],
        "c_deferred_close": r.state.deferred[2],
        "sub_fee_arrears_close": r.state.sub_fee_arrears,
    }
    ratios = {
        "ab_oc": ab.oc_ratio,
        "ab_ic": ab.ic_ratio,
        "c_oc": c.oc_ratio,
        "c_ic": c.ic_ratio,
        "c_oc_after": c_p.oc_after,
        "ab_pass": ab.passed,
        "c_pass": c.passed,
    }
    return amounts, ratios


@pytest.mark.parametrize("quarter", [1, 2, 3, 4])
def test_engine_matches_the_workbook_to_the_cent(quarter):
    amounts, ratios = engine_values(quarter)
    wrong = {k: (v, EXCEL[quarter, k]) for k, v in amounts.items() if abs(v - EXCEL[quarter, k]) > CENT}
    wrong |= {k: (v, EXCEL[quarter, k]) for k, v in ratios.items() if abs(v - EXCEL[quarter, k]) > 1e-9}
    assert wrong == {}


def test_hand_case_equity_loses_money_and_pays_no_incentive_fee():
    assert sum(paid(r, "incentive_fee") for r in RESULTS) == 0
    assert irr(RESULTS[-1].state.equity_flows) < 0


def test_first_quarter_of_the_spec():
    # SPEC section 5: 91 days, Euribor 2%, no defaults, amounts in EUR m to 4 decimals.
    book = [Loan(f"L{i:02d}", 5 * M, 0.0375) for i in range(80)]
    r = run_quarter(new_deal(standard_params(), book), QuarterEvents(days=91, euribor=0.02, reinvesting=True))
    interest = sum(p.amount for p in r.payments if p.step.startswith("interest:"))
    got = {
        "interest": r.interest_collected,
        "senior": paid(r, "expenses") + paid(r, "senior_fee"),
        "notes": interest,
        "sub_fee": paid(r, "sub_fee"),
        "equity": paid(r, to="equity"),
    }
    expected = {"interest": 5.8139, "senior": 0.2022, "notes": 3.4911, "sub_fee": 0.3539, "equity": 1.7667}
    assert {k: round(v / M, 4) for k, v in got.items()} == expected
    ic = {t.name: round(t.ic_ratio * 100, 1) for t in r.tests if t.stage == "interest" and t.ic_ratio}
    assert ic == {"A/B": 224.2, "C": 203.1, "D": 178.8}
    oc = {t.name: round(t.oc_ratio * 100, 2) for t in r.tests if t.stage == "interest"}
    assert oc == {"A/B": 136.99, "C": 126.58, "D": 116.28, "E": 110.5, "Reinvestment": 110.5}
