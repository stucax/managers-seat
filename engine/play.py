"""The game screen: what the player reads before deciding, and what each choice would change.

The page keeps only the seed, the scenario and the decisions. Everything else is replayed here,
so the same link always shows the same game.
"""

from functools import lru_cache

from engine import checker, compliance, coverage, credit, headlines
from engine.credit import RATINGS, SCENARIOS, opening_book, world
from engine.deal import DealState, standard_params
from engine.game import Buy, Game, Sell, TradeError, events_of, new_game, observe, preview, step
from engine.metrics import irr
from engine.quality import SCORE
from engine.report import report
from engine.settlement import TARGET, trade_type
from engine.stories import DAYS, EURIBOR, QUARTERS
from engine.view import LEVELS, eur, per_100, quarter_view

RISK = {rating: 5 - n for n, rating in enumerate(RATINGS)}  # CCC is 5, BB is 1
RISK_WORD = {0: "Stopped paying", 1: "Low risk", 2: "Fairly low risk", 3: "Medium risk", 4: "High risk", 5: "Very high risk"}
USUAL_EQUITY = 1_770_000  # what the owners get in a good quarter: a full tank

BROKEN = "This link is not valid. It may be incomplete, or from an older version of the game."

History = tuple[tuple[str, ...], ...]


def _action(text: str):
    kind, _, key = text.partition(":")
    if kind not in ("sell", "buy") or not key:
        raise TradeError("This trade is not possible.")
    return Sell(key) if kind == "sell" else Buy(key)


@lru_cache(maxsize=64)
def _played(seed: int, scenario: str, history: History) -> tuple[Game, dict | None]:
    """The game after these decisions, and the last quarter as the cascade shows it."""
    if not history:
        return new_game(seed, scenario), None
    game, _ = _played(seed, scenario, history[:-1])
    if game.deal.status != "active":
        raise TradeError(BROKEN)
    actions = [_action(a) for a in history[-1]]
    turn = step(game, actions)
    traded = preview(game, actions).deal
    events = events_of(game, traded)
    best = max([USUAL_EQUITY] + [amount for _, amount in game.deal.equity_flows[1:]])
    last = quarter_view(traded, events, turn.result, best, _borrowers(traded, events))
    return turn.game, last | {"news": _news(game, traded, events)}


def _borrowers(deal: DealState, events) -> dict:
    """80 places: the opening loans keep theirs, and new loans fill the empty ones."""
    held = {loan.id: "s" if loan.defaulted or loan.id in events.defaults else "p" for loan in deal.loans}
    new = [state for key, state in held.items() if key.startswith("Q")]
    each = [held.get(i.id) or (new.pop(0) if new else "g") for i in opening_book()]
    paying, stopped = (sum(s == letter for s in held.values()) for letter in "ps")
    return {"each": "".join(each), "text": f"{paying} borrowers are paying" + (f", {stopped} have stopped" if stopped else "")}


# ---------------------------------------------------------------- news


def _names(names: list[str]) -> str:
    shown = names[:3]
    more = f" and {len(names) - 3} more" if len(names) > 3 else ""
    return ", ".join(shown) + more


def _news(game: Game, deal: DealState, events) -> list[dict]:
    """What happened to the borrowers in the quarter just played."""
    issuers = world(game.seed, game.scenario).issuers
    names = {loan.id: issuers[loan.id].name for loan in deal.loans}
    before = {loan.id: loan.rating for loan in deal.loans if not loan.defaulted}
    moved = {i: RISK[new] - RISK[before[i]] for i, new in events.ratings.items() if i in before and i not in events.prepayments}

    def items(ids, tone: str, one: str, many: str) -> list[dict]:
        ids = sorted(ids)
        if not ids:
            return []
        head = one if len(ids) == 1 else many.format(len(ids))
        return [{"tone": tone, "text": f"{head}: {_names([names[i] for i in ids])}."}]

    return [
        *items(events.defaults, "bad", "1 company stopped paying", "{} companies stopped paying"),
        *items([i for i, m in moved.items() if m > 0], "bad", "1 company became riskier", "{} companies became riskier"),
        *items(events.recoveries, "good", "Part of a lost loan came back", "Part of {} lost loans came back"),
        *items([i for i, m in moved.items() if m < 0], "good", "1 company became safer", "{} companies became safer"),
        *items(events.prepayments, "good", "1 company repaid its loan early", "{} companies repaid their loans early"),
    ]


