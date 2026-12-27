"""The trade checker: may this trade be done, which tests move, and what does the wait cost?

It takes any portfolio, as rows copied from a spreadsheet, and the limits of a deal. The tests are the
ones of the game. Everything runs on the reader's own computer.

Real documents have many more rules. This is a prototype, not a tool for real trades.
"""

import csv
import io
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import lru_cache

from engine import compliance, coverage
from engine.compliance import Row
from engine.credit import world
from engine.deal import DealParams, DealState, Loan, NoteClass, new_deal
from engine.explain import money, percent
from engine.game import TradeError, new_game, step
from engine.quality import SCORE
from engine.settlement import TARGET, Settlement, calendar_days, first_quarter_interest, trade_type
from engine.stories import DAYS
from engine.view import eur, per_100

MOST_ROWS = 1000
WAITS = (14, 28, 56)  # days shown beside the chosen one

COLUMNS = {
    "company": ("Company", {"company", "borrower", "name", "issuer", "obligor"}),
    "par": ("Par", {"par", "amount", "nominal", "size", "notional", "balance", "paramount"}),
    "margin": ("Margin", {"margin", "spread"}),
    "rating": ("Rating", {"rating"}),
    "price": ("Price", {"price", "bid", "marketprice", "marketvalue"}),
    "life": ("Years left", {"yearsleft", "life", "wal", "years", "remaininglife"}),
    "sector": ("Sector", {"sector", "industry"}),
    "bought": ("Bought at", {"boughtat", "purchaseprice", "cost"}),
    "score": ("Score", {"score", "ratingfactor", "factor", "warf"}),
}
NEEDED = ("company", "par", "margin", "rating", "price", "life", "sector")

# Any common way of writing a rating, in the five groups of this model.
GROUPS = {
    "BB": "AAA AA+ AA AA- A+ A A- BBB+ BBB BBB- BB+ BB BB- Aaa Aa1 Aa2 Aa3 A1 A2 A3 Baa1 Baa2 Baa3 Ba1 Ba2 Ba3",
    "B+": "B+ B1", "B": "B B2", "B-": "B- B3",
    "CCC": "CCC+ CCC CCC- CC C Caa1 Caa2 Caa3 Ca", "D": "D SD RD DEFAULT DEFAULTED",
}
RATING = {word.upper(): group for group, words in GROUPS.items() for word in words.split()}


@dataclass(frozen=True)
class Position:
    company: str
    sector: str
    life: float
    score: float
    loan: Loan


@dataclass(frozen=True)
class Portfolio:
    positions: tuple[Position, ...]
    own_scores: bool  # the reader gave the rating factors
    notes: tuple[str, ...]


@dataclass(frozen=True)
class Limits:
    ccc: float
    issuer: float
    sector: float
    score: float
    margin: float
    life: float
    companies: float


# ---------------------------------------------------------------- reading


def number(text, what: str) -> float:
    """5,000,000.00 and 5.000.000,00 are the same number."""
    if not isinstance(text, str):
        raise TradeError(f"{what} is missing.")
    raw = re.sub(r"[\s€%_]", "", text)
    if "," in raw and "." in raw:
        thousands = "," if raw.rfind(".") > raw.rfind(",") else "."
        raw = raw.replace(thousands, "")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3})+", raw):
        raw = raw.replace(",", "")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3}){2,}", raw):
        raw = raw.replace(".", "")
    raw = raw.replace(",", ".")
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise TradeError(f"{what} is not a number: “{text.strip()[:30]}”.")
    return value


def _between(value: float, low: float, high: float, what: str) -> float:
    if not low <= value <= high:
        raise TradeError(f"{what} is out of range.")
    return value


def _percent(text, what: str, high: float = 100.0) -> float:
    """A limit or a rate, always written in percent: 3.75 is 3.75%."""
    return _between(number(text, what), 0, high, what) / 100


