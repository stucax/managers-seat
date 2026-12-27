"""The "Why?" panel: plain words, the formula, the values used and the result."""

from engine.coverage import AdjustedPar
from engine.deal import DealState
from engine.rules import RULES
from engine.waterfall import CoverageResult, Payment, QuarterEvents, QuarterResult


def money(amount: float) -> str:
    return f"€{amount:,.2f}"


def percent(value: float, decimals: int = 2) -> str:
    return f"{value * 100:.{decimals}f}%"


# How to label each input of a payment: (label, how to write it).
INPUTS = {
    "fee_base": ("Loans and cash at the start of the quarter", money),
    "annual_rate": ("Rate per year", percent),
    "days": ("Days in the quarter", str),
    "owed": ("Owed to this class", money),
    "euribor": ("Euribor", percent),
    "margin": ("Margin", percent),
    "deferred": ("Interest still owed from earlier quarters", money),
    "adjusted_par": ("Value of the loans in the test (N)", money),
    "debt": ("Debt in the test (D)", money),
    "oc_trigger": ("Minimum OC ratio (trigger)", percent),
    "trigger": ("Minimum OC ratio (trigger)", percent),
    "oc_cure": ("Needed to fix the OC test", money),
    "ic_cure": ("Needed to fix the IC test", money),
    "need": ("Needed to pass the early warning", money),
    "limit": ("Most that can be kept: half of the interest left", money),
    "unpaid_fees": ("Fees unpaid from earlier", money),
    "amount_to_hurdle": ("Still needed for the owners to earn 12% a year", money),
    "amount_above_hurdle": ("Cash above that target", money),
    "share": ("Manager's share", percent),
    "incentive_fee": ("Incentive fee taken first", money),
    "unpaid": ("Not covered by interest", money),
    "cash_available": ("Cash available at this point", money),
}


def _detail(rule: str, worked: list[str], inputs: list[tuple[str, str]]) -> dict:
    r = RULES[rule]
    return {
        "title": r.title,
        "plain": r.plain,
        "formula": r.formula,
        "worked": worked,
        "inputs": [{"label": label, "value": value} for label, value in inputs],
    }


def _payment_worked(p: Payment) -> list[str]:
    i, due = p.inputs, money(p.due)
    if p.rule in ("expenses", "senior_fee"):
        return [f"{money(i['fee_base'])} × {percent(i['annual_rate'])} × {i['days']} / 360 = {due}"]
    if p.rule == "sub_fee" and "fee_base" in i:
        return [f"{money(i['fee_base'])} × {percent(i['annual_rate'])} × {i['days']} / 360 + {money(i['unpaid_fees'])} = {due}"]
    if p.rule == "interest":
        rate = f"({percent(max(i['euribor'], 0.0))} + {percent(i['margin'])})"
        return [f"{money(i['owed'])} × {rate} × {i['days']} / 360 = {due}"]
    if p.rule in ("cure_from_interest", "cure_from_principal"):
        n, d, t = money(i["adjusted_par"]), money(i["debt"]), percent(i["oc_trigger"])
        lines = []
        if i["oc_cure"] > 0:
            left = f"{d} − {n} / {t}" if p.rule == "cure_from_interest" else f"({t} × {d} − {n}) / ({t} − 100.00%)"
            lines.append(f"To fix the OC test: {left} = {money(i['oc_cure'])}")
        if i["ic_cure"] > 0:
            lines.append(f"To fix the IC test, {money(i['ic_cure'])} of debt must be repaid.")
        return lines
    if p.rule == "reinvestment":
        return [f"Needed: {percent(i['trigger'])} × {money(i['debt'])} − {money(i['adjusted_par'])} = {money(i['need'])}"]
    if p.rule == "incentive_fee":
        return [f"{percent(i['share'])} × {money(i['amount_above_hurdle'])} = {due}"]
    if p.rule == "equity" and i.get("incentive_fee"):
        fee = i["incentive_fee"]
        return [f"{money(i['cash_available'] + fee)} − {money(fee)} = {money(p.amount)}"]
    return []


