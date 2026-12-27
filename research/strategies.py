"""Plays many games with simple strategies, to check that none of them always wins.

Run from the project root: uv run python -m research.strategies [games per scenario]
"""

import sys
from collections.abc import Callable
from statistics import mean, median

from engine.credit import RATINGS, SCENARIOS, expected_default_rate
from engine.game import Action, Buy, Game, Sell, TradeError, View, new_game, observe, preview, step
from engine.metrics import irr

Policy = Callable[[View], list[Action]]
RANK = {r: n for n, r in enumerate(RATINGS)}


def nothing(view: View) -> list[Action]:
    return []


def buy_safest(view: View) -> list[Action]:
    return [Buy(o.id) for o in sorted(view.offers, key=lambda o: (-RANK[o.rating], o.ask))]


def buy_cheapest(view: View) -> list[Action]:
    return [Buy(o.id) for o in sorted(view.offers, key=lambda o: o.ask)]


def buy_highest_margin(view: View) -> list[Action]:
    return [Buy(o.id) for o in sorted(view.offers, key=lambda o: -o.margin)]


def sell_all_bad_news(view: View) -> list[Action]:
    bad = sorted((x for x in view.loans if x.news == "bad"), key=lambda x: RANK[x.rating])
    return [Sell(x.id) for x in bad[:2]] + buy_safest(view)


def sell_weakest(view: View) -> list[Action]:
    weak = [x for x in view.loans if x.rating == "CCC" and not x.defaulted]
    return [Sell(x.id) for x in weak[:2]] + buy_safest(view)


def selective(view: View) -> list[Action]:
    """Sells the most fragile loan with bad news; buys good margin without bad news."""
    bad = [x for x in view.loans if x.news == "bad" and x.rating in ("CCC", "B-") and x.bid > 0.70]
    good = sorted((o for o in view.offers if o.news != "bad" and RANK[o.rating] >= 1), key=lambda o: -o.margin)
    return [Sell(x.id) for x in sorted(bad, key=lambda x: (RANK[x.rating], -x.bid))[:1]] + [Buy(o.id) for o in good]


def gamble(view: View) -> list[Action]:
    """Swaps safe loans for the riskiest ones on offer."""
    safe = sorted((x for x in view.loans if x.rating == "BB"), key=lambda x: -x.bid)
    risky = [o for o in view.offers if o.rating in ("CCC", "B-")]
    return [Sell(x.id) for x in safe[:1]] + [Buy(o.id) for o in sorted(risky, key=lambda o: o.ask)]


POLICIES: dict[str, Policy] = {
    f.__name__: f
    for f in (nothing, buy_safest, buy_cheapest, buy_highest_margin, sell_all_bad_news, sell_weakest, selective, gamble)
}


def allowed(game: Game, wanted: list[Action]) -> list[Action]:
    """Keep the trades that the rules accept, in order."""
    actions: list[Action] = []
    for action in wanted:
        if len(actions) == 3:
            break
        try:
            preview(game, [*actions, action])
            actions.append(action)
        except TradeError:
            pass
    return actions


def play(seed: int, scenario: str, policy: Policy) -> dict:
    game, cost, trades, failed = new_game(seed, scenario), 0.0, 0, 0
    while game.deal.status == "active":
        turn = step(game, allowed(game, policy(observe(game))))
        game, cost, trades = turn.game, cost + turn.result.settlement_cost, trades + len(turn.trades)
        failed += any(not t.passed and t.name != "Reinvestment" for t in turn.result.tests if t.stage == "interest")
    owed = [b + d for b, d in zip(game.deal.balances, game.deal.deferred, strict=True)]
    return {
        "irr": irr(game.deal.equity_flows), "loss": [x > 1 for x in owed], "trades": trades, "cost": cost,
        "failed": failed, "ended_early": game.deal.status == "event_of_default",
    }


def main(games: int) -> None:
    for scenario in SCENARIOS:
        print(f"\n{SCENARIOS[scenario].name}: {expected_default_rate(scenario):.1%} of loans expected to default in 3 years")
        results = {name: [play(seed, scenario, policy) for seed in range(games)] for name, policy in POLICIES.items()}
        best = [max(results, key=lambda n: results[n][g]["irr"]) for g in range(games)]
        print(f"{'':20}{'median':>8}{'mean':>8}{'worst10%':>9}{'best in':>9}{'E loses':>9}{'D loses':>9}{'fails':>7}{'trades':>8}{'delay k':>9}")
        for name, rows in results.items():
            irrs = sorted(r["irr"] for r in rows)
            print(
                f"{name:20}{median(irrs):8.1%}{mean(irrs):8.1%}{irrs[games // 10]:9.1%}{best.count(name) / games:9.0%}"
                f"{mean(r['loss'][4] for r in rows):9.0%}{mean(r['loss'][3] for r in rows):9.0%}"
                f"{mean(r['failed'] for r in rows):7.1f}{mean(r['trades'] for r in rows):8.1f}{mean(r['cost'] for r in rows) / 1e3:9.0f}"
            )


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
