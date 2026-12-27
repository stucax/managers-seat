// Checks that native Python and Pyodide return exactly the same draws.
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { loadPyodide } from "pyodide";

const SEEDS = Array.from({ length: 200 }, (_, i) => i * 7919);
const root = fileURLToPath(new URL("../../", import.meta.url));
const cache = fileURLToPath(new URL("../.pyodide-cache/", import.meta.url));

const setup = "import json; from engine import engine_info";
const call = `json.dumps([engine_info(seed) for seed in ${JSON.stringify(SEEDS)}])`;

const native = JSON.parse(
  execFileSync("uv", ["run", "python", "-c", `${setup}\nprint(${call})`], {
    cwd: root,
    encoding: "utf8",
  }),
);

mkdirSync(cache, { recursive: true });
const py = await loadPyodide({ packageCacheDir: cache });
await py.loadPackage("numpy");
py.FS.mkdirTree("/app");
py.mountNodeFS("/app", root);
py.runPython('import sys; sys.path.insert(0, "/app")');
const browser = JSON.parse(py.runPython(`${setup}\n${call}`));

let failures = 0;
SEEDS.forEach((seed, i) => {
  // JSON keeps the full precision of a double, so this is an exact comparison.
  if (JSON.stringify(native[i].sample) !== JSON.stringify(browser[i].sample)) {
    failures += 1;
    console.error(`seed ${seed} differs`, native[i].sample, browser[i].sample);
  }
});
if (native[0].numpy !== browser[0].numpy) {
  failures += 1;
  console.error(`numpy differs: ${native[0].numpy} vs ${browser[0].numpy}`);
}

console.log(
  `native Python ${native[0].python}, Pyodide Python ${browser[0].python}, numpy ${browser[0].numpy}`,
);
console.log(failures ? `FAILED: ${failures}` : `OK: ${SEEDS.length} seeds identical`);
process.exit(failures ? 1 : 0);
