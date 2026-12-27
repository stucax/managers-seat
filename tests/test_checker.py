"""The trade checker: reading a portfolio, testing a trade, and agreeing with the game's own tests."""

import json

import pytest

from engine import compliance, policy
from engine.checker import EXAMPLE, example, read_portfolio
from engine.credit import world
from engine.game import TradeError, new_game, step
from engine.play import handle

HEADER = "Company,Par,Margin,Rating,Price,Years left,Sector\n"
SMALL = HEADER + "Alpha,60000000,3.5,B,100,4,Food\nBeta,40000000,4,CCC,80,5,Retail\n"


def settings(**changes) -> dict:
    """One class of 80, so that every ratio is easy to work out by hand."""
    limits = {
        "ccc": "50", "issuer": "100", "sector": "100", "score": "9000", "margin": "1", "life": "9", "companies": "1",
    }
    base = {
        "cash": "0", "euribor": "2", "reinvestment": "", "limits": limits,
        "classes": [{"name": "A", "balance": "80000000", "margin": "1.5", "oc": "120", "ic": "110"}],
    }
    return base | changes


def buy(**changes) -> dict:
    return {
        "company": "Gamma", "sector": "Software", "rating": "B", "par": "10000000", "margin": "4", "price": "100",
        "life": "5", "days": "14",
    } | changes


def check(text=SMALL, sells=(), buys=(), **changes) -> dict:
    reply = handle({
        "kind": "check", "portfolio": text, "settings": settings(**changes), "sells": list(sells), "buys": list(buys),
    })
    assert reply["ok"], reply
    json.dumps(reply)
    return reply["check"]


def row(result: dict, key: str) -> dict:
    return next(r for r in result["rows"] if r["id"] == key)


# ---------------------------------------------------------------- reading


@pytest.mark.parametrize("text", [
    "Company;Par;Margin;Rating;Price;Years left;Sector\nAlpha;5.000.000,00;3,75%;B2;99,5;4,5;Food\n",
    "Borrower\tNominal\tSpread\tRating\tBid\tWAL\tIndustry\nAlpha\t5,000,000\t375\tB\t0.995\t4.5\tFood\n",
    "name,amount,margin,rating,price,life,sector\nAlpha,5000000,0.0375,B,99.5,4.5,Food\n",
])
def test_common_ways_of_writing_a_portfolio_are_read_the_same(text):
    [x] = read_portfolio(text).positions
    assert (x.company, x.loan.par, x.loan.rating, x.sector) == ("Alpha", 5_000_000, "B", "Food")
    assert (x.loan.margin, x.loan.price, x.life) == pytest.approx((0.0375, 0.995, 4.5))


def test_amounts_in_millions_are_noticed_and_said():
    book = read_portfolio(HEADER + "Alpha,5,3.75,B,99,4,Food\nBeta,7.5,4,CCC+,80,5,Retail\n")
    assert [x.loan.par for x in book.positions] == [5_000_000, 7_500_000]
    assert "million" in book.notes[0]


@pytest.mark.parametrize(("text", "words"), [
    ("", "empty"),
    ("Company,Par\nAlpha,5\n", "Margin"),
    (HEADER + "Alpha,abc,3.75,B,99,4,Food\n", "Row 2"),
    (HEADER + "Alpha,500.000,3.75,B,99,4,Food\n", "Row 2"),  # 500 or 500 thousand?
    (HEADER + "Alpha,5000000,3.75,XYZ,99,4,Food\n", "XYZ"),
    (HEADER + "Alpha,-5,3.75,B,99,4,Food\n", "Row 2"),
    (HEADER + "Alpha,nan,3.75,B,99,4,Food\n", "Row 2"),
])
def test_a_portfolio_that_cannot_be_read_says_why(text, words):
    with pytest.raises(TradeError, match=words):
        read_portfolio(text)
    reply = handle({"kind": "check", "portfolio": text, "settings": settings(), "sells": [], "buys": []})
    assert not reply["ok"] and words in reply["error"]


@pytest.mark.parametrize("broken", [{"cash": "x"}, {"classes": []}, {"euribor": None}, {"limits": {}}])
def test_settings_that_cannot_be_read_are_refused_kindly(broken):
    reply = handle({"kind": "check", "portfolio": SMALL, "settings": settings(**broken), "sells": [], "buys": []})
    assert not reply["ok"] and reply["error"]


# ---------------------------------------------------------------- the tests, by hand


def test_a_sale_below_par_burns_par():
    # 100 of loans against 80 of debt is 125%. Selling 40 at 80 leaves 60 + 32 = 92, or 115%.
    result = check(sells=[{"id": "1", "price": "80", "par": ""}])
    assert (row(result, "oc:A")["value"], row(result, "oc:A")["after"]) == ("125.00%", "115.00%")
    assert row(result, "oc:A")["state"] == "bad"
    assert result["verdict"] == "warn"  # sales are always allowed, with a warning
    assert result["cash"]["after"] == "€32.00m"


