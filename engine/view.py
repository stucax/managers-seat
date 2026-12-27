"""Turns quarter results into frames the app can play.

The interface shows these values as they are. It does no arithmetic of its own.
"""

from engine import stories
from engine.deal import DealState
from engine.explain import interest_detail, payment_detail, principal_detail, test_detail
from engine.stories import Story
from engine.tour import tour
from engine.waterfall import CoverageResult, Payment, QuarterEvents, QuarterResult

LEVELS = (
    # id, name, what it is, its role in a few words for the drawing
    ("costs", "Running costs", "Administration and the first part of the manager's fee", "Keep the deal going"),
    ("A", "Class A", "Lowest risk, lowest return", "First in the queue"),
    ("B", "Class B", "Paid right after Class A", "Second in the queue"),
    ("C", "Class C", "Can be made to wait for its interest", "Third in the queue"),
    ("D", "Class D", "Can be made to wait for its interest", "Fourth in the queue"),
    ("E", "Class E", "Highest risk of the lenders", "Last of the lenders"),
    ("manager", "Manager", "The larger part of its fee, paid late", "Chooses the loans"),
    ("equity", "Owners", "They get whatever is left", "Keep what is left"),
)
GATES = ("A/B", "C", "D", "E", "Reinvestment")
LEVEL_OF = {
    "service_providers": "costs",
    "manager_senior": "costs",
    "manager_sub": "manager",
    "manager_incentive": "manager",
}
WHO = {
    "service_providers": "the companies that run the deal",
    "manager_senior": "the manager (the first part of its fee)",
    "manager_sub": "the manager (the larger part of its fee)",
    "manager_incentive": "the manager (a share of the extra profit)",
    "equity": "the owners",
}


def eur(amount: float) -> str:
    """Short and readable: €5.81m, €248.0m, €51k."""
    if amount >= 99_995_000:
        return f"€{amount / 1e6:.1f}m"
    if amount >= 999_500:
        return f"€{amount / 1e6:.2f}m"
    if amount >= 1_000:
        return f"€{amount / 1e3:.0f}k"
    return f"€{amount:.0f}"


def pct(ratio: float) -> str:
    return f"{ratio * 100:.1f}%"


def per_100(ratio: float) -> str:
    """A ratio in everyday words: the loans there are for every €100 of debt."""
    return f"€{ratio * 100:.2f}"


def _share(part: float, whole: float) -> float:
    return min(1.0, max(0.0, part / whole)) if whole > 0 else 0.0


def _loans(count: int) -> str:
    return "1 loan" if count == 1 else f"{count} loans"


