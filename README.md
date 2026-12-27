# The Manager's Seat

An interactive simulator of a European CLO. You sit in the manager's chair, make decisions about a loan portfolio and watch every euro flow down the payment waterfall.

**[Open the simulator](https://stucax.github.io/managers-seat/)** · [one decision, two minutes](https://stucax.github.io/managers-seat/#decision=gate) · [a study of slow deliveries](https://stucax.github.io/managers-seat/#study=delays)

**Status:** three ready-made stories play in an animated cascade, with a 90-second guided tour and the calculation behind every value. The engine matches a [hand-built case](tests/golden/README.md) to the cent. You can also play a 12-quarter game: read the news, sell and buy loans, preview the effect and run the quarter. A professional view shows every coverage, concentration and portfolio quality test, with the calculation behind it. The final report compares you with an automatic manager that faced the same events, shows your best and costliest decisions, and gives a link to share the game. Three two-minute decisions show how the same choice ends in 1,000 possible futures. A small study measures what slow loan deliveries cost the owners. A short page explains who invests in CLOs, with sources.

> Educational project. All data is synthetic, and all issuers, managers and banks are fictional. This is not investment advice.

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
