"""Returns. Flows are (days since closing, amount), the first one negative."""

from collections.abc import Iterable, Sequence

Flow = tuple[int, float]


def irr(flows: Sequence[Flow]) -> float:
    """Effective annual IRR, Act/365, by bisection. A total loss is -100%."""
    if not any(amount > 0 for _, amount in flows):
        return -1.0

    def npv(growth: float) -> float:
        return sum(amount * growth ** (-day / 365) for day, amount in flows)

    low, high = 1e-9, 2.0
    while npv(high) > 0:
        high *= 2
        if high > 1e12:
            raise ValueError("IRR out of range")
    for _ in range(200):
        middle = (low + high) / 2
        if npv(middle) > 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2 - 1


def hurdle_balance(flows: Iterable[Flow], day: int, rate: float) -> float:
    """What the equity must still receive on `day` for its IRR to reach `rate`."""
    return max(0.0, -sum(amount * (1 + rate) ** ((day - when) / 365) for when, amount in flows))