def _margin(text, what: str = "Margin") -> float:
    """3.75%, 3.75, 375 (basis points) or 0.0375."""
    value = number(text, what)
    if "%" not in text:
        value = value / 100 if value > 25 else value * 100 if 0 < value < 0.2 else value
    return _between(value, 0, 25, what) / 100


def _price(text, what: str = "Price") -> float:
    """99.5 or 0.995."""
    value = number(text, what)
    return _between(value if value <= 1.5 else value / 100, 0, 1.5, what)


def _amount(text, what: str = "Par") -> float:
    if isinstance(text, str) and re.fullmatch(r"\d{1,3}\.\d{3}", text.strip()):
        raise TradeError(f"{what} “{text.strip()}” can be read in two ways. Write it without separators.")
    value = number(text, what)
    if value <= 0:
        raise TradeError(f"{what} must be more than zero.")
    return _between(value, 0, 1e12, what)


def _rating(text) -> str:
    group = RATING.get(str(text).strip().upper())
    if group is None:
        raise TradeError(f"The rating “{str(text).strip()[:20]}” is not known. Use one like BB, B+, B2 or CCC.")
    return group


def _position(key: str, cell: dict, own_scores: bool) -> Position:
    group = _rating(cell["rating"])
    company = cell["company"].strip()[:60]
    if not company:
        raise TradeError("The company has no name.")
    failed = group == "D"
    score = 0.0 if failed else number(cell["score"], "Score") if own_scores else SCORE[group]
    bought = _price(cell["bought"], "Bought at") if cell.get("bought", "").strip() else 1.0
    loan = Loan(
        key, _amount(cell["par"]), _margin(cell["margin"]), "CCC" if failed else group, _price(cell["price"]),
        purchase_price=bought, defaulted=failed, sector=cell["sector"].strip()[:40] or "Other",
    )
    return Position(company, loan.sector, _between(number(cell["life"], "Years left"), 0, 30, "Years left"), score, loan)


def _header(cells: list[str]) -> dict[str, int]:
    names = [re.sub(r"[^a-z]", "", c.lower()) for c in cells]
    return {key: next(i for i, n in enumerate(names) if n in words) for key, (_, words) in COLUMNS.items() if words & set(names)}


@lru_cache(maxsize=4)
def read_portfolio(text: str) -> Portfolio:
    if not isinstance(text, str) or not text.strip():
        raise TradeError("The portfolio is empty. Paste rows from a spreadsheet, with the column names in the first one.")
    text = text.lstrip("\ufeff").strip("\r\n")
    first = text.splitlines()[0]
    mark = "\t" if "\t" in first else ";" if ";" in first else ","
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=mark)]
    where = _header(rows[0])
    if missing := [COLUMNS[key][0] for key in NEEDED if key not in where]:
        raise TradeError(f"These columns are missing: {', '.join(missing)}.")
    if len(rows) - 1 > MOST_ROWS:
        raise TradeError(f"At most {MOST_ROWS} loans.")
    found, problems = [], []
    for n, cells in enumerate(rows[1:], start=2):
        if not any(c.strip() for c in cells):
            continue
        cell = {key: cells[i] if i < len(cells) else "" for key, i in where.items()}
        try:
            found.append(_position(str(len(found)), cell, "score" in where))
        except TradeError as error:
            problems.append(f"Row {n}: {error}")
    if problems:
        more = f" And {len(problems) - 3} more rows." if len(problems) > 3 else ""
        raise TradeError(" ".join(problems[:3]) + more)
    if not found:
        raise TradeError("The portfolio is empty: there are no rows below the column names.")
    notes = []
    if max(x.loan.par for x in found) < 1000:
        found = [replace(x, loan=replace(x.loan, par=x.loan.par * 1e6)) for x in found]
        notes.append("Amounts were read as millions.")
    if "score" not in where:
        notes.append("Ratings use this site's own scores. Add a Score column to use your own.")
    return Portfolio(tuple(found), "score" in where, tuple(notes))


