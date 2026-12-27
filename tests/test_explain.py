"""The explanations shown to the user must be true: their arithmetic is recalculated here."""

import re

import pytest

from engine.view import app_data

DATA = app_data()
STORIES = {s["id"]: s for s in DATA["stories"]}
FRAMES = [
    (story["id"], q["quarter"], f)
    for story in DATA["stories"]
    for q in story["quarters"]
    for f in q["frames"]
]


def number(text):
    """Work out an expression such as '€1,000.00 × (2.00% + 1.30%) × 91 / 360'."""
    text = re.sub(r"([\d.]+)%", r"(\1*0.01)", text.replace("€", "").replace(",", ""))
    text = text.replace("×", "*").replace("−", "-")
    assert re.fullmatch(r"[\d.()+\-*/ ]+", text), text
    return eval(text)  # noqa: S307 - only digits and operators, checked above


def equations():
    for story, quarter, f in FRAMES:
        for line in (f["detail"] or {}).get("worked", []):
            if " = " in line:
                left, right = line.split(": ", 1)[-1].split(" = ")
                yield story, quarter, line, left, right


def test_every_worked_formula_gives_the_result_shown():
    checked = 0
    for story, quarter, line, left, right in equations():
        tolerance = 0.0001 if right.endswith("%") else 200  # rates are shown rounded
        assert number(left) == pytest.approx(number(right), abs=tolerance, rel=2e-5), (story, quarter, line)
        checked += 1
    assert checked > 500  # guards against checking nothing


def test_every_frame_that_moves_cash_or_tests_has_an_explanation():
    for story, quarter, f in FRAMES:
        if f["kind"] == "kept":
            continue
        d = f["detail"]
        assert d["title"] and d["plain"] and d["formula"] and d["worked"] and d["inputs"], (story, quarter, f["text"])


def test_every_filled_level_and_used_gate_points_to_its_explanation():
    for story in DATA["stories"]:
        for q in story["quarters"]:
            for f in q["frames"]:
                for box in f["levels"].values():
                    if box["paid"] or box["redirected"]:
                        assert box["why"]
                    assert all(q["frames"][i]["detail"] for i in box["why"])
                for gate in f["gates"].values():
                    assert bool(gate["why"]) == (gate["state"] != "waiting")


def test_the_comparison_table_has_the_same_rows_in_every_quarter():
    for story in DATA["stories"]:
        labels = [[row["label"] for row in q["table"]] for q in story["quarters"]]
        assert labels[0] and all(x == labels[0] for x in labels)


def test_the_comparison_shows_the_owners_losing_their_income():
    rows = lambda n: {r["label"]: r["text"] for r in STORIES["recovery"]["quarters"][n - 1]["table"]}
    assert rows(1)["Paid to the owners"] == "€1.77m"
    assert rows(4)["Paid to the owners"] == "€0"


JARGON = re.compile(r"\b(OC|IC|par|principal|tranche|cure|amorti\w+|reinvest\w*|ratio|trigger|default\w*)\b", re.I)


def test_sentences_use_everyday_words():
    texts = [f["text"] for _, _, f in FRAMES] + [step["text"] for step in DATA["tour"]]
    texts += [line for s in DATA["stories"] for q in s["quarters"] for line in q["summary"]]
    texts += [s["plain"] for s in DATA["stories"]]
    assert [t for t in texts if JARGON.search(t)] == []


def test_every_level_says_its_role_in_a_few_words():
    for level in STORIES["calm"]["levels"]:
        assert 0 < len(level["role"]) <= 22  # it has to fit in the drawing


# ---------------------------------------------------------------- tour


def test_tour_takes_about_90_seconds():
    assert 75 <= sum(step["seconds"] for step in DATA["tour"]) <= 95


def test_tour_shows_a_normal_quarter_a_default_a_failed_test_and_redirected_cash():
    seen = []
    for step in DATA["tour"]:
        f = STORIES[step["story"]]["quarters"][step["quarter"]]["frames"][step["frame"]]
        gate = f["gates"].get(f["focus"], {}).get("state") if f["kind"] == "test" else None
        seen.append("redirected" if f["diverted"] else gate or f["kind"])
        assert step["text"].endswith(".")
    assert seen.index("open") < seen.index("closed") < seen.index("redirected")
    assert "stop paying" in " ".join(step["text"] for step in DATA["tour"])
