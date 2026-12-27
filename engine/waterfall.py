"""One quarter of the deal: collect, test, pay in order, and record every payment."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, replace

from engine import coverage
from engine.coverage import AdjustedPar
from engine.deal import DealState, Loan
from engine.metrics import hurdle_balance
from engine.settlement import first_quarter_interest

# Amounts below this are floating-point noise, not a missed payment.
NOISE = 1e-6


@dataclass(frozen=True)
class QuarterEvents:
    """What happens to the deal in a quarter. Prices and ratings are updates, by loan id."""

    days: int
    euribor: float
    reinvesting: bool = False
    liquidate: bool = False
    defaults: frozenset[str] = frozenset()
    prepayments: frozenset[str] = frozenset()
    recoveries: Mapping[str, float] = field(default_factory=dict)  # cash received
    prices: Mapping[str, float] = field(default_factory=dict)
    ratings: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Payment:
    source: str
    step: str
    destination: str
    due: float
    amount: float
    rule: str  # key in engine.rules.RULES
    inputs: Mapping[str, float]


@dataclass(frozen=True)
class CoverageResult:
    name: str
    stage: str  # "interest" or "principal": which cash can cure it
    adjusted_par: float
    debt: float
    oc_ratio: float | None  # None when there is no debt left to test
    oc_trigger: float
    interest_available: float
    interest_due: float
    ic_ratio: float | None
    ic_trigger: float | None
    passed: bool
    binding: str | None  # which test sets the cure: "oc" or "ic"
    cure_due: float
    cure_paid: float
    oc_after: float | None


@dataclass(frozen=True)
class QuarterResult:
    quarter: int
    state: DealState
    interest_collected: float
    principal_collected: float
    sale_proceeds: float
    settlement_cost: float  # interest missed while purchases were on their way
    adjusted_par: AdjustedPar
    tests: tuple[CoverageResult, ...]
    payments: tuple[Payment, ...]
    # What happened, in order: ("payment" or "test", position in the tuple above).
    log: tuple[tuple[str, int], ...]

    def to_dict(self) -> dict:
        return asdict(self) | {"adjusted_par": asdict(self.adjusted_par) | {"total": self.adjusted_par.total}}


class _Cash:
    def __init__(self, source: str, amount: float):
        self.source = source
        self.left = amount


def run_quarter(state: DealState, events: QuarterEvents) -> QuarterResult:
    """Return the result of the quarter. The state received is not changed."""
    if state.status != "active":
        raise ValueError(f"The deal has ended: {state.status}")
    return _Quarter(state, events).run()


class _Quarter:
    def __init__(self, state: DealState, events: QuarterEvents):
        self.state, self.events, self.params = state, events, state.params
        self.day = state.day + events.days
        self.year = events.days / 360
        self.rates = [(max(events.euribor, 0.0) + c.margin) * self.year for c in self.params.classes]

        # Working copies.
        self.balances = list(state.balances)
        self.deferred = list(state.deferred)
        self.cured = [0.0] * len(self.balances)
        self.equity_flows = list(state.equity_flows)
        self.payments: list[Payment] = []
        self.tests: list[CoverageResult] = []
        self.log: list[tuple[str, int]] = []

    # ------------------------------------------------------------ loans

    def collect(self) -> None:
        e = self.events
        by_id = {loan.id: loan for loan in self.state.loans}
        performing = {i for i, loan in by_id.items() if not loan.defaulted}
        known = set(e.defaults) | set(e.prepayments) | set(e.recoveries) | set(e.prices) | set(e.ratings)
        if unknown := known - by_id.keys():
            raise ValueError(f"Unknown loans: {sorted(unknown)}")
        if set(e.defaults) & set(e.prepayments):
            raise ValueError("A loan cannot default and prepay in the same quarter")
        if not (set(e.defaults) | set(e.prepayments)) <= performing:
            raise ValueError("Only performing loans can default or prepay")
        if set(e.recoveries) & performing:
            raise ValueError("Only loans that defaulted in an earlier quarter can recover")

        self.interest = self.principal = self.settlement_cost = 0.0
        kept: list[Loan] = []
        for loan in self.state.loans:
            if not loan.defaulted and loan.id not in e.defaults:
                if loan.settlement:
                    new = first_quarter_interest(
                        loan.par, loan.purchase_price, e.euribor, loan.margin, e.days, loan.settlement
                    )
                    self.interest += new.interest + new.compensation
                    self.settlement_cost += new.missed
                else:
                    self.interest += loan.par * (max(e.euribor, 0.0) + loan.margin) * self.year
            if loan.id in e.prepayments:
                self.principal += loan.par
            elif loan.id in e.recoveries:
                self.principal += e.recoveries[loan.id]
            else:
                kept.append(
                    replace(
                        loan,
                        price=e.prices.get(loan.id, loan.price),
                        rating=e.ratings.get(loan.id, loan.rating),
                        defaulted=loan.defaulted or loan.id in e.defaults,
                        settlement=None,
                    )
                )
        self.loans = tuple(kept)
        performing_par = sum(loan.par for loan in self.state.loans if not loan.defaulted)
        self.fee_base = performing_par + self.state.principal_cash

    # ------------------------------------------------------------ payments

    def pay(self, cash: _Cash, step: str, to: str, due: float, rule: str, **inputs: float) -> float:
        amount = min(due, cash.left)
        available = cash.left
        cash.left -= amount
        self.log.append(("payment", len(self.payments)))
        self.payments.append(
            Payment(cash.source, step, to, due, amount, rule, {**inputs, "cash_available": available})
        )
        return amount

    def repay(self, cash: _Cash, amount: float, step: str, rule: str, **inputs: float) -> float:
        """Repay the notes in order, deferred interest before principal within each class."""
        left = min(amount, cash.left)
        total = 0.0
        for i, note in enumerate(self.params.classes):
            owed = self.balances[i] + self.deferred[i]
            part = min(left, owed)
            if owed <= 0 or part <= 0:
                continue
            self.pay(cash, step.format(note.name), note.name, part, rule, **inputs, owed=owed)
            from_deferred = min(part, self.deferred[i])
            self.deferred[i] -= from_deferred
            self.balances[i] = max(0.0, self.balances[i] - (part - from_deferred))
            self.cured[i] += part
            left -= part
            total += part
        return total

    def pay_equity(self, cash: _Cash) -> None:
        """All to the equity up to the hurdle, then shared with the manager."""
        if cash.left <= 0:
            self.pay(cash, "equity", "equity", 0.0, "equity")
            return
        hurdle = hurdle_balance(self.equity_flows, self.day, self.params.incentive_hurdle)
        above = max(0.0, cash.left - hurdle)
        fee = self.params.incentive_share * above
        if fee > 0:
            self.pay(
                cash, "incentive_fee", "manager_incentive", fee, "incentive_fee",
                amount_to_hurdle=hurdle, amount_above_hurdle=above, share=self.params.incentive_share,
            )
        paid = self.pay(cash, "equity", "equity", cash.left, "equity", amount_to_hurdle=hurdle, incentive_fee=fee)
        self.equity_flows.append((self.day, paid))

    # ------------------------------------------------------------ tests

    def run_test(self, last: int, first: int, cash: _Cash) -> None:
        """Test classes 0..last and, if they fail, repay the notes from `cash`."""
        note = self.params.classes[last]
        name = "/".join(c.name for c in self.params.classes[first : last + 1])
        from_interest = cash.source == "interest"
        n = self.n
        debt = sum(self.balances[: last + 1]) + sum(self.deferred[: last + 1])
        # Interest due as if the cures already paid had been made before the quarter.
        claims = [
            (max(0.0, self.state.balances[i] + self.state.deferred[i] - self.cured[i]), self.rates[i])
            for i in range(last + 1)
        ]
        due = sum(balance * rate for balance, rate in claims)

        oc_need = ic_need = 0.0
        if not coverage.passes(n, debt, note.oc_trigger):
            cure = coverage.oc_cure_from_interest if from_interest else coverage.oc_cure_from_principal
            oc_need = cure(n, debt, note.oc_trigger)
        if note.ic_trigger is not None and not coverage.passes(self.ic_available, due, note.ic_trigger):
            ic_need = coverage.ic_cure(self.ic_available, note.ic_trigger, claims)
        need = max(oc_need, ic_need)

        # Logged before the cash it redirects.
        self.log.append(("test", len(self.tests)))
        paid = 0.0
        if need > 0:
            paid = self.repay(
                cash, min(need, debt), f"cure:{name}", "cure_from_interest" if from_interest else "cure_from_principal",
                adjusted_par=n, debt=debt, oc_trigger=note.oc_trigger, oc_cure=oc_need, ic_cure=ic_need,
            )
        if not from_interest:
            self.n -= paid
        self.tests.append(
            CoverageResult(
                name=name,
                stage=cash.source,
                adjusted_par=n,
                debt=debt,
                oc_ratio=n / debt if debt > 0 else None,
                oc_trigger=note.oc_trigger,
                interest_available=self.ic_available,
                interest_due=due,
                ic_ratio=self.ic_available / due if note.ic_trigger is not None and due > 0 else None,
                ic_trigger=note.ic_trigger,
                passed=need <= 0,
                binding=None if need <= 0 else "oc" if oc_need >= ic_need else "ic",
                cure_due=need,
                cure_paid=paid,
                oc_after=self.n / (debt - paid) if debt - paid > NOISE else None,
            )
        )

    def tested_classes(self):
        """Yield (class index, first class in its test) for each class with a trigger."""
        first = 0
        for i, note in enumerate(self.params.classes):
            if note.oc_trigger is not None:
                yield i, first
                first = i + 1

    # ------------------------------------------------------------ waterfalls

    def interest_waterfall(self) -> None:
        p, cash = self.params, _Cash("interest", self.interest)
        self.unpaid: list[tuple[str, str, float]] = []  # senior amounts interest could not cover

        def senior(step: str, to: str, due: float, rule: str, **inputs: float) -> None:
            missing = due - self.pay(cash, step, to, due, rule, **inputs)
            if missing > 0:
                self.unpaid.append((step, to, missing))

        expenses = self.fee_base * p.expense_rate * self.year
        senior_fee = self.fee_base * p.senior_fee_rate * self.year
        senior("expenses", "service_providers", expenses, "expenses",
               fee_base=self.fee_base, annual_rate=p.expense_rate, days=self.events.days)
        senior("senior_fee", "manager_senior", senior_fee, "senior_fee",
               fee_base=self.fee_base, annual_rate=p.senior_fee_rate, days=self.events.days)
        self.ic_available = self.interest - expenses - senior_fee

        tested = dict(self.tested_classes())
        for i, note in enumerate(p.classes):
            owed = self.state.balances[i] + self.state.deferred[i]
            due = owed * self.rates[i]
            inputs = dict(owed=owed, euribor=self.events.euribor, margin=note.margin, days=self.events.days)
            if note.deferrable:
                self.deferred[i] += due - self.pay(cash, f"interest:{note.name}", note.name, due, "interest", **inputs)
            else:
                senior(f"interest:{note.name}", note.name, due, "interest", **inputs)
            if i in tested:
                self.run_test(i, tested[i], cash)
            if self.deferred[i] > 0:
                self.deferred[i] -= self.pay(
                    cash, f"deferred:{note.name}", note.name, self.deferred[i], "deferred_interest",
                    deferred=self.deferred[i],
                )

        self.reinvestment_test(cash)

        new_fee = self.fee_base * p.sub_fee_rate * self.year
        due = new_fee + self.state.sub_fee_arrears
        self.arrears = due - self.pay(
            cash, "sub_fee", "manager_sub", due, "sub_fee",
            fee_base=self.fee_base, annual_rate=p.sub_fee_rate, days=self.events.days, unpaid_fees=self.state.sub_fee_arrears,
        )
        self.pay_equity(cash)

    def reinvestment_test(self, cash: _Cash) -> None:
        self.reinvested = 0.0
        if not self.events.reinvesting:
            return
        n, debt, trigger = self.n, sum(self.balances) + sum(self.deferred), self.params.reinvestment_trigger
        passed = coverage.passes(n, debt, trigger)
        need = 0.0 if passed else coverage.reinvestment_need(n, debt, trigger)
        self.log.append(("test", len(self.tests)))
        if need > 0:
            limit = self.params.reinvestment_cap * cash.left
            self.reinvested = self.pay(
                cash, "reinvestment", "principal_cash", min(need, limit), "reinvestment",
                adjusted_par=n, debt=debt, trigger=trigger, need=need, limit=limit,
            )
        self.n += self.reinvested
        self.tests.append(
            CoverageResult(
                name="Reinvestment", stage="interest", adjusted_par=n, debt=debt,
                oc_ratio=n / debt if debt > 0 else None, oc_trigger=trigger,
                interest_available=self.ic_available, interest_due=0.0, ic_ratio=None, ic_trigger=None,
                passed=passed, binding=None, cure_due=need, cure_paid=self.reinvested,
                oc_after=self.n / debt if debt > 0 else None,
            )
        )

    def cover_shortfalls(self, cash: _Cash) -> None:
        still_unpaid = []
        for step, to, due in self.unpaid:
            paid = self.pay(cash, step, to, due, "shortfall", unpaid=due)
            self.n -= paid
            if due - paid > NOISE:
                still_unpaid.append((step, to, due - paid))
        self.unpaid = still_unpaid

    def distribute(self, cash: _Cash) -> None:
        """Repay the notes in order, then unpaid subordinated fees, then the equity."""
        self.repay(cash, cash.left, "principal:{}", "principal")
        if self.arrears > 0:
            self.arrears -= self.pay(cash, "sub_fee", "manager_sub", self.arrears, "sub_fee", unpaid_fees=self.arrears)
        if cash.left > 0:
            self.pay_equity(cash)

    def sell_everything(self) -> float:
        proceeds = sum(loan.par * loan.price for loan in self.loans)
        self.loans = ()
        return proceeds

    # ------------------------------------------------------------ quarter

    def run(self) -> QuarterResult:
        p = self.params
        self.collect()
        par = coverage.adjusted_par(
            self.loans, self.state.principal_cash + self.principal,
            p.expected_recovery, p.ccc_limit, p.discount_threshold,
        )
        self.n = par.total
        self.interest_waterfall()

        cash = _Cash("principal", self.state.principal_cash + self.principal + self.reinvested)
        self.cover_shortfalls(cash)
        sale, status = 0.0, "active"

        if any(step.startswith("interest:") for step, _, _ in self.unpaid):
            # Class A or B missed interest: the portfolio is sold and paid out by seniority.
            status = "event_of_default"
            sale = self.sell_everything()
            cash.source, cash.left = "principal_and_sale", cash.left + sale
            self.settle_default(cash)
        else:
            for i, first in self.tested_classes():
                self.run_test(i, first, cash)
            if self.events.liquidate:
                status = "closed"
                sale = self.sell_everything()
                cash.source, cash.left = "principal_and_sale", cash.left + sale
            if self.events.liquidate or not self.events.reinvesting:
                self.distribute(cash)

        state = replace(
            self.state,
            loans=self.loans,
            balances=tuple(self.balances),
            deferred=tuple(self.deferred),
            principal_cash=cash.left,
            sub_fee_arrears=self.arrears,
            equity_flows=tuple(self.equity_flows),
            day=self.day,
            quarter=self.state.quarter + 1,
            status=status,
        )
        return QuarterResult(
            quarter=state.quarter,
            state=state,
            interest_collected=self.interest,
            principal_collected=self.principal,
            sale_proceeds=sale,
            settlement_cost=self.settlement_cost,
            adjusted_par=par,
            tests=tuple(self.tests),
            payments=tuple(self.payments),
            log=tuple(self.log),
        )

    def settle_default(self, cash: _Cash) -> None:
        """Unpaid expenses and fees, then each class: its missed interest, then its principal."""
        for step, to, due in self.unpaid:
            if not step.startswith("interest:"):
                self.pay(cash, step, to, due, "shortfall", unpaid=due)
        missed = {to: (step, due) for step, to, due in self.unpaid if step.startswith("interest:")}
        for i, note in enumerate(self.params.classes):
            if note.name in missed:
                step, due = missed[note.name]
                self.pay(cash, step, note.name, due, "shortfall", unpaid=due)
            owed = sum(self.balances[: i + 1]) + sum(self.deferred[: i + 1])
            self.repay(cash, owed, "principal:{}", "principal")
        self.distribute(cash)
