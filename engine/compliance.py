"""The compliance table of the professional view: every test and limit, as a trustee report lists them.

It is measured today, before the coming quarter. The interest tests assume that every loan held pays for
the whole quarter.
"""

from dataclasses import dataclass

from engine import coverage, quality
from engine.credit import RATINGS, REINVESTMENT_QUARTERS, World
from engine.deal import DealState, standard_params
from engine.explain import money, percent
from engine.quality import SCORE
from engine.stories import DAYS, EURIBOR

ISSUER_LIMIT, SECTOR_LIMIT = 0.025, 0.15
EXPECTED = standard_params().expected_recovery


@dataclass(frozen=True)
class Row:
    id: str
    group: str
    name: str
    amount: float  # the measure, as a number
    limit: float
    higher_is_better: bool
    unit: str  # "percent", "score", "years" or "count"
    plain: str
    formula: str
    worked: tuple[str, ...]
    inputs: tuple[tuple[str, str], ...]

    @property
    def room(self) -> float:
        return self.amount - self.limit if self.higher_is_better else self.limit - self.amount


def write(value: float, unit: str) -> str:
    return {
        "percent": f"{value:.2%}", "score": f"{value:,.0f}", "years": f"{value:.2f} years", "count": f"{value:.1f}",
    }[unit]


def cushion(row: Row) -> str:
    return f"{row.room * 100:+.2f} pts" if row.unit == "percent" else f"{row.room:+,.{0 if row.unit == 'score' else 1}f}"


def limit(r: Row) -> str:
    return f"{'≥' if r.higher_is_better else '≤'} {write(r.limit, r.unit)}"


def detail(r: Row) -> dict:
    return {
        "title": r.name, "plain": r.plain, "formula": r.formula, "worked": list(r.worked),
        "inputs": [{"label": label, "value": value} for label, value in r.inputs],
    }


# How close to the limit is worth a warning.
NEAR = {"percent": 0.01, "score": 20, "years": 0.15, "count": 4}


def state(row: Row) -> str:
    if row.room < -coverage.TOLERANCE:
        return "bad"
    near = 0.0005 if row.id == "margin" else 0.004 if row.id == "issuer" else NEAR[row.unit]
    return "warn" if row.room < near else "good"


# ---------------------------------------------------------------- the rows


def coverage_rows(deal: DealState, euribor: float = EURIBOR, reinvesting: bool | None = None) -> list[Row]:
    if reinvesting is None:
        reinvesting = deal.quarter < REINVESTMENT_QUARTERS
    p, year = deal.params, DAYS / 360
    par = coverage.adjusted_par(deal.loans, deal.principal_cash, p.expected_recovery, p.ccc_limit, p.discount_threshold)
    healthy = [loan for loan in deal.loans if not loan.defaulted]
    interest = sum(loan.par * (euribor + loan.margin) * year for loan in healthy)
    base = sum(loan.par for loan in healthy) + deal.principal_cash
    costs = base * (p.expense_rate + p.senior_fee_rate) * year

    oc, ic, first = [], [], 0
    debt = due = 0.0
    for i, note in enumerate(p.classes):
        owed = deal.balances[i] + deal.deferred[i]
        debt += owed
        due += owed * (euribor + note.margin) * year
        if note.oc_trigger is None:
            continue
        name = "/".join(c.name for c in p.classes[first : i + 1])
        first = i + 1
        if debt <= 0:
            continue
        oc.append(_oc(f"oc:{name}", f"Class {name} OC", par, debt, note.oc_trigger))
        if note.ic_trigger is not None:
            left = interest - costs
            ic.append(
                Row(
                    f"ic:{name}", "Interest coverage", f"Class {name} IC", left / due, note.ic_trigger, True, "percent",
                    f"The interest coming in, after senior costs, must clearly cover the interest due to Class {name} "
                    "and any class above it.",
                    "(interest from the loans − expenses − senior fee) / interest due",
                    (f"{money(left)} / {money(due)} = {percent(left / due)}",),
                    (
                        ("Interest from the loans, for a full quarter", money(interest)),
                        ("Less: expenses and senior fee", money(costs)),
                        ("Interest due to these classes", money(due)),
                    ),
                )
            )
    if debt > 0 and reinvesting:
        oc.append(_oc("oc:Reinvestment", "Reinvestment OC", par, debt, p.reinvestment_trigger))
    return oc + ic


