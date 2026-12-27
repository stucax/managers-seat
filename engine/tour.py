"""The guided tour: twelve moments of one story, in about 90 seconds."""


def tour(story: dict) -> list[dict]:
    """`story` is the view of the "recovery" story. Every value quoted comes from its frames."""
    steps = []

    def show(quarter: int, text: str, **wanted) -> None:
        frames = story["quarters"][quarter - 1]["frames"]
        frame = next(i for i, f in enumerate(frames) if all(f[k] == v for k, v in wanted.items()))
        f = frames[frame]
        values = {"cash": f["cash_text"], "paid": f["amount_text"]}
        if f["kind"] == "test":
            values["per_100"] = f["gates"][f["focus"]]["per_100"]
        text = text.format(**values)
        steps.append(
            {
                "story": story["id"], "quarter": quarter - 1, "frame": frame, "text": text,
                "seconds": round(2.0 + len(text) * 0.058, 1),
            }
        )

    show(1, "A CLO is a company that borrows from investors and lends that money to other companies. "
            "This one has made 80 loans.", kind="collect", stage="interest")
    show(1, "Every three months the borrowers pay interest: {cash} this time. Yellow is money. Watch who gets it.",
         kind="collect", stage="interest")
    show(1, "Class A is first in the queue. It takes the least risk, so it earns the lowest rate.", focus="A")
    show(1, "This gate is a safety check. It stays open while there are clearly more loans than debt.", focus="A/B")
    show(1, "Class E is the last of the lenders. It takes the most risk, so it earns the highest rate.",
         focus="E", kind="payment")
    show(1, "The owners come last of all. They keep what is left: {paid}.", focus="equity")
    show(3, "Six months later, 5 borrowers stop paying: the ones crossed out at the top. "
            "Less money comes in, and their loans lose value.",
         kind="collect", stage="interest")
    show(4, "Then 2 more stop paying. There are only {per_100} of loans for every €100 of debt. "
            "That is below the safe minimum, so the gate closes.", focus="E", kind="test")
    show(4, "The money turns round. {paid} goes back up and repays Class A, to make the deal safer.",
         diverted=True)
    show(4, "The owners get nothing. They lose first, and that protects everyone above them.", focus="equity")
    show(7, "Later, some of the lost money is recovered. The gates open and the owners are paid again.",
         focus="equity")
    show(12, "That is a CLO: one group of loans, shared by people who accept different risks. Now explore on your own.",
         kind="collect", stage="principal")
    return steps