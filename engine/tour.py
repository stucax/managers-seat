"""The guided tour: eleven moments of one story, in about 90 seconds."""


def tour(story: dict) -> list[dict]:
    """`story` is the view of the "recovery" story. Every value quoted comes from its frames."""
    steps = []

    def show(quarter: int, text: str, **wanted) -> None:
        frames = story["quarters"][quarter - 1]["frames"]
        frame = next(i for i, f in enumerate(frames) if all(f[k] == v for k, v in wanted.items()))
        f = frames[frame]
        values = {"cash": f["cash_text"], "paid": f["amount_text"]}
        if f["kind"] == "test":
            values |= {"ratio": f["gates"][f["focus"]]["text"], "minimum": f["gates"][f["focus"]]["minimum"][4:]}
        text = text.format(**values)
        steps.append(
            {
                "story": story["id"], "quarter": quarter - 1, "frame": frame, "text": text,
                "seconds": round(2.0 + len(text) * 0.065, 1),
            }
        )

    show(1, "A CLO borrows from investors and uses the money to buy loans to companies. "
            "This one has 80 loans. They pay {cash} of interest this quarter.", kind="collect", stage="interest")
    show(1, "Class A is paid first. It takes the least risk, so it accepts the lowest return.", focus="A")
    show(1, "Then comes a gate. It stays open while the loans are worth clearly more than the debt.", focus="A/B")
    show(1, "Once everyone else is paid, the owners keep what is left: {paid}.", focus="equity")
    show(3, "Six months later, 5 borrowers stop paying. Less interest comes in, and those loans lose value.",
         kind="collect", stage="interest")
    show(3, "An early warning goes off. Part of the owners' money stays in the deal as protection.",
         focus="Reinvestment", kind="payment")
    show(4, "Then 2 more stop paying. The loans are now worth {ratio} of the debt. The minimum is {minimum}, "
            "so the gate closes.", focus="E", kind="test")
    show(4, "The money changes direction. {paid} goes back up and repays Class A, to make the deal safer.",
         diverted=True)
    show(4, "The owners receive nothing. They are the first to lose, and that protects everyone above them.",
         focus="equity")
    show(7, "Later, some money is recovered from the failed loans. The gates open and the owners are paid again: {paid}.",
         focus="equity")
    show(12, "That is a CLO: the same loans, with the risk shared out in layers. Now explore on your own.",
         kind="collect", stage="principal")
    return steps
