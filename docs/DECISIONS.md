# Decisions

Decisions taken in each phase. Unless stated otherwise, Claude proposed them and wrote the reasons, and the author accepted them.

## Phase 0

| Decision | Reason |
|---|---|
| Work outside OneDrive | Syncing can lock or damage the files used by Git and the dependencies. |
| Public repository, published with GitHub Pages | Free GitHub Pages requires it, and the project is meant to be seen. |
| Python 3.14 and numpy 2.4.6 | They match Pyodide 314.0.8, so results are identical on a computer and in the browser. |
| Pyodide loaded from the jsDelivr CDN | The site stays small. The cost is that it depends on that service. |
| Claude builds the hand-built case, not the author | It moves the project forward faster. The cost is a less independent check: a misreading could appear in both the workbook and the engine. |
| Help at every step of the app | Requested by the author, so that someone new to CLOs can follow what is happening. |

## Phase 1

| Decision | Reason |
|---|---|
| The module for coverage tests is `coverage`, not `tests` | `engine/tests` would be easily confused with the automated tests in `tests/`. |
| Amounts are floating-point euros, never rounded | It keeps the engine simple. Results match the workbook to the cent, and Python and Pyodide give identical digits. |
| Each payment stores a rule key, and the wording lives once in `engine/rules.py` | The "Why?" panel and the in-app help use the same text. |
| Quarter events are an input of the engine | Phase 1 can be tested with known events. Phase 3 will generate them at random. |
| The tests were checked with 15 deliberate errors | The first version missed 5 of them, so tests were added until all 15 were caught. |