def _settings(given) -> tuple[DealParams, Limits, float, float, tuple[float, ...]]:
    """(params, limits, cash, euribor, balances)"""
    if not isinstance(given, dict) or not all(isinstance(given.get(k), t) for k, t in (("limits", dict), ("classes", list))):
        raise TradeError("The settings of the deal are incomplete.")
    raw = given["limits"]
    limits = Limits(
        ccc=_percent(raw.get("ccc"), "CCC limit"), issuer=_percent(raw.get("issuer"), "Largest company limit"),
        sector=_percent(raw.get("sector"), "Largest sector limit"),
        score=_between(number(raw.get("score"), "WARF limit"), 0, 10_000, "WARF limit"),
        margin=_percent(raw.get("margin"), "Margin limit"),
        life=_between(number(raw.get("life"), "Average life limit"), 0, 30, "Average life limit"),
        companies=_between(number(raw.get("companies"), "Diversity limit"), 0, MOST_ROWS, "Diversity limit"),
    )
    notes, balances = [], []
    for c in given["classes"][:12]:
        if not isinstance(c, dict):
            raise TradeError("The classes of the deal are incomplete.")
        name = str(c.get("name") or "?")[:6]
        if not str(c.get("balance") or "").strip():
            continue
        balance = number(c["balance"], f"Class {name}")
        if balance == 0:
            continue
        balance = _between(balance, 0, 1e12, f"Class {name}")

        def trigger(key: str, c=c, name=name) -> float | None:
            text = str(c.get(key) or "").strip()
            return _percent(text, f"Class {name} {key.upper()} minimum", 1000) if text else None

        notes.append(
            NoteClass(name, balance, _percent(c.get("margin"), f"Class {name} margin", 25), False, trigger("oc"), trigger("ic"))
        )
        balances.append(balance)
    if not notes:
        raise TradeError("The deal needs at least one class with a balance.")
    early = str(given.get("reinvestment") or "").strip()
    params = DealParams(
        tuple(notes), 0.0, _percent(early, "Reinvestment OC minimum", 1000) if early else 0.0, ccc_limit=limits.ccc,
    )
    cash = _between(number(given.get("cash"), "Cash"), 0, 1e12, "Cash")
    return params, limits, cash, _percent(given.get("euribor"), "Euribor", 25), tuple(balances)


# ---------------------------------------------------------------- the tests


def _measured(held: Iterable[Position], limits: Limits, cash: float, own_scores: bool) -> list[Row]:
    """Concentration and quality. Loans to the same company or sector count together."""
    paying = [x for x in held if not x.loan.defaulted]
    par = sum(x.loan.par for x in paying)
    total = par + cash
    if par <= 0:
        return []

    def largest(key) -> tuple[str, float]:
        sums: dict[str, float] = {}
        names: dict[str, str] = {}
        for x in paying:
            word = " ".join(key(x).lower().split())
            names.setdefault(word, key(x))
            sums[word] = sums.get(word, 0.0) + x.loan.par
        top = max(sums, key=lambda k: sums[k])
        return names[top], sums[top]

    companies: dict[str, float] = {}
    for x in paying:
        word = " ".join(x.company.lower().split())
        companies[word] = companies.get(word, 0.0) + x.loan.par
    squares = sum((amount / par) ** 2 for amount in companies.values())
    company, sector = largest(lambda x: x.company), largest(lambda x: x.sector)
    weak = sum(x.loan.par for x in paying if x.loan.rating == "CCC")

    def share(key: str, name: str, amount: float, limit: float, plain: str, *inputs) -> Row:
        return Row(
            key, "Concentration", name, amount / total, limit, False, "percent", plain,
            "amount / (loans still paying + cash)",
            (f"{money(amount)} / {money(total)} = {percent(amount / total)}",), (*inputs, ("Amount", money(amount))),
        )

    def average(key: str, name: str, unit: str, value, limit: float, higher: bool, plain: str) -> Row:
        result = sum(x.loan.par * value(x) for x in paying) / par
        return Row(
            key, "Portfolio quality", name, result, limit, higher, unit, plain,
            "sum of (loan × its value) / sum of the loans", (), (("Loans still paying", money(par)),),
        )

    return [
        share("ccc", "CCC loans", weak, limits.ccc, "Above the limit, the excess counts at market price in the OC tests."),
        share("issuer", "Largest company", company[1], limits.issuer, "No single company may matter too much.",
              ("Company", company[0])),
        share("sector", "Largest sector", sector[1], limits.sector, "Companies in one sector tend to struggle together.",
              ("Sector", sector[0])),
        average("score", "WARF" if own_scores else "WARF (own scale)", "score", lambda x: x.score, limits.score, False,
                "Average rating factor, weighted by size."),
        average("margin", "WAS", "percent", lambda x: x.loan.margin, limits.margin, True,
                "Average margin above Euribor, weighted by size."),
        average("life", "WAL", "years", lambda x: x.life, limits.life, False, "Average years left, weighted by size."),
        Row(
            "companies", "Portfolio quality", "Diversity (effective number)", 1 / squares, limits.companies, True, "count",
            "How many equal loans would be as spread out as these.", "1 / sum of (share of each company)²",
            (f"1 / {squares:.6f} = {1 / squares:.1f}",), (("Companies still paying", str(len(companies))),),
        ),
    ]


