import { loadPyodide, version } from "pyodide";
import type { FromWorker, GameRequest } from "./protocol";

// The Python sources are bundled as text: there is only one copy of the engine.
const sources = import.meta.glob<string>("../../engine/**/*.py", {
  query: "?raw",
  import: "default",
  eager: true,
});

const send = (message: FromWorker) => self.postMessage(message);

async function start(): Promise<(request: string) => string> {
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
from engine.play import handle, scenarios
from engine.view import app_data

def answer(request):
    return json.dumps(handle(json.loads(request)))

json.dumps({**app_data(), "scenarios": scenarios()})
`);
  send({ type: "ready", data: JSON.parse(json) });
  return py.globals.get("answer");
}

const engine = start();
engine.catch((error) => send({ type: "failed", error: String(error) }));

self.onmessage = async (event: MessageEvent<{ id: number; request: GameRequest }>) => {
  const { id, request } = event.data;
  try {
    const answer = await engine;
    send({ type: "answer", id, reply: JSON.parse(answer(JSON.stringify(request))) });
  } catch (error) {
    send({ type: "answer", id, reply: { ok: false, error: `The engine stopped: ${error}` } });
  }
};