def test_part_of_a_loan_can_be_sold():
    result = check(sells=[{"id": "1", "price": "80", "par": "10000000"}])
    assert row(result, "oc:A")["after"] == "122.50%"  # 100 − 10 + 8 = 98


def test_a_purchase_needs_cash():
    result = check(buys=[buy()])
    assert result["verdict"] == "no" and "cash" in result["reasons"][0].lower()
    assert check(buys=[buy()], cash="10000000")["verdict"] == "yes"


def test_a_purchase_may_not_break_a_limit():
    # CCC goes from 40 of 110 to 50 of 110: above 40%.
    limits = settings()["limits"] | {"ccc": "40"}
    result = check(buys=[buy(rating="CCC")], cash="10000000", limits=limits)
    assert result["verdict"] == "no"
    assert row(result, "ccc")["after"] == "45.45%"
    assert any("CCC" in reason for reason in result["reasons"])


def test_a_broken_limit_may_stay_broken_if_it_gets_no_worse():
    limits = settings()["limits"] | {"ccc": "20"}
    classes = [settings()["classes"][0] | {"oc": "110"}]  # far enough away: only the CCC limit matters here
    result = check(
        sells=[{"id": "1", "price": "80", "par": "10000000"}], buys=[buy(par="8000000")], limits=limits, classes=classes,
    )
    assert row(result, "ccc")["state"] == "bad" and row(result, "ccc")["verdict"] == "better"
    assert result["verdict"] == "yes"


def test_a_limit_missed_by_a_hair_is_not_shown_as_equal():
    # CCC goes to 40.007 of 100.007, or 40.0042%: written with two decimals it looks like exactly 40%.
    limits = settings()["limits"] | {"ccc": "40"}
    result = check(buys=[buy(rating="CCC", par="7000")], cash="7000", limits=limits)
    assert row(result, "ccc")["after"] == "40.00%" and "just past" in " ".join(result["reasons"])


def test_loans_to_one_company_are_added_up():
    text = HEADER + "Alpha,60,3.5,B,100,4,Food\nalpha ,20,3.5,B,100,4,Food\nBeta,20,4,B,99,5,Retail\n"
    assert row(check(text), "issuer")["value"] == "80.00%"


def test_the_wait_costs_what_the_study_says():
    # 10m at 6% earns 1,666.67 a day. After day 14 only the funding is lost: 10m × 2% / 360 = 555.56 a day.
    result = check(buys=[buy(days="28")], cash="10000000")
    assert result["wait"]["text"] == "€31k"  # 14 × 1,666.67 + 14 × 555.56 = 31,111
    assert [x["days"] for x in result["wait"]["others"]] == ["14", "28", "56"]


# ---------------------------------------------------------------- against the game


@pytest.mark.parametrize("seed", [3, 14, 32])
def test_the_checker_agrees_with_the_game(seed):
    """The same portfolio must give the same tests in both. The game has its own route to them."""
    game = new_game(seed, "recession")
    for _ in range(5):
        game = step(game, policy.decide(game)).game
    deal, w = game.deal, world(seed, "recession")
    lines = [HEADER.strip() + ",Bought at"] + [
        f"{w.issuers[x.id].name},{x.par!r},{x.margin * 100!r},{'D' if x.defaulted else x.rating},{x.price * 100!r},"
        f"{w.life(x.id, deal.quarter)},{x.sector},{x.purchase_price * 100!r}" for x in deal.loans
    ]
    p = deal.params
    given = {
        "cash": repr(deal.principal_cash), "euribor": "2", "reinvestment": "107",
        "classes": [
            {
                "name": c.name, "balance": repr(b + d), "margin": repr(c.margin * 100),
                "oc": repr(c.oc_trigger * 100) if c.oc_trigger else "", "ic": repr(c.ic_trigger * 100) if c.ic_trigger else "",
            } for c, b, d in zip(p.classes, deal.balances, deal.deferred, strict=True)
        ],
        "limits": {
            "ccc": "7.5", "issuer": "2.5", "sector": "15", "score": "200", "margin": "3.6",
            "life": repr(5.5 - deal.quarter / 4), "companies": "60",
        },
    }
    mine = {r["id"]: (r["value"], r["state"]) for r in check("\n".join(lines), **given)["rows"]}
    theirs = {r["id"]: (r["value"], r["state"]) for r in compliance.table(deal, w)}
    assert mine == theirs


# ---------------------------------------------------------------- the example


def test_the_example_shows_a_refused_and_an_accepted_trade():
    shown = example()
    for name, verdict in (("refused", "no"), ("accepted", "yes")):
        reply = handle({"kind": "check", "portfolio": shown["portfolio"], "settings": shown["settings"], **shown[name]})
        assert reply["ok"] and reply["check"]["verdict"] == verdict, reply
    assert EXAMPLE
    assert handle({"kind": "example"}) == {"ok": True, "example": shown}