def _rows(held: tuple[Position, ...], cash: float, params: DealParams, balances, limits: Limits, euribor: float, own: bool) -> list[Row]:
    deal: DealState = replace(new_deal(params, [x.loan for x in held]), principal_cash=cash, balances=balances)
    tests = compliance.coverage_rows(deal, euribor, reinvesting=params.reinvestment_trigger > 0)
    return tests + _measured(held, limits, cash, own)


# ---------------------------------------------------------------- the trade


@dataclass(frozen=True)
class Traded:
    held: tuple[Position, ...]
    cash: float  # below zero when there is not enough
    lines: tuple[str, ...]
    bought: tuple[tuple[Position, int], ...]  # with the days until delivery


def _trade(book: Portfolio, cash: float, sells: list, buys: list) -> Traded:
    held, lines, bought = {x.loan.id: x for x in book.positions}, [], []
    if not isinstance(sells, list) or not isinstance(buys, list) or len(sells) + len(buys) > 20:
        raise TradeError("At most 20 trades at a time.")
    for s in sells:
        x = held.get(str(s.get("id")))
        if x is None:
            raise TradeError("Choose which loan to sell. Each loan can be sold once.")
        price = _price(s.get("price"), f"{x.company}, price")
        par = x.loan.par
        if str(s.get("par") or "").strip():
            par = _between(_amount(s["par"], f"{x.company}, amount"), 0, x.loan.par, f"{x.company}, amount")
        held.pop(x.loan.id)
        if x.loan.par - par > 0.005:
            held[x.loan.id] = replace(x, loan=replace(x.loan, par=x.loan.par - par))
        cash += par * price
        lines.append(f"Sell {eur(par)} of {x.company} at {per_100(price)[1:]}")
    for n, b in enumerate(buys):
        cell = {key: str(b.get(key) or "") for key in ("company", "par", "margin", "rating", "price", "life", "sector", "score")}
        own = book.own_scores and bool(cell["score"].strip())
        if book.own_scores and not own:
            raise TradeError("Your portfolio has its own scores, so the loan you buy needs one too.")
        x = _position(f"new{n}", cell | {"bought": cell["price"]}, own)
        if x.loan.defaulted:
            raise TradeError("A loan in default cannot be bought here.")
        days = round(_between(number(b.get("days"), "Days until delivery"), 0, 365, "Days until delivery"))
        held[x.loan.id] = x
        cash -= x.loan.par * x.loan.price
        lines.append(f"Buy {eur(x.loan.par)} of {x.company} at {per_100(x.loan.price)[1:]}")
        bought.append((x, days))
    return Traded(tuple(held.values()), cash, tuple(lines), tuple(bought))