# ---------------------------------------------------------------- health of the deal


def _tests(deal: DealState) -> tuple[float, float, float]:
    """(value the loans can lose before a gate closes, tightest ratio, its minimum)."""
    p = deal.params
    n = coverage.adjusted_par(deal.loans, deal.principal_cash, p.expected_recovery, p.ccc_limit, p.discount_threshold).total
    debt, rows = 0.0, []
    for note, balance, deferred in zip(p.classes, deal.balances, deal.deferred, strict=True):
        debt += balance + deferred
        if note.oc_trigger is not None and debt > 0:
            rows.append((n - note.oc_trigger * debt, n / debt, note.oc_trigger))
    return min(rows) if rows else (n, 0.0, 0.0)


def _closed(deal: DealState) -> bool:
    """A check exactly at its minimum passes: that is where a repair leaves it."""
    _, ratio, minimum = _tests(deal)
    return ratio < minimum - coverage.TOLERANCE


def expected_losses(loans) -> float:
    """What the ratings alone say about the next year. News is not included."""
    return sum(
        loan.par * (1 - (1 - credit.MIGRATION[loan.rating][0]) ** 4) * (1 - standard_params().expected_recovery)
        for loan in loans if not loan.defaulted
    )


def _figures(game: Game, deal: DealState) -> dict:
    healthy = [loan for loan in deal.loans if not loan.defaulted]
    par = sum(loan.par for loan in healthy) + deal.principal_cash
    sold = sum(x.par * x.bid for x in observe(Game(game.seed, game.scenario, deal)).loans)
    owed = sum(deal.balances) + sum(deal.deferred)
    return {
        "room": _tests(deal)[0],
        "interest": sum(loan.par * (EURIBOR + loan.margin) * DAYS / 360 for loan in healthy),
        "losses": expected_losses(healthy),
        "weak": sum(loan.par for loan in healthy if loan.rating == "CCC") / par if par else 0.0,
        "cash": deal.principal_cash,
        "stake": max(0.0, sold + deal.principal_cash - owed),
    }


def _meters(game: Game) -> list[dict]:
    deal = game.deal
    f = _figures(game, deal)
    _, ratio, minimum = _tests(deal)
    received = sum(amount for _, amount in deal.equity_flows[1:])
    room, closed = f["room"], _closed(deal)
    return [
        {
            "id": "room", "label": "Safety margin", "text": eur(max(0.0, room)),
            "state": "bad" if closed else "warn" if room < 6_000_000 else "good",
            "word": "Gate closed" if closed else "Tight" if room < 6_000_000 else "Comfortable",
            "plain": f"What the loans can lose in value before a gate closes. The tightest check has "
                     f"{per_100(ratio)} of loans for every €100 owed, and needs {per_100(minimum)}.",
        },
        {
            "id": "owners", "label": "Owners", "text": eur(received + f["stake"]),
            "state": "good" if received + f["stake"] >= deal.params.equity_invested else "warn",
            "word": f"of {eur(deal.params.equity_invested)} invested",
            "plain": f"They have received {eur(received)}, and would get about {eur(f['stake'])} more if everything were "
                     f"sold today.",
        },
        {
            "id": "weak", "label": "Very risky loans", "text": f"{f['weak']:.1%}",
            "state": "bad" if f["weak"] > 0.075 else "warn" if f["weak"] > 0.05 else "good",
            "word": "limit 7.5%",
            "plain": "Above the limit, the extra loans count for less in the safety checks.",
        },
        {
            "id": "cash", "label": "Cash to invest", "text": eur(f["cash"]), "state": "good", "word": "",
            "plain": "It comes from loans that were repaid or sold. While it waits, it earns nothing."
            if deal.quarter < credit.REINVESTMENT_QUARTERS
            else "New loans can no longer be bought. This cash repays the lenders at the end of the quarter.",
        },
    ]


# ---------------------------------------------------------------- lists


def _flag(news: str, risk: int, before: int | None) -> tuple[str, str]:
    if risk == 0:
        return "stopped", "Stopped paying"
    if news == "bad":
        return "bad", "Bad news"
    if before and risk > before:
        return "worse", "Became riskier"
    if news == "good":
        return "good", "Good news"
    if before and risk < before:
        return "better", "Became safer"
    return "", ""


def _interest(par: float, margin: float) -> float:
    return par * (EURIBOR + margin) * DAYS / 360


