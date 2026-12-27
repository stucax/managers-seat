// Checks that native Python and Pyodide return exactly the same results.
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { loadPyodide } from "pyodide";

const root = fileURLToPath(new URL("../../", import.meta.url));
const cache = fileURLToPath(new URL("../.pyodide-cache/", import.meta.url));

const setup = `
import json, platform
from engine.info import engine_info
from engine.examples import hand_case
from engine.metrics import irr
from engine.view import app_data
from engine.credit import SCENARIOS
from engine.game import Buy, Sell, TradeError, new_game, observe, step
from engine.play import handle, scenarios

def played(seed, scenario):
    """A whole game with a sale and a purchase in every quarter that allows them."""
    game, log = new_game(seed, scenario), []
    while game.deal.status == "active":
        view = observe(game)
        actions = [Sell(view.loans[seed % len(view.loans)].id)] + [Buy(o.id) for o in view.offers[:1]]
        try:
            turn = step(game, actions)
        except TradeError:
            turn = step(game, actions[:1])
        game = turn.game
        log.append([repr(view), repr(turn.trades), turn.result.to_dict()])
    return log

def shown(seed, scenario):
    """The same requests the page makes, without trades."""
    asked = {"seed": seed, "scenario": scenario}
    screens = [handle({"kind": "screen", "history": [], **asked})]
    while screens[-1]["screen"]["end"] is None:
        screens.append(handle({"kind": "screen", "history": [[]] * len(screens), **asked}))
    sale = "sell:" + screens[0]["screen"]["loans"][0]["id"]
    ended = handle({"kind": "report", "history": [[sale]] + [[]] * (len(screens) - 2), **asked})
    return [screens, ended, handle({"kind": "draft", "history": [], "actions": [sale], **asked})]

def checked(name):
    """The example of the trade checker, as the page asks for it."""
    shown = handle({"kind": "example"})["example"]
    return [shown, handle({"kind": "check", "portfolio": shown["portfolio"], "settings": shown["settings"], **shown[name]})]
`;
// JSON keeps the full precision of a double, so comparing the text is exact.
const cases = {
  "200 random seeds": "[engine_info(seed)['sample'] for seed in range(0, 200 * 7919, 7919)]",
  "hand-built case, every payment and test": "[r.to_dict() for r in hand_case()]",
  "the three stories, as the app shows them": "app_data()",
  "6 whole games, with trades": "[played(seed, s) for s in SCENARIOS for seed in (1, 2)]",
  "the game screens": "[scenarios(), [shown(3, s) for s in SCENARIOS]]",
  "the trade checker": "[checked('refused'), checked('accepted')]",
  "hand-built case, equity IRR": "irr(hand_case()[-1].state.equity_flows)",
};
const names = Object.keys(cases);
const call = `json.dumps([platform.python_version(), ${Object.values(cases)
  .map((expression) => `json.dumps(${expression})`)
  .join(", ")}])`;

const native = JSON.parse(
  execFileSync("uv", ["run", "python", "-c", `${setup}\nprint(${call})`], {
    cwd: root,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  }),
);

mkdirSync(cache, { recursive: true });
const py = await loadPyodide({ packageCacheDir: cache });
await py.loadPackage("numpy");
py.FS.mkdirTree("/app");
py.mountNodeFS("/app", root);
py.runPython('import sys; sys.path.insert(0, "/app")');
const browser = JSON.parse(py.runPython(`${setup}\n${call}`));

console.log(`native Python ${native[0]}, Pyodide Python ${browser[0]}`);
let failures = 0;
names.forEach((name, i) => {
  const same = native[i + 1] === browser[i + 1];
  if (!same) failures += 1;
  console.log(`${same ? "OK    " : "FAILED"} ${name} (${native[i + 1].length} characters)`);
});
process.exit(failures ? 1 : 0);
