import { loadPyodide, version } from "pyodide";
import type { EngineReply } from "./protocol";

// The Python sources are bundled as text: there is only one copy of the engine.
const sources = import.meta.glob<string>("../../engine/**/*.py", {
  query: "?raw",
  import: "default",
  eager: true,
});

async function run(): Promise<EngineReply> {
  try {
    const py = await loadPyodide({
      indexURL: `https://cdn.jsdelivr.net/pyodide/v${version}/full/`,
    });
    for (const [path, source] of Object.entries(sources)) {
      const target = `/app/${path.replace("../../", "")}`;
      py.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
      py.FS.writeFile(target, source);
    }
    const json = py.runPython(`
import json, sys
sys.path.insert(0, "/app")
from engine.view import app_data
json.dumps(app_data())
`);
    return { ok: true, data: JSON.parse(json) };
  } catch (error) {
    return { ok: false, error: String(error) };
  }
}

run().then((reply) => self.postMessage(reply));