class _Player:
    """Builds the frames of one quarter, keeping the picture up to date at each one."""

    def __init__(self, before: DealState, events: QuarterEvents, result: QuarterResult, best_equity: float):
        self.before, self.events, self.result, self.best_equity = before, events, result, best_equity
        self.frames: list[dict] = []
        self.unpaid: set[str] = set()  # those who find out at the end that nothing is left

    def start(self, stage: str, cash: float, text: str, detail: dict) -> None:
        self.stage, self.total, self.cash = stage, cash, cash
        self.level = {key: {"paid": 0.0, "due": 0.0, "redirected": 0.0, "why": []} for key, *_ in LEVELS}
        self.gates = {name: {"state": "waiting", "text": "", "minimum": "", "per_100": "", "why": []} for name in GATES}
        self.add("collect", None, text, detail=detail)

    def add(self, kind: str, focus: str | None, text: str, **extra) -> None:
        levels = {}
        for key, v in self.level.items():
            whole = self.best_equity if key == "equity" else v["due"]
            short = key != "equity" and v["due"] - v["paid"] > 1
            levels[key] = v | {
                "why": list(v["why"]),
                "fill": _share(v["paid"], whole),
                "short": short and self.stage == "interest",
                "text": f"{eur(v['paid'])} of {eur(v['due'])}" if short else eur(v["paid"]) if v["paid"] or v["due"] or v["why"] or key in self.unpaid else "",
                "mood": self.mood(key, v, short),
                "redirected_text": f"+ {eur(v['redirected'])} repaid" if v["redirected"] else "",
            }
        self.frames.append(
            {
                "kind": kind, "stage": self.stage, "focus": focus, "text": text,
                "cash": self.cash, "cash_text": eur(self.cash), "flow": _share(self.cash, self.total),
                "levels": levels, "gates": {name: gate | {"why": list(gate["why"])} for name, gate in self.gates.items()},
                "amount": 0.0, "amount_text": eur(extra.get("amount", 0.0)), "diverted": False, "detail": None,
            }
            | extra
        )

    def mood(self, key: str, v: dict, short: bool) -> str:
        """How the figure beside a level looks: waiting, happy or worried."""
        got = v["paid"] + v["redirected"] > 0
        if key in self.unpaid or short and (self.stage == "interest" or self.result.state.status != "active"):
            return "worried"
        if key == "equity" and v["why"] and not got:
            return "worried"
        return "happy" if got else "waiting"

    # ------------------------------------------------------------ frames

    def payment(self, p: Payment) -> None:
        diverted = p.rule in ("cure_from_interest", "cure_from_principal")
        self.cash -= p.amount
        key = LEVEL_OF.get(p.destination, p.destination)
        if key == "principal_cash":
            focus = "Reinvestment"
            self.gates[focus]["why"].append(len(self.frames))
        else:
            focus = key
            box = self.level[key]
            box["why"].append(len(self.frames))
            if diverted and self.stage == "interest":
                box["redirected"] += p.amount
            else:
                box["paid"] += p.amount
                # Within the principal stage the amount owed is the same debt, seen again.
                box["due"] = max(box["due"], p.inputs["owed"]) if "owed" in p.inputs and self.stage == "principal" else box["due"] + p.due
        text = self.payment_text(p)
        if diverted:
            self.redirected += p.amount
            if self.redirected >= self.current.cure_due - 1:
                self.gates[self.current.name]["state"] = "cured"
                text += " The deal is safe again and the gate reopens."
        self.add(
            "payment", focus, text, amount=p.amount, diverted=diverted,
            detail=payment_detail(p),
        )

    def payment_text(self, p: Payment) -> str:
        to = WHO.get(p.destination, f"Class {p.destination}")
        paid, missing = eur(p.amount), p.due - p.amount
        if p.rule == "cure_from_interest":
            return f"The gate is closed. {paid} meant for the lower levels repays {to} instead."
        if p.rule == "cure_from_principal":
            return f"{paid} of loan money repays {to}."
        if p.rule == "reinvestment":
            return f"{paid} stays in the deal to buy more loans, instead of going to the owners."
        if p.rule == "principal":
            return f"{to} gets {paid} of its money back."
        if p.rule == "deferred_interest":
            return f"{to} receives {paid} of interest it had been waiting for."
        if p.rule == "equity":
            if p.amount <= 0:
                return "Nothing is left. The owners receive nothing this quarter."
            return f"{paid} is left, and it all goes to the owners."
        if p.amount <= 0:
            return f"There is no cash left for {to}. {eur(p.due)} goes unpaid."
        if missing > 1:
            return f"{to[0].upper()}{to[1:]} should get {eur(p.due)}, but only {paid} is left."
        if p.rule == "interest":
            return f"{to} receives its interest: {paid}."
        return f"{paid} goes to {to}."

    def test(self, t: CoverageResult) -> None:
        self.current, self.redirected = t, 0.0
        self.gates[t.name] = {
            "state": "open" if t.passed else "closed",
            "text": pct(t.oc_ratio) if t.oc_ratio else "no debt",
            "minimum": f"min {pct(t.oc_trigger)}",
            "per_100": per_100(t.oc_ratio) if t.oc_ratio else "",
            "why": [len(self.frames)],
        }
        self.add(
            "test", t.name, self.test_text(t),
            detail=test_detail(t, self.result.adjusted_par),
        )

    def test_text(self, t: CoverageResult) -> str:
        if t.oc_ratio is None:
            return "These classes have been repaid, so there is nothing left to check."
        if t.stage == "principal":
            return "Interest alone was not enough to reopen this gate, so loan money is used as well."
        who = {"A/B": "Classes A and B", "C": "Classes A to C", "D": "Classes A to D"}.get(t.name, "all the lenders")
        fact = (
            f"For every €100 owed to {who}, there are {per_100(t.oc_ratio)} of loans. "
            f"The safe minimum is {per_100(t.oc_trigger)}"
        )
        if t.name == "Reinvestment":
            return f"{fact}, so an early warning goes off." if not t.passed else f"{fact}: no early warning."
        if t.passed:
            return f"{fact}: the gate stays open."
        if t.oc_ratio >= t.oc_trigger:
            return f"The loans cover the debt, but this quarter's interest does not cover enough of what {who} are due. The gate closes."
        return f"{fact}. The gate closes."