def _oc(key: str, name: str, par: coverage.AdjustedPar, debt: float, trigger: float) -> Row:
    early = key == "oc:Reinvestment"
    plain = (
        "An early warning, stricter than the Class E test. If it fails, up to half of the interest left buys more loans."
        if early else
        "The loans must be worth clearly more than the debt. If this fails, cash meant for the lower levels repays Class A."
    )
    return Row(
        key, "Overcollateralisation", name, par.total / debt, trigger, True, "percent", plain,
        "OC = adjusted par / debt of this class and those above it",
        (f"{money(par.total)} / {money(debt)} = {percent(par.total / debt)}",),
        (
            ("Loans still paying, at par", money(par.performing)),
            ("Principal cash", money(par.cash)),
            (f"Defaulted loans, at the lower of price and {EXPECTED:.0%}", money(par.defaulted)),
            ("Less: loans bought below 80", money(par.discount_haircut)),
            ("Less: CCC above the limit, marked to market", money(par.ccc_haircut)),
            ("Adjusted par", money(par.total)),
            ("Debt in the test", money(debt)),
        ),
    )


def _concentration(deal: DealState, w: World) -> list[Row]:
    healthy = [loan for loan in deal.loans if not loan.defaulted]
    total = sum(loan.par for loan in healthy) + deal.principal_cash
    if total <= 0:
        return []
    sectors: dict[str, float] = {}
    for loan in healthy:
        sectors[loan.sector] = sectors.get(loan.sector, 0.0) + loan.par
    largest = max(healthy, key=lambda loan: loan.par, default=None)
    sector = max(sectors, key=lambda s: sectors[s], default="")
    ccc = sum(loan.par for loan in healthy if loan.rating == "CCC")

    def row(key: str, name: str, amount: float, limit: float, plain: str, *inputs: tuple[str, str]) -> Row:
        return Row(
            key, "Concentration", name, amount / total, limit, False, "percent", plain,
            "amount / (loans still paying + principal cash)",
            (f"{money(amount)} / {money(total)} = {percent(amount / total)}",),
            (*inputs, ("Amount", money(amount)), ("Loans still paying and principal cash", money(total))),
        )

    return [
        row("ccc", "CCC loans", ccc, deal.params.ccc_limit,
            "Loans close to default. Above the limit, the excess counts at market price in the OC tests."),
        *([
            row("issuer", "Largest company", largest.par, ISSUER_LIMIT, "No single company may matter too much.",
                ("Company", w.issuers[largest.id].name)),
            row("sector", "Largest sector", sectors[sector], SECTOR_LIMIT,
                "Companies in one sector tend to struggle together.", ("Sector", sector)),
        ] if largest else []),
    ]


