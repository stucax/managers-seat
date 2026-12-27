import { loadPyodide, version } from "pyodide";
import type { EngineReply, EngineRequest } from "./protocol";

// The Python sources are bundled as text: there is only one copy of the engine.
const sources = import.meta.glob<string>("../../engine/**/*.py", {
  query: "?raw",
  import: "default",
  eager: true,
});

async function start() {
  const py = await loadPyodide({
    indexURL: `https://cdn.jsdelivr.net/pyodide/v${version}/full/`,
  });
  await py.loadPackage("numpy");

  for (const [path, source] of Object.entries(sources)) {
    const target = `/app/${path.replace("../../", "")}`;
    py.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
    py.FS.writeFile(target, source);
  }
  py.runPython(`
import sys
sys.path.insert(0, "/app")
import json
from engine import engine_info
`);
  return py;
}

const ready = start();

function reply(message: EngineReply) {
  self.postMessage(message);
}

self.onmessage = async (event: MessageEvent<EngineRequest>) => {
  try {
    const py = await ready;
    const engineInfo = py.runPython("lambda seed: json.dumps(engine_info(seed))");
    try {
      reply({ ok: true, info: JSON.parse(engineInfo(event.data.seed)) });
    } finally {
      engineInfo.destroy();
    }
  } catch (error) {
    reply({ ok: false, error: String(error) });
  }
};