def _opening_text(events: QuarterEvents, before: DealState, r: QuarterResult) -> str:
    collected = f"{eur(r.interest_collected)} of interest comes in from the loans."
    if events.defaults:
        verb = "stops" if len(events.defaults) == 1 else "stop"
        weak = sum(events.ratings.get(loan.id) == "CCC" != loan.rating for loan in before.loans)
        riskier = f" and {weak} {'other looks' if weak == 1 else 'others look'} much riskier" if weak else ""
        return f"{_loans(len(events.defaults))} {verb} paying{riskier}. {collected}"
    return collected


def _principal_text(events: QuarterEvents, before: DealState, r: QuarterResult) -> str:
    if r.sale_proceeds:
        return f"The deal ends. The remaining loans are sold for {eur(r.sale_proceeds)}."
    if events.prepayments:
        return f"Borrowers also repay {_loans(len(events.prepayments))} in full. That loan money goes down the same pipe, separately."
    if events.recoveries:
        return f"{eur(sum(events.recoveries.values()))} is recovered from loans that stopped paying earlier."
    if r.state.principal_cash > before.principal_cash:
        return "The cash held back by the early warning joins the money set aside for new loans."
    return "The deal also has money set aside from repaid loans and earlier warnings."


def _paid(r: QuarterResult, to: str) -> float:
    return sum(p.amount for p in r.payments if p.destination == to)


def _paid_back(r: QuarterResult, name: str) -> float:
    return sum(p.amount for p in r.payments if p.rule == "principal" and p.destination == name)


def _summary(events: QuarterEvents, before: DealState, r: QuarterResult) -> list[str]:
    """What changed, who received, who lost."""
    failed = [t for t in r.tests if t.stage == "interest" and not t.passed]
    hard = [t.name for t in failed if t.name != "Reinvestment"]
    if events.defaults:
        changed = f"{_loans(len(events.defaults))} stopped paying."
    elif r.state.status != "active":
        changed = "The remaining loans were sold and the deal closed."
    elif events.recoveries:
        changed = f"{eur(sum(events.recoveries.values()))} was recovered from loans that had stopped paying."
    elif events.prepayments:
        changed = f"{_loans(len(events.prepayments))} {'was' if len(events.prepayments) == 1 else 'were'} repaid early."
    else:
        changed = "All the loans that were paying kept paying."

    equity = _paid(r, "equity")
    received = f"The owners received {eur(equity)}." if equity > 0 else "The owners received nothing."

    names = [c.name for c in r.state.params.classes]
    waiting = [n for n, d, old in zip(names, r.state.deferred, before.deferred, strict=True) if d - old > 1]
    if r.state.status != "active":
        lost = [
            f"Class {n} lost {eur(b + d)}"
            for n, b, d in zip(names, r.state.balances, r.state.deferred, strict=True)
            if b + d > 1
        ]
        last = "; ".join(lost) + "." if lost else "Every lender was repaid in full."
    elif hard:
        last = f"{'One safety check' if len(hard) == 1 else f'{len(hard)} safety checks'} failed, so cash was sent up to Class A."
        if waiting:
            last += f" {'Class' if len(waiting) == 1 else 'Classes'} {_join(waiting)} must wait for their interest."
    elif failed:
        last = "The early warning kept part of the owners' cash in the deal."
    else:
        last = "Every safety check passed, and nobody missed a payment."
    return [changed, received, last]


