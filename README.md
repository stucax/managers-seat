# The Manager's Seat

A trade checker for a European CLO, and a game that shows how one works.

- **[Check a trade](https://stucax.github.io/managers-seat/#check)**: load a loan portfolio (CSV, or pasted from Excel), set the limits, and see every test before and after the trade, with the calculation behind it and the cost of a slow delivery. The portfolio never leaves your computer.
- **Play the manager**: 80 loans, shown as a small town, and 12 quarters of decisions. Every euro then flows down the payment waterfall.
- **See how it works**: a 90-second tour of the waterfall.

**[Open the simulator](https://stucax.github.io/managers-seat/)** · [one decision, two minutes](https://stucax.github.io/managers-seat/#decision=gate) · [a study of slow deliveries](https://stucax.github.io/managers-seat/#study=delays)

**How it is checked:** the engine matches a [hand-built case](tests/golden/README.md) to the cent, a second waterfall written separately from the specification agrees with it in thousands of quarters, and the trade checker must give the same tests as the game for the same portfolio.

> Educational prototype, with simplified rules. Not for real trades. All data is synthetic, and all issuers, managers and banks are fictional. This is not investment advice.

## How it works

One Python engine holds all the financial logic. It runs in the browser through Pyodide, inside a Web Worker, so the site needs no server. The interface only displays what the engine returns.

## Development

You need [uv](https://docs.astral.sh/uv/) and Node.js 26.

```sh
uv sync                 # install Python dependencies
uv run pytest           # test the engine
cd web
npm ci                  # install web dependencies
npm run dev             # run the app locally
npm run parity          # check that Python and Pyodide agree
npm run build           # build the static site
```

Some results are calculated offline. After a change to the engine, refresh them:

```sh
uv run python -m research.challenges   # the three short decisions
uv run python -m research.delays       # the study of slow deliveries
```

Every push to `main` runs the tests and, if they pass, publishes the site to GitHub Pages.

## Documentation

- [SPEC.md](SPEC.md): full specification (in Portuguese)
- [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md): financial simplifications
- [docs/DECISIONS.md](docs/DECISIONS.md): decisions and their reasons
