"""Three short decisions, each played in many possible futures.

Every challenge is a real moment of the game. The past, the prices and the news stay as they are, and the
luck from the coming quarter on is drawn again for each future. Both choices face the same futures, and the
automatic manager plays the rest of the game.

The results are heavy, so they are calculated here and saved for the page:
uv run python -m research.challenges
"""

import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import mean, quantiles, stdev

from engine import headlines, policy
from engine.credit import MIGRATION, SCENARIOS, Future, world
from engine.deal import standard_params
from engine.game import Action, Game, new_game, observe, preview, step
from engine.play import _action, _interest, _tests
from engine.settlement import first_quarter_interest, settlement_for
from engine.stories import DAYS, EURIBOR
from engine.view import eur, per_100

FUTURES = 1000
SAMPLE = 8  # futures the tests calculate again
SAME = 50_000  # a smaller difference counts as level
OUTPUT = Path(__file__).parent.parent / "web" / "src" / "challenges.json"
LOSS = 1 - standard_params().expected_recovery


@dataclass(frozen=True)
class Challenge:
    id: str
    seed: int
    scenario: str
    history: tuple[tuple[str, ...], ...]
    choices: tuple[str, str]  # the first one is the "bold" side of the chart


CHALLENGES = (
    Challenge("gate", 154, "base", ((), ()), ("sell:L58", "")),
    Challenge("cheap", 32, "recession", (("sell:L45", "buy:Q1-4"), ("sell:L12", "buy:Q2-4", "buy:Q2-3")), ("buy:Q3-4", "buy:Q3-1")),
    Challenge("wait", 3, "base", (("sell:L11", "sell:L33", "buy:Q1-4"),), ("buy:Q2-5", "buy:Q2-3")),
)


def start(c: Challenge) -> Game:
    game = new_game(c.seed, c.scenario)
    for quarter in c.history:
        game = step(game, [_action(a) for a in quarter]).game
    return game


def actions(choice: str) -> list[Action]:
    return [_action(choice)] if choice else []


# ---------------------------------------------------------------- the futures


@dataclass(frozen=True)
class Ending:
    received: float  # by the owners, in the whole game
    lost: bool  # did any lender lose money?
    shut_next: bool  # did a gate close in the coming quarter?
    shut: bool  # or at any time from now on?


def _shut(result) -> bool:
    return any(not t.passed for t in result.tests if t.stage == "interest" and t.name != "Reinvestment")


def play(c: Challenge, choice: str, number: int) -> Ending:
    game = start(c)
    turn = step(replace(game, future=Future(game.deal.quarter, number)), actions(choice))
    first = shut = _shut(turn.result)
    while turn.game.deal.status == "active":
        turn = step(turn.game, policy.decide(turn.game))
        shut = shut or _shut(turn.result)
    deal = turn.game.deal
    received = sum(amount for _, amount in deal.equity_flows[1:])
    return Ending(received, sum(deal.balances) + sum(deal.deferred) > 1, first, shut)


def _job(args: tuple[Challenge, str, int]) -> Ending:
    return play(*args)


# ---------------------------------------------------------------- the situation


def _seen(game: Game) -> dict:
    view = observe(game)
    return {x.id: x for x in (*view.loans, *view.offers)}


def _default_odds(rating: str) -> str:
    """In a year, from the rating alone."""
    odds = 1 - (1 - MIGRATION[rating][0]) ** 4
    return f"{odds:.0%}" if odds >= 0.01 else "less than 1%"


def _room(game: Game, choice: str) -> float:
    return _tests(preview(game, actions(choice)).deal)[0]


def _gate(c: Challenge, game: Game) -> dict:
    x = _seen(game)["L58"]
    now, after = _room(game, ""), _room(game, "sell:L58")
    title = headlines.headline(c.seed, x.id, x.sector, game.deal.quarter + 1, x.news)
    return {
        "title": "Sell now, or wait?",
        "teaser": "A company is in trouble and a gate is close to shutting. Do you take the loss?",
        "situation": [
            f"The loans can lose only {eur(now)} more before a gate closes. If it closes, cash meant for your owners "
            "goes to Class A instead.",
            f"One of your loans worries you. {x.name} is rated CCC, the weakest group, and today's news is bad: “{title}”.",
            f"You lent {eur(x.par)}. A buyer offers {per_100(x.bid)} for every €100.",
        ],
        "choices": [
            {
                "label": "Sell the loan", "short": "Selling",
                "gain": f"You get {eur(x.par * x.bid)} now. If the company fails later, it is no longer your problem.",
                "danger": f"You lose {eur(x.par * (1 - x.bid))} for certain, and only {eur(after)} is left before the gate closes.",
            },
            {
                "label": "Wait", "short": "Waiting",
                "gain": f"The loan keeps paying {eur(_interest(x.par, x.margin))} a quarter, and may recover.",
                "danger": f"If the company fails, you lose about {eur(x.par * LOSS)}, and much of the margin goes at once.",
            },
        ],
        "lesson": {
            "name": "Burning par",
            "what": "Professionals call this “burning par”: selling below €100 makes the loss final. Until then, a CCC "
                    "loan within the 7.5% limit still counts at its full €100 in the safety checks. So the check gets "
                    "worse when you sell, not when the company gets into trouble.",
            "weigh": [
                f"A sure loss against a possible one. If a failure costs {LOSS * 100:.0f} of every 100, losing "
                f"{(1 - x.bid) * 100:.0f} today only pays off when the odds of failing are above about "
                f"{(1 - x.bid) / LOSS:.0%}.",
                "How close the gate is. With little margin left, one failure can cut the owners' income.",
                "What the cash will do next. Sold loans only help if the money is put back to work.",
            ],
        },
    }