def _pro(x, price: float) -> dict:
    """The same loan in the words of the market."""
    return {
        "margin": f"E+{x.margin * 10_000:.0f}", "price": f"{price * 100:.2f}", "life": f"{x.life:.1f}y",
        "score": "" if x.rating not in SCORE else f"{SCORE[x.rating]:,}",
    }


def _row(x, price: float, risk: int, before: int | None, gain: str, danger: str) -> dict:
    kind, text = _flag(x.news, risk, before)
    return {
        "id": x.id, "name": x.name, "sector": x.sector, "rating": x.rating if risk else "In default",
        "risk": risk, "risk_text": RISK_WORD[risk], "size": eur(x.par),
        "pays": f"{EURIBOR + x.margin:.2%}" if risk else "Nothing", "price": per_100(price),
        "flag": kind, "flag_text": text, "attention": kind in ("stopped", "bad", "worse") or risk == 5,
        "gain": gain, "danger": danger, "pro": _pro(x, price),
    }


def _loan_row(x) -> dict:
    risk = 0 if x.defaulted else RISK[x.rating]
    cash = eur(x.par * x.bid)
    if x.defaulted:
        gain = f"You get {cash} now, instead of waiting up to a year."
        danger = "In the end the company may pay back more than this."
    else:
        gain = f"You get {cash} now. If the company fails later, it is no longer your problem."
        danger = f"You give up {eur(_interest(x.par, x.margin))} of interest a quarter"
        danger += f" and accept a loss of {eur(x.par * (1 - x.bid))}." if x.bid < 0.999 else "."
    row = _row(x, x.bid, risk, None if x.defaulted else RISK.get(x.before), gain, danger)
    moved = f"from {x.before}" if x.before != x.rating and not x.defaulted else ""
    return row | {"pro": row["pro"] | {"moved": moved}}


def _offer_row(x) -> dict:
    risk = RISK[x.rating]
    gain = f"It pays {eur(_interest(x.par, x.margin))} of interest a quarter"
    gain += f", and {eur(x.par)} of loans costs only {eur(x.par * x.ask)}." if x.ask < 0.97 else "."
    danger = {
        1: "Few companies this safe fail, but it pays less than the others.",
        2: "It is fairly safe, but pays less than riskier loans.",
        3: "An ordinary company: most keep paying, some do not.",
        4: "This company is fragile, and more likely than most to stop paying.",
        5: "This company is in trouble. It could stop paying at any time.",
    }[risk]
    slow = not x.kyc_done or x.seller == "fund"
    if slow:
        why = "The paperwork is not finished" if not x.kyc_done else "The seller is usually slow"
        danger += f" {why}, so the loan may arrive late and earn nothing until then."
    row = _row(x, x.ask, risk, None, gain, danger)
    kind = trade_type(x.ask)
    settles = f"T+{TARGET[kind]} target ({kind}), {x.seller} seller, KYC {'done' if x.kyc_done else 'pending'}"
    return row | {
        "arrival": "May arrive late" if slow else "Arrives in about 2 weeks", "pro": row["pro"] | {"settles": settles},
    }


# ---------------------------------------------------------------- the end


def _end(game: Game) -> dict | None:
    deal = game.deal
    if deal.status == "active":
        return None
    received = sum(amount for _, amount in deal.equity_flows[1:])
    result = irr(deal.equity_flows)
    lost = any(b + d > 1 for b, d in zip(deal.balances, deal.deferred, strict=True))
    if lost:
        title = "Some lenders lost money"
    elif result >= 0.08:
        title = "A very good result"
    elif result >= 0:
        title = "Everyone got their money back"
    else:
        title = "The lenders are safe, but the owners lost money"
    people = [
        {
            "id": c.name, "name": f"Class {c.name}", "mood": "worried" if b + d > 1 else "happy",
            "text": f"Lost {eur(b + d)}" if b + d > 1 else "Repaid",
        }
        for c, b, d in zip(deal.params.classes, deal.balances, deal.deferred, strict=True)
    ]
    people.append({
        "id": "equity", "name": "Owners", "mood": "happy" if result >= 0 else "worried",
        "text": f"Put in {eur(deal.params.equity_invested)}, got {eur(received)}",
    })
    early = "There was not enough interest to pay Classes A and B, so the deal had to end early."
    return {
        "title": title, "irr_text": f"{result:.1%}", "irr_plain": "a year for the owners", "people": people,
        "lines": [early] if deal.status == "event_of_default" else [],
    }