def _quality(deal: DealState, w: World) -> list[Row]:
    held = quality.holdings(deal, w)
    q, limit = quality.measure(held), quality.limits(deal.quarter)
    if q is None:
        return []
    par = sum(h.par for h in held)
    by_rating = [(r, sum(h.par for h in held if h.rating == r) / par) for r in reversed(RATINGS)]
    by_rating = [(r, share) for r, share in by_rating if share > 0]
    income, years = sum(h.par * h.margin for h in held), sum(h.par * h.life for h in held)
    squares = sum((h.par / par) ** 2 for h in held)
    rule = " A purchase may not break this limit, or make it worse once broken."
    group = "Portfolio quality"
    return [
        Row(
            "score", group, "WARF (own scale)", q.score, limit.score, False, "score",
            "Weighted average rating factor. Each rating has a score: the companies in 10,000 expected to default "
            "within a year. The scale is this game's own, not a rating agency's." + rule,
            "sum of (share of the portfolio × score of the rating)",
            (" + ".join(f"{share:.4%} × {SCORE[r]}" for r, share in by_rating) + f" = {q.score:.1f}",),
            tuple((f"{r}, score {SCORE[r]:,}", f"{share:.2%} of the loans") for r, share in by_rating),
        ),
        Row(
            "margin", group, "WAS", q.margin, limit.margin, True, "percent",
            "Weighted average spread: what the loans pay above Euribor. It must leave enough to pay the classes "
            "and the equity." + rule,
            "sum of (loan × its margin) / sum of the loans",
            (f"{money(income)} / {money(par)} = {percent(q.margin)}",),
            (("Margin earned in a year", money(income)), ("Loans still paying", money(par))),
        ),
        Row(
            "life", group, "WAL", q.life, limit.life, False, "years",
            "Weighted average life: the years until the loans are due. The limit falls every quarter, so the "
            "portfolio must shorten as the deal ages." + rule,
            "sum of (loan × years left) / sum of the loans",
            (f"{years / 1e6:,.2f} / {par / 1e6:,.2f} = {q.life:.2f}",),
            (
                ("Loan × years left, in € million", f"{years / 1e6:,.2f}"),
                ("Loans still paying, in € million", f"{par / 1e6:,.2f}"),
                ("Limit at closing", f"{quality.LONGEST_LIFE:.2f} years"),
                ("Limit falls each quarter by", "0.25 years"),
            ),
        ),
        Row(
            "companies", group, "Diversity (effective number)", q.companies, limit.companies, True, "count",
            "How many equal loans would be as spread out as these. Large positions bring it down. It is a simple "
            "public measure, not a rating agency's score." + rule,
            "1 / sum of (share of each company)²",
            (f"1 / {squares:.6f} = {q.companies:.1f}",),
            (("Companies still paying", str(len(held))), ("Sum of the squared shares", f"{squares:.6f}")),
        ),
    ]


def rows(deal: DealState, w: World) -> list[Row]:
    return coverage_rows(deal) + _concentration(deal, w) + _quality(deal, w)


# ---------------------------------------------------------------- what the page shows


def _short(r: Row) -> dict:
    return {"id": r.id, "value": write(r.amount, r.unit), "cushion": cushion(r), "state": state(r)}


def table(deal: DealState, w: World) -> list[dict]:
    return [
        _short(r) | {
            "group": r.group, "name": r.name, "limit": limit(r), "detail": detail(r),
        }
        for r in rows(deal, w)
    ]


def compared(before: DealState, after: DealState, w: World) -> list[dict]:
    """The same table after some trades: which rows got better and which got worse."""
    old = {r.id: r for r in rows(before, w)}
    told = []
    for r in rows(after, w):
        now = _short(r)
        same = r.id not in old or _short(old[r.id])["value"] == now["value"]
        told.append(now | {"verdict": "same" if same else "better" if r.room > old[r.id].room else "worse"})
    return told


# The four quality tests in everyday words, for the simple view.
SIMPLE = {
    "score": ("Average risk", "at most", "The average risk score of your loans. The safest companies score 12, the riskiest 1,682."),
    "margin": ("Average margin", "at least", "What your loans pay on average, above Euribor."),
    "life": ("Average time left", "at most", "How long until your loans must be repaid, on average. The limit gets shorter every quarter."),
    "companies": ("Spread of the money", "at least", "Your loans are as spread out as this many equal loans. Large loans bring it down."),
}


def simple(deal: DealState, w: World) -> list[dict]:
    return [
        _short(r) | {
            "name": SIMPLE[r.id][0], "limit": f"{SIMPLE[r.id][1]} {write(r.limit, r.unit)}", "plain": SIMPLE[r.id][2],
        }
        for r in _quality(deal, w)
    ]