def _cheap(c: Challenge, game: Game) -> dict:
    seen = _seen(game)
    a, b = seen["Q3-4"], seen["Q3-1"]
    now = _room(game, "")
    up, flat = (_room(game, choice) - now for choice in c.choices)
    return {
        "title": "A bargain, or a trap?",
        "teaser": "One loan is cheap because buyers are afraid. The other is safe and dull. You can pay for one.",
        "situation": [
            f"You have {eur(game.deal.principal_cash)} in cash, enough for one loan of {eur(a.par)}. Two are for sale.",
            f"{a.name} is rated CCC, the weakest group. Its price is {per_100(a.ask)} for every €100, and it pays "
            f"{EURIBOR + a.margin:.2%} a year.",
            f"{b.name} is rated B+, fairly safe. Its price is {per_100(b.ask)}, and it pays {EURIBOR + b.margin:.2%}.",
        ],
        "choices": [
            {
                "label": f"Buy the cheap one, {a.name}", "short": "The cheap loan",
                "gain": f"If it is repaid in full, you gain {eur(a.par * (1 - a.ask))}, and it pays more interest until then.",
                "danger": f"About {_default_odds(a.rating)} of companies with this rating fail within a year.",
            },
            {
                "label": f"Buy the safe one, {b.name}", "short": "The safe loan",
                "gain": f"With this rating, {_default_odds(b.rating)} of companies fail within a year.",
                "danger": f"It pays {eur(_interest(a.par, a.margin) - _interest(b.par, b.margin))} less every quarter, "
                          "and there is little to gain on the price.",
            },
        ],
        "lesson": {
            "name": "Building par",
            "what": f"Professionals call this “building par”. You pay {per_100(a.ask)}, but the safety checks count the "
                    f"loan at €100. The safety margin grows by {eur(up)} on the first day, against {eur(flat)} with the safe "
                    "loan, although the fund became riskier. That is why the rules limit it: a loan bought below €80 "
                    "counts only at the price paid, and CCC loans above 7.5% count at market price.",
            "weigh": [
                "Why it is cheap. The low price is mostly pay for the risk. It is a real bargain only if the "
                "company is safer than other buyers think.",
                "Whether a better safety check means a better fund. Here it does not: the check improves and the risk grows.",
                "How much room is left for CCC loans. If others are downgraded later, this one takes up their space.",
            ],
        },
    }


def _wait(c: Challenge, game: Game) -> dict:
    seen, w = _seen(game), world(c.seed, c.scenario)
    a, b = seen["Q2-5"], seen["Q2-3"]
    arrive, cost = [], []
    for x in (a, b):
        s = settlement_for(w.issuers[x.id], x.ask)
        arrive.append(s.day)
        cost.append(first_quarter_interest(x.par, x.ask, EURIBOR, x.margin, DAYS, s).missed)
    extra = _interest(a.par, a.margin) - _interest(b.par, b.margin)
    quarters = math.ceil((cost[0] - cost[1]) / extra)
    return {
        "title": "More interest, or sooner?",
        "teaser": "Two similar loans at the same price. One pays more, but may take weeks to become yours.",
        "situation": [
            f"You have {eur(game.deal.principal_cash)} in cash and may buy one of two loans. Both are rated {a.rating}, "
            f"and both cost {per_100(a.ask)} for every €100.",
            f"{a.name} pays {EURIBOR + a.margin:.2%} a year. The seller is a fund, and the checks on the new lender are not "
            "finished. It may arrive late.",
            f"{b.name} pays {EURIBOR + b.margin:.2%}. The seller is a bank and the paperwork is ready.",
        ],
        "choices": [
            {
                "label": f"Buy the one that pays more, {a.name}", "short": "The slower loan",
                "gain": f"It pays {eur(extra)} more every quarter, once it arrives.",
                "danger": "Until then it earns nothing for you, and you do not know how long it will take.",
            },
            {
                "label": f"Buy the one that arrives sooner, {b.name}", "short": "The quicker loan",
                "gain": "It should start paying you in about two weeks.",
                "danger": "It pays a little less, every quarter, for as long as you hold it.",
            },
        ],
        "lesson": {
            "name": "Settlement and delayed compensation",
            "what": f"The time between the trade and the delivery is called “settlement”. The slower loan took {arrive[0]} "
                    f"days and the quicker one {arrive[1]}. Waiting cost {eur(cost[0])} against {eur(cost[1])}. It would have "
                    "been more without “delayed compensation”: after the target date, 10 business days for a healthy "
                    "loan, the buyer receives the interest and pays the cost of the money.",
            "weigh": [
                f"How long the extra interest takes to pay for the wait. Here, about {quarters} quarters.",
                "How many trades are like this. One slow loan costs little. Dozens a year are a real cost for the owners.",
                "The company matters more than the calendar. Whether each one keeps paying explains most of the "
                "difference between these futures.",
            ],
        },
    }


