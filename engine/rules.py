"""One entry per payment rule: the text behind the "Why?" panel and the in-app help."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    title: str
    plain: str  # for someone who has never seen a CLO
    formula: str


RULES = {
    "collect_interest": Rule(
        "Interest from the loans",
        "The companies that borrowed pay interest every quarter. Loans that stopped paying bring in nothing.",
        "amount of the loans × (Euribor, at least 0% + average margin) × days / 360",
    ),
    "collect_principal": Rule(
        "Loan money (principal)",
        "This is the money that was lent, not the interest on it: loans repaid, recovered or sold, and cash set aside earlier.",
        "sum of the amounts below",
    ),
    "oc_test": Rule(
        "Safety check (coverage test)",
        "A health check. The loans must be worth clearly more than the debt (OC), and the interest coming in "
        "must be clearly more than the interest due (IC). If either falls below its minimum, the gate closes.",
        "OC = N / D. IC = interest left after costs / interest due. Both must reach their minimum.",
    ),
    "early_warning": Rule(
        "Early warning",
        "A stricter version of the last test, used while the manager can still buy loans. It acts before the "
        "situation is serious.",
        "OC = N / D, with a higher minimum",
    ),
    "expenses": Rule(
        "Expenses",
        "The companies that run the deal's administration are paid before anyone else.",
        "fee base × annual rate × days / 360",
    ),
    "senior_fee": Rule(
        "Senior management fee",
        "The manager receives a first, smaller part of its fee before the noteholders.",
        "fee base × annual rate × days / 360",
    ),
    "interest": Rule(
        "Interest on the notes",
        "Each class earns interest on what it is owed. The safest class is paid first.",
        "amount owed × (Euribor, at least 0% + margin) × days / 360",
    ),
    "deferred_interest": Rule(
        "Deferred interest",
        "This class missed interest in an earlier quarter. Now there is enough cash to catch up.",
        "deferred interest outstanding",
    ),
    "cure_from_interest": Rule(
        "Cash redirected by a failed test",
        "There are too few loans, or too little interest, for the debt. Cash meant for the lower levels "
        "repays the safest class instead, until the test passes.",
        "OC: D − N / trigger. IC: debt to repay until interest due = interest available / trigger. The larger applies.",
    ),
    "cure_from_principal": Rule(
        "Test cured with principal",
        "Interest was not enough to fix the test, so repaid loans are used too. It takes far more cash, "
        "because that cash already counted as an asset.",
        "OC: (trigger × D − N) / (trigger − 1). IC: as with interest. The larger applies.",
    ),
    "reinvestment": Rule(
        "Interest kept to buy loans",
        "An early warning went off. Up to half of the interest left stays in the deal to buy more loans.",
        "lower of trigger × D − N and cap × interest left",
    ),
    "sub_fee": Rule(
        "Subordinated management fee",
        "The larger part of the manager's fee is paid only after the noteholders.",
        "fee base × annual rate × days / 360 + unpaid fees",
    ),
    "equity": Rule(
        "Payment to the equity",
        "The owners of the deal receive what is left after everyone else. It can be a lot, or nothing.",
        "cash left, less the incentive fee",
    ),
    "incentive_fee": Rule(
        "Incentive fee",
        "The equity has earned its target return, so the manager now shares in the extra profit.",
        "share × cash left above the amount that brings the equity IRR to the hurdle",
    ),
    "shortfall": Rule(
        "Senior payment covered by principal",
        "Interest was not enough for a senior payment, so repaid loans cover the gap.",
        "amount due − amount paid from interest",
    ),
    "principal": Rule(
        "Repayment of the notes",
        "The notes are repaid in strict order: a class receives nothing until those above it are repaid.",
        "lower of cash left and amount owed",
    ),
}
