"""The final report: the result, the comparison and the decisions that mattered most.

A decision is measured by playing the same game again without it. All the other decisions stay,
as long as the rules still allow them, and so do all the events.
"""

from collections.abc import Callable
from dataclasses import dataclass

from engine import policy
from engine.credit import World, world
from engine.game import Action, Game, Sell, Trade, new_game, step
from engine.metrics import irr
from engine.view import eur, per_100

SMALL = 50_000  # a smaller effect is not worth telling


@dataclass(frozen=True)
class Outcome:
    received: float  # by the owners
    irr: float
    lost: float  # by the lenders
    delay: float  # interest missed while purchases were on their way
    trades: tuple[tuple[Trade, ...], ...]  # per quarter


@dataclass(frozen=True)
class Decision:
    quarter: int
    trade: Trade
    effect: float  # owners' cash with the decision, less without it


def finish(game: Game, choose: Callable[[Game], list[Action]]) -> Outcome:
    """Play from here to the end."""
    delay, trades = 0.0, []
    while game.deal.status == "active":
        turn = step(game, choose(game))
        game, delay = turn.game, delay + turn.result.settlement_cost
        trades.append(turn.trades)
    deal = game.deal
    return Outcome(
        sum(amount for _, amount in deal.equity_flows[1:]), irr(deal.equity_flows),
        sum(deal.balances) + sum(deal.deferred), delay, tuple(trades),
    )


def decisions(seed: int, scenario: str, history: list[list[Action]]) -> tuple[Outcome, list[Decision]]:
    """The player's outcome and the effect of each trade."""
    games = [new_game(seed, scenario)]
    for actions in history:
        games.append(step(games[-1], actions).game)
    actual = finish(games[0], lambda g: history[g.deal.quarter])

    found = []
    for q, actions in enumerate(history):
        for n, action in enumerate(actions):
            def choose(g: Game, q=q, n=n) -> list[Action]:
                now = g.deal.quarter
                # The deal may last longer without this trade: then nothing more is done.
                plan = history[now] if now < len(history) else []
                return policy.allowed(g, plan[:n] + plan[n + 1:] if now == q else plan)

            without = finish(games[q], choose)
            key = action.loan if isinstance(action, Sell) else action.offer
            trade = next(t for t in actual.trades[q] if t.loan == key)
            # Cash paid to the owners before this quarter is the same in both.
            found.append(Decision(q + 1, trade, actual.received - without.received))
    return actual, found


# ---------------------------------------------------------------- what the page shows


def _afterwards(w: World, d: Decision) -> str:
    path = w.paths[d.trade.loan]
    if path.default_quarter and path.default_quarter < d.quarter:
        return f"It had already stopped paying. In the end, {per_100(path.recovery)} of every €100 came back."
    if path.default_quarter:
        when = "in that same quarter" if path.default_quarter == d.quarter else f"in quarter {path.default_quarter}"
        return f"The company stopped paying {when}."
    if path.prepay_quarter:
        when = "in that same quarter" if path.prepay_quarter == d.quarter else f"in quarter {path.prepay_quarter}"
        return f"The company repaid its loan in full {when}."
    return "The company kept paying until the end."


def _told(w: World, d: Decision | None) -> dict | None:
    if d is None:
        return None
    verb = "sold" if d.trade.kind == "sell" else "bought"
    more = "less" if d.effect > 0 else "more"
    return {
        "what": f"Quarter {d.quarter}: you {verb} {w.issuers[d.trade.loan].name} at {per_100(d.trade.price)}",
        "effect": eur(abs(d.effect)),
        "why": f"Without this trade, the owners would have received {eur(abs(d.effect))} {more}.",
        "after": _afterwards(w, d),
    }


def _line(name: str, o: Outcome) -> dict:
    return {
        "name": name, "irr": f"{o.irr:.1%}", "received": eur(o.received),
        "lenders": f"Lost {eur(o.lost)}" if o.lost > 1 else "All repaid", "safe": o.lost <= 1,
    }


def _verdict(you: Outcome, auto: Outcome) -> str:
    """The goal has two parts: first the lenders, then the owners."""
    if (you.lost <= 1) != (auto.lost <= 1):
        if you.lost <= 1:
            return "You beat the automatic manager: your lenders were all repaid, and its lenders were not."
        return "The automatic manager did better: its lenders were all repaid, and yours were not."
    if f"{you.irr:.1%}" == f"{auto.irr:.1%}":
        return "You and the automatic manager finished level."
    if you.irr > auto.irr:
        return f"You beat the automatic manager. The owners' return was {you.irr:.1%} a year, against {auto.irr:.1%}."
    return f"The automatic manager did better this time: {auto.irr:.1%} a year for the owners, against your {you.irr:.1%}."


def report(seed: int, scenario: str, history: list[list[Action]]) -> dict:
    w = world(seed, scenario)
    you, found = decisions(seed, scenario, history)
    auto = finish(new_game(seed, scenario), policy.decide)
    nothing = finish(new_game(seed, scenario), lambda g: [])
    worst = min(found, key=lambda d: d.effect, default=None)
    best = max(found, key=lambda d: d.effect, default=None)
    if not found:
        note = "You made no trades, so there is no decision to measure."
    elif worst.effect > -SMALL and best.effect < SMALL:
        note = "None of your trades changed the owners' result by much."
    else:
        note = "Each trade is measured by playing the same game again without it."
    return {
        "verdict": _verdict(you, auto),
        "table": [_line("You", you), _line("Automatic manager", auto), _line("Doing nothing", nothing)],
        "manager": policy.PLAIN,
        "costliest": _told(w, worst if worst and worst.effect <= -SMALL else None),
        "best": _told(w, best if best and best.effect >= SMALL else None),
        "note": note,
        "delay": f"Loans you bought took time to arrive. Meanwhile, the deal missed {eur(you.delay)} of interest, "
        "after compensation for the late ones."
        if you.delay >= 1000 else "",
    }