SITUATION = {"gate": _gate, "cheap": _cheap, "wait": _wait}


# ---------------------------------------------------------------- the results

BANDS = ((3e6, "more than €3m"), (2e6, "€2m to €3m"), (1e6, "€1m to €2m"), (SAME, "up to €1m"))


def _bands(differences: list[float], short: tuple[str, str]) -> list[dict]:
    """How often each choice came out ahead, and by how much. From the first choice to the second."""
    def share(low: float, high: float) -> float:
        return sum(low < d <= high for d in differences) / len(differences)

    tops = (math.inf, 3e6, 2e6, 1e6)
    first = [{"side": 0, "text": text, "share": share(low, top)} for (low, text), top in zip(BANDS, tops, strict=True)]
    mirrored = [-d for d in differences]
    second = [
        {"side": 1, "text": text, "share": sum(low < d <= top for d in mirrored) / len(mirrored)}
        for (low, text), top in zip(BANDS, tops, strict=True)
    ]
    level = {"side": None, "text": "about the same", "share": sum(abs(d) <= SAME for d in differences) / len(differences)}
    rows = [*first, level, *reversed(second)]
    return [r | {"value": _in_100(r["share"])} for r in rows]


def _in_100(share: float) -> str:
    """In every 100 futures."""
    return f"{share * 100:.0f}" if share == 0 or share >= 0.01 else "under 1"


def result(c: Challenge, short: tuple[str, str], endings: tuple[list[Ending], list[Ending]]) -> dict:
    differences = [a.received - b.received for a, b in zip(*endings, strict=True)]
    wins = [mean(d > SAME for d in differences), mean(d < -SAME for d in differences)]
    average, error = mean(differences), 1.96 * stdev(differences) / math.sqrt(len(differences))
    ahead = 0 if average > 0 else 1
    if abs(average) <= error:
        told = "On average, the two choices ended level: the difference is too small to tell apart from luck."
    else:
        told = (
            f"On average, {short[ahead][0].lower() + short[ahead][1:]} left the owners with {eur(abs(average))} more "
            f"(give or take {eur(error)})."
        )
    soon = c.id == "gate"

    def row(name: str, write) -> dict:
        return {"name": name, "values": [write(e) for e in endings]}

    return {
        "headline": [
            f"In {_in_100(wins[0])} of every 100 futures, {short[0][0].lower() + short[0][1:]} left the owners with more.",
            f"In {_in_100(wins[1])}, it was {short[1][0].lower() + short[1][1:]}.",
        ],
        "average": told,
        "luck": f"Whatever you chose, the other choice did better in at least {_in_100(min(wins))} of every 100 futures. "
                "A sensible decision can still go badly, and a poor one can go well.",
        "bands": _bands(differences, short),
        "table": [
            row("Owners receive, on average", lambda e: eur(mean(x.received for x in e))),
            row("In the 10 worst of every 100, less than", lambda e: eur(quantiles((x.received for x in e), n=10)[0])),
            row(
                "A gate closes in the next quarter" if soon else "A gate closes before the end",
                lambda e: f"{_in_100(mean(x.shut_next if soon else x.shut for x in e))} in 100",
            ),
            row("Some lenders lose money", lambda e: f"{_in_100(mean(x.lost for x in e))} in 100"),
        ],
        "sample": [[round(x.received) for x in e[:SAMPLE]] for e in endings],
    }


def described(c: Challenge) -> dict:
    game = start(c)
    return {
        "id": c.id, "when": f"{SCENARIOS[c.scenario].name}, quarter {game.deal.quarter + 1} of 12",
        **SITUATION[c.id](c, game),
    }


def main() -> None:
    told = []
    with ProcessPoolExecutor() as pool:
        for c in CHALLENGES:
            text = described(c)
            short = tuple(x["short"] for x in text["choices"])
            endings = tuple(
                list(pool.map(_job, [(c, choice, n) for n in range(FUTURES)], chunksize=25)) for choice in c.choices
            )
            told.append(text | {"result": result(c, short, endings)})
            print(c.id, *told[-1]["result"]["headline"], told[-1]["result"]["average"])
    data = {"futures": f"{FUTURES:,}", "challenges": told}
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
