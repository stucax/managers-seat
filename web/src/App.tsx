import { useEffect, useState } from "react";
import type { EngineReply, EngineRequest } from "./protocol";

const SEED = 42;

export function App() {
  const [reply, setReply] = useState<EngineReply | null>(null);

  useEffect(() => {
    const worker = new Worker(new URL("./engine.worker.ts", import.meta.url), {
      type: "module",
    });
    worker.onmessage = (event: MessageEvent<EngineReply>) => setReply(event.data);
    worker.onerror = (event) =>
      setReply({ ok: false, error: event.message || "The worker failed to load." });
    worker.postMessage({ seed: SEED } satisfies EngineRequest);
    return () => worker.terminate();
  }, []);

  return (
    <main>
      <h1>The Manager's Seat</h1>
      <p>An interactive simulator of a European CLO. Work in progress.</p>

      <section aria-live="polite">
        <h2>Engine check</h2>
        {reply === null && <p>Loading Python in your browser…</p>}
        {reply?.ok === false && <p role="alert">Engine failed: {reply.error}</p>}
        {reply?.ok && (
          <dl>
            <dt>Status</dt>
            <dd>Python engine running</dd>
            <dt>Engine</dt>
            <dd>{reply.info.engine}</dd>
            <dt>Python</dt>
            <dd>{reply.info.python}</dd>
            <dt>numpy</dt>
            <dd>{reply.info.numpy}</dd>
            <dt>Seed</dt>
            <dd>{reply.info.seed}</dd>
            <dt>Random sample</dt>
            <dd>
              {reply.info.sample.map((value, index) => (
                <div key={index}>{value}</div>
              ))}
            </dd>
          </dl>
        )}
      </section>

      <footer>
        Educational project with synthetic data and fictional names. Not investment advice.
      </footer>
    </main>
  );
}
