"""The automatic manager. It gets the same view as the player, and nothing more."""

import math

from engine.credit import MIGRATION, OFFER_SIZE
from engine.game import MAX_ACTIONS, Action, Buy, Game, Offer, Sell, TradeError, View, observe, preview

PLAIN = (
    "It sells the weakest companies when there is bad news about them, keeps enough trades to put the cash to work, "
    "and buys what pays most after allowing for risk. It sees only what you see."
)
LOSS = 0.40  # part of a loan lost in a default, a little more than average
DISCOUNT_VALUE = 0.60  # how much of a low price it counts as gain


def value(offer: Offer) -> float:
    """A year of margin, plus part of the discount, less a year of expected losses."""
    return offer.margin + (1 - offer.ask) * DISCOUNT_VALUE - 4 * MIGRATION[offer.rating][0] * LOSS


def manager(view: View) -> list[Action]:
    """What it would like to do, best first. The rules may not allow all of it."""
    bad = [x for x in view.loans if x.news == "bad" and not x.defaulted]
    sales = [x for x in bad if x.rating == "CCC"][:MAX_ACTIONS]
    purchases = min(MAX_ACTIONS, math.ceil(view.cash / OFFER_SIZE)) if view.reinvesting else 0
    spare = max(0, MAX_ACTIONS - len(sales) - purchases)
    sales += [x for x in bad if x.rating == "B-"][:spare]
    offers = sorted((o for o in view.offers if o.news != "bad"), key=lambda o: (-value(o), o.id))
    return [Sell(x.id) for x in sales] + [Buy(o.id) for o in offers]


def allowed(game: Game, wanted: list[Action]) -> list[Action]:
    """Keep the trades that the rules accept, in order."""
    actions: list[Action] = []
    for action in wanted:
        if len(actions) == MAX_ACTIONS:
            break
        try:
            preview(game, [*actions, action])
            actions.append(action)
        except TradeError:
            pass
    return actions


def decide(game: Game) -> list[Action]:
    return allowed(game, manager(observe(game)))