def _table(r: QuarterResult) -> list[dict]:
    """The figures used to compare two quarters."""
    names = [c.name for c in r.state.params.classes]

    def paid(name: str, *rules: str) -> float:
        return sum(p.amount for p in r.payments if p.destination == name and p.rule in rules)

    rows = [
        ("Interest from the loans", r.interest_collected),
        ("Loan money received", r.principal_collected + r.sale_proceeds),
        *((f"Interest paid to Class {n}", paid(n, "interest", "shortfall", "deferred_interest")) for n in names),
        ("Redirected by failed checks", sum(paid(n, "cure_from_interest", "cure_from_principal") for n in names)),
        ("Paid to the manager", sum(_paid(r, to) for to in WHO if to.startswith("manager"))),
        ("Paid to the owners", _paid(r, "equity")),
        *(
            (f"Still owed to Class {n}", b + d)
            for n, b, d in zip(names, r.state.balances, r.state.deferred, strict=True)
        ),
    ]
    last = next(t for t in r.tests if t.name == "E" and t.stage == "interest")
    return [{"label": label, "value": value, "text": eur(value)} for label, value in rows] + [
        {"label": "Loans compared with all the debt", "value": last.oc_ratio or 0.0, "text": pct(last.oc_ratio or 0.0)}
    ]


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _borrowers(before: DealState, events: QuarterEvents) -> dict:
    """One letter per loan of the original portfolio: p pays, s stopped paying, g gone (repaid or recovered)."""
    held = {loan.id: "s" if loan.defaulted or loan.id in events.defaults else "p" for loan in before.loans}
    each = "".join(held.get(loan.id, "g") for loan in stories.portfolio())
    stopped = f", {each.count('s')} have stopped" if "s" in each else ""
    return {"each": each, "text": f"{each.count('p')} borrowers are paying{stopped}"}


def quarter_view(
    before: DealState, events: QuarterEvents, r: QuarterResult, best_equity: float, borrowers: dict
) -> dict:
    ended = r.state.status != "active"
    player = _Player(before, events, r, best_equity)
    player.start("interest", r.interest_collected, _opening_text(events, before, r), interest_detail(before, events, r))

    def start_principal() -> None:
        cash = sum(q.amount for q in r.payments if q.source != "interest") + r.state.principal_cash
        player.start("principal", cash, _principal_text(events, before, r), principal_detail(before, events, r, cash))

    for kind, i in r.log:
        if kind == "payment":
            p = r.payments[i]
            stage = "interest" if p.source == "interest" else "principal"
            if p.amount <= 0 and (stage == "principal" or p.rule in ("reinvestment", "deferred_interest")):
                continue  # nothing moves
        else:
            t = r.tests[i]
            stage = t.stage
            if stage == "principal" and t.passed:
                continue  # already seen in the interest waterfall
            if stage == "principal" and t.cure_paid <= 0:
                continue  # no cash to redirect
        if stage == "principal" and player.stage == "interest":
            start_principal()
        player.payment(p) if kind == "payment" else player.test(t)
    empty = [c.name for c in r.state.params.classes if ended and _paid_back(r, c.name) <= 0]
    if _paid(r, "equity") > 0:
        empty = []  # repaid in earlier quarters, not left without cash
    if empty:
        player.unpaid = {*empty, "manager", "equity"}
        classes = ", ".join(f"Class {name}" for name in empty)
        player.add("kept", None, f"The cash has run out. {classes}, the manager and the owners get nothing more.")
    if r.state.principal_cash > 1:
        if player.stage == "interest":
            start_principal()
        player.add("kept", None, f"{eur(r.state.principal_cash)} is kept in the deal, ready to buy new loans.")
    return {
        "quarter": r.quarter,
        "period": "Closing" if ended else "Reinvestment" if events.reinvesting else "Repayment",
        "failed": any(not t.passed and t.name != "Reinvestment" for t in r.tests if t.stage == "interest"),
        "borrowers": borrowers,
        "frames": player.frames,
        "summary": _summary(events, before, r),
        "table": _table(r),
    }


def story_view(story: Story) -> dict:
    results = stories.play(story)
    # The sale at the end is so large that it would dwarf every other quarter.
    best_equity = max(_paid(r, "equity") for r in results[:-1])
    state, quarters = stories.new_deal(stories.standard_params(), stories.portfolio()), []
    for r in results:
        events = stories.events(story, r.quarter)
        quarters.append(quarter_view(state, events, r, best_equity, _borrowers(state, events)))
        state = r.state
    return {
        "id": story.id,
        "title": story.title,
        "plain": story.plain,
        "levels": [{"id": key, "name": name, "plain": plain, "role": role} for key, name, plain, role in LEVELS],
        "quarters": quarters,
    }


def app_data() -> dict:
    views = [story_view(story) for story in stories.STORIES]
    return {"stories": views, "tour": tour(next(v for v in views if v["id"] == "recovery"))}