def _wait(bought: tuple[tuple[Position, int], ...], euribor: float) -> dict | None:
    """Interest missed until delivery, after delayed compensation."""
    if not bought:
        return None

    def cost(days: int | None) -> float:
        total = 0.0
        for x, chosen in bought:
            day = chosen if days is None else days
            target = calendar_days(TARGET[trade_type(x.loan.price)])
            total += first_quarter_interest(
                x.loan.par, x.loan.price, euribor, x.loan.margin, max(DAYS, day), Settlement(target, day)
            ).missed
        return total

    return {"text": eur(cost(None)), "others": [{"days": str(d), "text": eur(cost(d))} for d in WAITS]}


def _reason(r: Row, before: Row | None) -> str:
    now, limit = compliance.write(r.amount, r.unit), compliance.write(r.limit, r.unit)
    was = f" from {compliance.write(before.amount, before.unit)}" if before else ""
    hair = ", so it is just past it" if now == limit else ""
    return f"{r.name} would go{was} to {now}. The {'minimum' if r.higher_is_better else 'maximum'} is {limit}{hair}."


def _check(request: dict) -> dict:
    book = read_portfolio(request.get("portfolio"))
    params, limits, cash, euribor, balances = _settings(request.get("settings"))
    done = _trade(book, cash, request.get("sells"), request.get("buys"))
    old = _rows(book.positions, cash, params, balances, limits, euribor, book.own_scores)
    new = _rows(done.held, max(0.0, done.cash), params, balances, limits, euribor, book.own_scores)
    before = {r.id: r for r in old}

    told, reasons, kept = [], [], []
    for r in new:
        was = before.get(r.id)
        same = was is None or abs(r.room - was.room) <= coverage.TOLERANCE
        verdict = "same" if same else "better" if r.room > was.room else "worse"
        state = compliance.state(r)
        if state == "bad" and verdict == "worse":
            reasons.append(_reason(r, was))
        elif state == "bad":
            kept.append(f"{r.name} still fails, but the trade does not make it worse.")
        told.append({
            "id": r.id, "group": r.group, "name": r.name, "value": compliance.write((was or r).amount, r.unit),
            "after": compliance.write(r.amount, r.unit), "limit": compliance.limit(r), "state": state,
            "was": compliance.state(was) if was else state, "verdict": verdict, "detail": compliance.detail(r),
            "cushion": compliance.cushion(r),
        })
    if done.cash < -0.005:
        reasons.insert(0, f"There is not enough cash: {eur(-done.cash)} is missing.")

    if not done.lines:
        failing = sum(r["state"] == "bad" for r in told)
        verdict, title = "none", "All tests pass today" if not failing else f"{failing} of {len(told)} tests fail today"
        kept = []
    elif not reasons:
        verdict, title = "yes", "Yes, this trade passes"
    elif not done.bought:
        verdict, title = "warn", "You may sell, but some tests get worse"
    else:
        verdict, title = "no", "No, this trade breaks the rules"

    def par(held) -> float:
        return sum(x.loan.par for x in held if not x.loan.defaulted)

    def income(held) -> float:
        return sum(x.loan.par * (euribor + x.loan.margin) for x in held if not x.loan.defaulted) * DAYS / 360

    gained = par(done.held) + done.cash - par(book.positions) - cash
    interest = income(done.held) - income(book.positions)

    def signed(x: float) -> str:
        return eur(0) if abs(x) < 0.5 else f"{'+' if x > 0 else '−'}{eur(abs(x))}"

    result = {
        "verdict": verdict, "title": title, "reasons": reasons, "kept": kept, "lines": list(done.lines), "rows": told,
        "cash": {"before": eur(cash), "after": eur(max(0.0, done.cash))},
        "par": signed(gained), "interest": signed(interest), "wait": _wait(done.bought, euribor),
        "summary": f"{len(book.positions)} loans, {eur(sum(x.loan.par for x in book.positions))}",
        "notes": list(book.notes), "own_scores": book.own_scores,
        "positions": [
            {
                "id": x.loan.id, "name": x.company, "price": f"{x.loan.price * 100:.2f}",
                "text": f"{eur(x.loan.par)}, {'in default' if x.loan.defaulted else x.loan.rating}, {x.loan.price * 100:.2f}",
            } for x in sorted(book.positions, key=lambda x: x.company.lower())
        ],
    }
    return result | {"note": _note(result)}