# ---------------------------------------------------------------- requests from the page


def _screen(seed: int, scenario: str, history: History) -> dict:
    game, last = _played(seed, scenario, history)
    view, end = observe(game), _end(game)
    order = {"stopped": 0, "bad": 1, "worse": 2}

    def told(row: dict, x) -> dict:
        return row | {"news": x.news, "headline": headlines.headline(seed, x.id, x.sector, view.quarter, x.news)}

    loans = [] if end else sorted(
        (told(_loan_row(x), x) for x in view.loans), key=lambda r: (not r["attention"], order.get(r["flag"], 3), -r["risk"], r["name"])
    )
    return {
        "seed": seed, "scenario": scenario, "scenario_name": SCENARIOS[scenario].name,
        "quarter": min(view.quarter, QUARTERS), "quarters": QUARTERS, "can_buy": view.reinvesting,
        "meters": _meters(game), "compliance": [] if end else compliance.table(game.deal, world(seed, scenario)),
        "rules": [] if end else compliance.simple(game.deal, world(seed, scenario)), "news": last["news"] if last else [],
        "news_guide": headlines.GUIDE,
        "loans": loans, "offers": [] if end else [told(_offer_row(x), x) for x in view.offers],
        "levels": [{"id": key, "name": name, "plain": plain, "role": role} for key, name, plain, role in LEVELS],
        "last": last, "end": end,
    }


def _draft(seed: int, scenario: str, history: History, actions: list[str]) -> dict:
    game, _ = _played(seed, scenario, history)
    after = preview(game, [_action(a) for a in actions])
    old, new = _figures(game, game.deal), _figures(game, after.deal)
    rows = (
        ("room", "Safety margin", 1, eur), ("interest", "Interest a quarter", 1, eur),
        ("losses", "Losses to expect in a year", -1, eur),
        ("weak", "Very risky loans", -1, lambda x: f"{x:.1%}"), ("cash", "Cash to invest", 0, eur),
    )
    effects = []
    for key, label, sign, write in rows:
        a, b = (write(max(0.0, x[key])) for x in (old, new))
        change = (new[key] - old[key]) * sign
        verdict = "same" if a == b else "" if sign == 0 else "better" if change > 0 else "worse"
        effects.append({"id": key, "label": label, "before": a, "after": b, "verdict": verdict})
    trades = [
        {"id": t.loan, "text": f"{'Sell' if t.kind == 'sell' else 'Buy'} {eur(t.par)} at {per_100(t.price)}"}
        for t in after.trades
    ]
    closes = _closed(after.deal) and not _closed(game.deal)
    return {
        "effects": effects, "trades": trades, "compliance": compliance.compared(game.deal, after.deal, world(seed, scenario)),
        "warning": "These trades would close a gate." if closes else "",
    }


def _report(seed: int, scenario: str, history: History) -> dict:
    game, _ = _played(seed, scenario, history)
    if game.deal.status == "active":
        raise TradeError("The report appears when the game ends.")
    return report(seed, scenario, [[_action(a) for a in quarter] for quarter in history])


def _checked(request: dict) -> tuple[int, str, History]:
    """Anyone can edit a link, so nothing in it is trusted."""
    seed, scenario, history = (request.get(key) for key in ("seed", "scenario", "history"))
    good = (
        isinstance(seed, int) and 0 <= seed < 1_000_000_000
        and isinstance(scenario, str) and scenario in SCENARIOS
        and isinstance(history, list) and len(history) <= QUARTERS
        and all(isinstance(q, list) and all(isinstance(a, str) for a in q) for q in history)
    )
    if not good:
        raise TradeError(BROKEN)
    return seed, scenario, tuple(map(tuple, history))


def handle(request: dict) -> dict:
    try:
        if request.get("kind") in ("check", "example"):
            return checker.answer(request)
        args = _checked(request)
        if request["kind"] == "report":
            return {"ok": True, "report": _report(*args)}
        if request["kind"] == "draft":
            return {"ok": True, "draft": _draft(*args, request["actions"])}
        return {"ok": True, "screen": _screen(*args)}
    except TradeError as error:
        return {"ok": False, "error": str(error)}


def scenarios() -> list[dict]:
    return [
        {
            "id": key, "name": s.name, "plain": s.plain,
            "rate": f"About {credit.expected_default_rate(key):.0%} of the companies stop paying in 3 years.",
        }
        for key, s in SCENARIOS.items()
    ]
