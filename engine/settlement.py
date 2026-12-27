"""From trade to delivery. A loan bought today arrives later, and earns nothing until then.

Target: 10 business days for par trades, 20 for distressed ones, as in public descriptions of
European loan trading. After the target, the buyer receives the loan's interest and pays the cost
of funding the price at Euribor. How long each trade takes is an illustrative opinion, not data.
"""

import math
from dataclasses import dataclass

DISTRESSED_BELOW = 0.90
TARGET = {"par": 10, "distressed": 20}  # business days
TYPICAL = {"par": 9, "distressed": 22}  # with a bank and KYC done
FUND_EXTRA = 4
KYC_EXTRA = 12
LONGEST = 60


@dataclass(frozen=True)
class Settlement:
    target_day: int  # calendar days after the trade
    day: int


@dataclass(frozen=True)
class Delivery:
    """For the study of delays: every purchase arrives on the same day, whatever its seller."""

    day: int
    compensated: bool = True

    def of(self, usual: Settlement) -> Settlement:
        # With a target that is never reached, no day is late and nothing is compensated.
        return Settlement(usual.target_day if self.compensated else 10**6, self.day)


@dataclass(frozen=True)
class FirstQuarter:
    interest: float
    compensation: float
    missed: float  # interest of the days before delivery, less the compensation


def trade_type(price: float) -> str:
    return "distressed" if price < DISTRESSED_BELOW else "par"


def calendar_days(business_days: int) -> int:
    return round(business_days * 7 / 5)


def settlement_for(issuer, price: float) -> Settlement:
    """`issuer` gives the seller, the state of the KYC checks and the luck of this trade."""
    kind = trade_type(price)
    typical = TYPICAL[kind] + (issuer.counterparty == "fund") * FUND_EXTRA + (not issuer.kyc_done) * KYC_EXTRA
    days = min(LONGEST, max(3, round(typical * math.exp(0.35 * issuer.settlement_luck))))
    return Settlement(calendar_days(TARGET[kind]), calendar_days(days))


def first_quarter_interest(
    par: float, price: float, euribor: float, margin: float, days: int, s: Settlement
) -> FirstQuarter:
    euribor = max(euribor, 0.0)
    rate = (euribor + margin) / 360
    arrives = min(s.day, days)
    late = max(0, arrives - s.target_day)
    compensation = par * rate * late - par * price * euribor / 360 * late
    return FirstQuarter(par * rate * (days - arrives), compensation, par * rate * arrives - compensation)