def payment_detail(p: Payment) -> dict:
    worked = _payment_worked(p)
    due = max(p.due, p.inputs.get("oc_cure", 0.0), p.inputs.get("ic_cure", 0.0))
    if p.rule != "equity" and due - p.amount > 0.005 and p.inputs["cash_available"] - p.amount < 0.005:
        worked.append(f"Only {money(p.inputs['cash_available'])} was left, so {money(p.amount)} was paid.")
    else:
        worked.append(f"Paid: {money(p.amount)}.")
    inputs = [(INPUTS[k][0], INPUTS[k][1](v)) for k, v in p.inputs.items()]
    return _detail(p.rule, worked, inputs)


def _value_of_loans(par: AdjustedPar) -> list[tuple[str, str]]:
    rows = [("Loans still paying, at full value", par.performing), ("Cash set aside", par.cash)]
    if par.defaulted:
        rows.append(("Loans that stopped paying, at their lower value", par.defaulted))
    if par.discount_haircut:
        rows.append(("Less: loans bought very cheaply", par.discount_haircut))
    if par.ccc_haircut:
        rows.append(("Less: too many very risky (CCC) loans", par.ccc_haircut))
    return [(label, money(value)) for label, value in rows]


def test_detail(t: CoverageResult, par: AdjustedPar) -> dict:
    early = t.name == "Reinvestment"
    if t.oc_ratio is None:
        return _detail("oc_test", ["There is no debt left to test."], [("Debt in the test (D)", money(0))])
    worked = [
        f"OC: {money(t.adjusted_par)} / {money(t.debt)} = {percent(t.oc_ratio)}",
        f"The minimum is {percent(t.oc_trigger)}.",
    ]
    inputs = _value_of_loans(par) if t.stage == "interest" and not early else []
    inputs += [("Value of the loans in the test (N)", money(t.adjusted_par)), ("Debt in the test (D)", money(t.debt))]
    if t.ic_ratio is not None:
        worked += [
            f"IC: {money(t.interest_available)} / {money(t.interest_due)} = {percent(t.ic_ratio)}",
            f"The minimum is {percent(t.ic_trigger)}.",
        ]
        inputs += [
            ("Interest left after costs", money(t.interest_available)),
            ("Interest due to these classes", money(t.interest_due)),
        ]
    return _detail("early_warning" if early else "oc_test", worked, inputs)


test_detail.__test__ = False


def interest_detail(before: DealState, events: QuarterEvents, r: QuarterResult) -> dict:
    alive = [loan for loan in before.loans if not loan.defaulted and loan.id not in events.defaults]
    paying = [loan for loan in alive if loan.settlement is None]
    par = sum(loan.par for loan in paying)
    margin = sum(loan.par * loan.margin for loan in paying) / par if par else 0.0
    euribor = max(events.euribor, 0.0)
    usual = par * (euribor + margin) * events.days / 360
    # Loans bought this quarter earn only from the day they arrive.
    new = r.interest_collected - usual if len(alive) > len(paying) else 0.0
    extra = f" + {money(new)}" if new else ""
    arriving = [("From loans just bought, since they arrived", money(new))] if new else []
    return _detail(
        "collect_interest",
        [
            f"{money(par)} × ({percent(euribor)} + {percent(margin, 6)}) × {events.days} / 360{extra}"
            f" = {money(r.interest_collected)}"
        ],
        [
            ("Loans paying interest", str(len(paying))),
            ("Their total amount", money(par)),
            ("Average margin", percent(margin, 4)),
            ("Euribor", percent(euribor)),
            ("Days in the quarter", str(events.days)),
            *arriving,
        ],
    )


def principal_detail(before: DealState, events: QuarterEvents, r: QuarterResult, total: float) -> dict:
    recovered = sum(events.recoveries.values())
    kept = sum(p.amount for p in r.payments if p.rule == "reinvestment")
    parts = [
        ("Set aside earlier, or from loans sold", before.principal_cash),
        ("Loans repaid by borrowers", r.principal_collected - recovered),
        ("Recovered from loans that stopped paying", recovered),
        ("Kept by the early warning", kept),
        ("Sale of the remaining loans", r.sale_proceeds),
    ]
    parts = [(label, amount) for label, amount in parts if amount > 0]
    return _detail(
        "collect_principal",
        [f"{' + '.join(money(amount) for _, amount in parts)} = {money(total)}"],
        [(label, money(amount)) for label, amount in parts],
    )