def _note(r: dict) -> str:
    """The result as plain text, to paste in a message."""
    lines = [r["title"], *r["lines"], *(f"- {x}" for x in (*r["reasons"], *r["kept"])), ""]
    lines += [f"{x['name']}: {x['value']} -> {x['after']} ({x['limit']})" for x in r["rows"] if x["verdict"] != "same"]
    lines += [f"Cash: {r['cash']['before']} -> {r['cash']['after']}", f"Par gained or lost: {r['par']}"]
    if r["wait"]:
        lines.append(f"Interest missed until delivery: {r['wait']['text']}")
    return "\n".join([*lines, "", "Educational prototype. Not for real trades."])


def answer(request: dict) -> dict:
    if request["kind"] == "example":
        return {"ok": True, "example": example()}
    return {"ok": True, "check": _check(request)}


# ---------------------------------------------------------------- the example

EXAMPLE = (32, "recession", 3)  # a game of the automatic manager, after this many quarters


@lru_cache(maxsize=1)
def example() -> dict:
    """A synthetic portfolio with cash to spend and CCC loans close to the limit, and two trades."""
    from engine import policy

    seed, scenario, quarters = EXAMPLE
    game = new_game(seed, scenario)
    for _ in range(quarters):
        game = step(game, policy.decide(game)).game
    deal, w = game.deal, world(seed, scenario)
    lines = [",".join(COLUMNS[key][0] for key in (*NEEDED, "bought"))]
    for x in deal.loans:
        rating = "D" if x.defaulted else x.rating
        lines.append(
            f"{w.issuers[x.id].name},{x.par:.0f},{x.margin * 100:.2f},{rating},{x.price * 100:.2f},"
            f"{w.life(x.id, deal.quarter):.2f},{x.sector},{x.purchase_price * 100:.2f}"
        )

    def pc(value: float | None) -> str:
        return "" if value is None else f"{value * 100:g}"

    p = deal.params
    return {
        "portfolio": "\n".join(lines) + "\n",
        "settings": {
            "cash": f"{deal.principal_cash:.0f}", "euribor": "2", "reinvestment": pc(p.reinvestment_trigger),
            "classes": [
                {"name": c.name, "balance": f"{b + d:.0f}", "margin": pc(c.margin), "oc": pc(c.oc_trigger), "ic": pc(c.ic_trigger)}
                for c, b, d in zip(p.classes, deal.balances, deal.deferred, strict=True)
            ] + [{"name": "F", "balance": "0", "margin": "8", "oc": "", "ic": ""}],
            "limits": {
                "ccc": "7.5", "issuer": "2.5", "sector": "15", "score": "200", "margin": "3.6",
                "life": f"{5.5 - deal.quarter / 4:g}", "companies": "60",
            },
        },
        "refused": {"sells": [], "buys": [
            {"company": "Osktessa Stores", "sector": "Retail", "rating": "CCC", "par": "9000000", "margin": "5.25",
             "price": "82", "life": "5.5", "days": "40"},
        ]},
        "accepted": {"sells": [], "buys": [
            {"company": "Lumquen Care", "sector": "Healthcare", "rating": "B+", "par": "7500000", "margin": "3.75",
             "price": "99", "life": "4", "days": "14"},
        ]},
    }
