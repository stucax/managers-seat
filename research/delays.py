"""How much does waiting for loans cost the owners?

The automatic manager plays each game once. Its trades are then repeated in the same game, with every
purchase arriving after a fixed number of days. Only the wait changes, so the difference is its cost.

Run from the project root: uv run python -m research.delays
"""

import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, stdev

from engine import policy
from engine.game import Action, new_game, step
from engine.metrics import irr
from engine.deal import standard_params
from engine.settlement import Delivery
from engine.stories import QUARTERS
from engine.view import eur

GAMES = 1000
SAMPLE = 3  # games the tests repeat
SCENARIOS = ("base", "recession")
DAYS_TO_ARRIVE = (0, 7, 14, 21, 28, 35, 42, 49, 56)
OUTPUT = Path(__file__).parent.parent / "web" / "src" / "delays.json"


@dataclass(frozen=True)
class Run:
    received: float  # by the owners, in the whole game
    irr: float
    missed: float  # interest the deal did not get while waiting, after compensation
    bought: tuple[str, ...]


def plan_of(seed: int, scenario: str) -> list[list[Action]]:
    """What the automatic manager does, with the usual delivery times."""
    game, plan = new_game(seed, scenario), []
    while game.deal.status == "active":
        plan.append(policy.decide(game))
        game = step(game, plan[-1]).game
    return plan


def replay(seed: int, scenario: str, plan: list[list[Action]], delivery: Delivery | None) -> Run:
    game, missed, bought = new_game(seed, scenario, delivery), 0.0, []
    while game.deal.status == "active":
        q = game.deal.quarter
        # A different wait can close a gate, and then a trade may no longer be allowed.
        turn = step(game, policy.allowed(game, plan[q] if q < len(plan) else []))
        game, missed = turn.game, missed + turn.result.settlement_cost
        bought += [t.loan for t in turn.trades if t.kind == "buy"]
    flows = game.deal.equity_flows
    return Run(sum(amount for _, amount in flows[1:]), irr(flows), missed, tuple(bought))


CASES = {
    "usual": None,
    **{f"{day} paid": Delivery(day) for day in DAYS_TO_ARRIVE},
    **{f"{day} unpaid": Delivery(day, compensated=False) for day in DAYS_TO_ARRIVE},
}


def _game(args: tuple[int, str]) -> dict[str, Run]:
    plan = plan_of(*args)
    return {name: replay(*args, plan, delivery) for name, delivery in CASES.items()}


def cost(games: list[dict[str, Run]], case: str) -> dict:
    """Against the same games with no wait at all. The margin of error is 95%."""
    pairs = [(g["0 paid"], g[case]) for g in games]
    money, points = [a.received - b.received for a, b in pairs], [a.irr - b.irr for a, b in pairs]

    def average(values: list[float]) -> tuple[float, float]:
        return mean(values), 1.96 * stdev(values) / math.sqrt(len(values))

    return {
        "money": average(money), "points": average(points),
        "missed": mean(b.missed for _, b in pairs), "bought": mean(len(b.bought) for _, b in pairs),
        "same": mean(a.bought == b.bought for a, b in pairs),
    }


def sample(scenario: str, seed: int) -> list[int]:
    return [round(run.received) for run in _game((seed, scenario)).values()]


def described(results: dict[str, dict[str, dict]]) -> dict:
    """What the page shows. The chart is for normal times; the table also has the recession."""
    normal = results["base"]
    money = {case: c["money"][0] for case, c in normal.items()}
    usual, bought = normal["usual"], normal["usual"]["bought"]
    before = money["14 paid"] / 14  # nobody compensates these days
    after = (money["56 paid"] - money["28 paid"]) / 28  # every purchase is past its target
    failure = 5_000_000 * (1 - standard_params().expected_recovery)
    top = max(money.values())

    def text(c: dict) -> str:
        return f"{eur(c['money'][0])} ± {eur(c['money'][1])}" if c["money"][0] else eur(0)

    return {
        "headline": f"Waiting for loans costs the owners about {usual['points'][0] * 100:.1f} points of return a year.",
        "scale": f"That is {eur(usual['money'][0])} over {QUARTERS // 4} years, in normal times, with about {bought:.0f} loans "
                 f"bought in each game. It is real money, but one company that fails costs about {eur(failure)}.",
        "findings": [
            {
                "title": "The first days are the most expensive.",
                "text": "The target for a healthy loan is 10 business days, which is 14 days on the calendar, and 28 for a troubled one. Until then, "
                        f"nobody makes up for the wait. Each day costs the owners about {eur(before)}, over all the loans bought.",
            },
            {
                "title": "After the target, each day costs much less.",
                "text": f"The seller then passes on the interest, and the buyer pays only the cost of the money. A day "
                        f"costs about {eur(after)}.",
            },
            {
                "title": "Being a week faster is worth more than avoiding two late weeks.",
                "text": f"Going from 14 days to 7 saves {eur(money['14 paid'] - money['7 paid'])}. Going from 28 days to 14 saves "
                        f"{eur(money['28 paid'] - money['14 paid'])}.",
            },
        ],
        "games": f"{GAMES:,}",
        "top": eur(top),
        "points": [
            {
                "day": day,
                **{
                    key: {"height": money[f"{day} {key}"] / top, "text": eur(money[f"{day} {key}"])}
                    for key in ("paid", "unpaid")
                },
            }
            for day in DAYS_TO_ARRIVE
        ],
        "table": [
            {"day": str(day), "values": [text(results[s][f"{day} {key}"]) for s in SCENARIOS for key in ("paid", "unpaid")]}
            for day in DAYS_TO_ARRIVE
        ],
        "sample": [sample(scenario, seed) for scenario in SCENARIOS for seed in range(SAMPLE)],
        "check": [
            {
                "scenario": s,
                **{key: [round(results[s][f"{d} {key}"]["money"][0]) for d in DAYS_TO_ARRIVE] for key in ("paid", "unpaid")},
                "largest_error": round(max(c["money"][1] for c in results[s].values())),
            }
            for s in SCENARIOS
        ],
    }


def main() -> None:
    results: dict[str, dict[str, dict]] = {}
    with ProcessPoolExecutor() as pool:
        for scenario in SCENARIOS:
            games = list(pool.map(_game, [(seed, scenario) for seed in range(GAMES)], chunksize=20))
            print(scenario)
            results[scenario] = {case: cost(games, case) for case in CASES}
            for case, c in results[scenario].items():
                print(
                    f"  {case:10} owners {c['money'][0] / 1e3:7.0f}k +- {c['money'][1] / 1e3:4.0f}k   "
                    f"IRR {c['points'][0] * 100:5.2f} +- {c['points'][1] * 100:4.2f}   deal missed {c['missed'] / 1e3:5.0f}k   "
                    f"purchases {c['bought']:.1f}   same trades {c['same']:.1%}"
                )
    OUTPUT.write_text(json.dumps(described(results), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
