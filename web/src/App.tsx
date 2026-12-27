import { useEffect, useState } from "react";
import { Cascade } from "./Cascade";
import type { AppData, EngineReply } from "./protocol";

function useEngine(): EngineReply | null {
  const [reply, setReply] = useState<EngineReply | null>(null);
  useEffect(() => {
    const worker = new Worker(new URL("./engine.worker.ts", import.meta.url), { type: "module" });
    worker.onmessage = (event: MessageEvent<EngineReply>) => setReply(event.data);
    worker.onerror = (event) =>
      setReply({ ok: false, error: event.message || "The worker failed to load." });
    return () => worker.terminate();
  }, []);
  return reply;
}

export function App() {
  const reply = useEngine();
  return (
    <>
      <main className="layout">
      <header className="masthead">
        <h1>The Manager's Seat</h1>
        <p>
          A CLO borrows from investors, lends to companies, and shares out what the companies pay.
          Follow the money.
        </p>
      </header>
      {reply === null && (
        <p className="status" role="status">
          Starting the engine in your browser. The first visit can take a few seconds.
        </p>
      )}
      {reply?.ok === false && (
        <p className="status" role="alert">
          The engine could not start. Check your connection and reload the page. ({reply.error})
        </p>
      )}
      {reply?.ok && <Player data={reply.data} />}
      </main>
      <footer>
        Educational project with synthetic data and fictional names. Not investment advice.
      </footer>
    </>
  );
}

// Long enough to read the sentence.
const readingTime = (text: string, fast: boolean) => (900 + text.length * 30) / (fast ? 3 : 1);

function Player({ data }: { data: AppData }) {
  const [storyId, setStoryId] = useState(data.stories[0]!.id);
  const [quarterIndex, setQuarter] = useState(0);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [fast, setFast] = useState(false);

  const story = data.stories.find((s) => s.id === storyId)!;
  const quarter = story.quarters[quarterIndex]!;
  const frame = quarter.frames[index]!;
  const ended = index === quarter.frames.length - 1;
  const lastQuarter = quarterIndex === story.quarters.length - 1;

  useEffect(() => {
    if (!playing) return;
    if (ended) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setIndex(index + 1), readingTime(frame.text, fast));
    return () => clearTimeout(timer);
  }, [playing, ended, index, frame, fast]);

  function go(q: number, play = false) {
    setQuarter(q);
    setIndex(0);
    setPlaying(play);
  }

  function step(by: number) {
    setPlaying(false);
    setIndex(Math.min(quarter.frames.length - 1, Math.max(0, index + by)));
  }

  return (
    <>
      <fieldset className="stories">
        <legend>Choose a story</legend>
        {data.stories.map((s) => (
          <label key={s.id}>
            <input
              type="radio"
              name="story"
              checked={s.id === storyId}
              onChange={() => {
                setStoryId(s.id);
                go(0);
              }}
            />
            <span>
              <strong>{s.title}</strong>
              {s.plain}
            </span>
          </label>
        ))}
      </fieldset>

      <section className="now" aria-label="What is happening">
        <p className="when">
          Quarter {quarter.quarter} of {story.quarters.length} · {quarter.period} ·{" "}
          {frame.stage === "interest" ? "Interest" : "Loan principal"}
        </p>
        <p className="sentence" aria-live={playing ? "off" : "polite"}>
          {frame.text}
        </p>

        <div className="controls">
          <button type="button" onClick={() => step(-1)} disabled={index === 0}>
            Back
          </button>
          {ended ? (
            <button type="button" className="primary" onClick={() => (lastQuarter ? go(0) : go(quarterIndex + 1, true))}>
              {lastQuarter ? "Start again" : "Next quarter"}
            </button>
          ) : (
            <button type="button" className="primary" onClick={() => setPlaying(!playing)}>
              {playing ? "Pause" : "Play"}
            </button>
          )}
          <button type="button" onClick={() => step(1)} disabled={ended}>
            Forward
          </button>
          <button type="button" aria-pressed={fast} aria-label="Three times faster" onClick={() => setFast(!fast)}>
            3×
          </button>
        </div>

      </section>

      <section className="after" aria-label="This quarter and the others">
        <div className="summary" data-shown={ended}>
          <h2>This quarter</h2>
          {ended ? (
            quarter.summary.map((line) => <p key={line}>{line}</p>)
          ) : (
            <p>The summary appears once the cash has been paid out.</p>
          )}
        </div>

        <nav aria-label="Quarters" className="quarters">
          {story.quarters.map((q, i) => (
            <button
              key={q.quarter}
              type="button"
              aria-current={i === quarterIndex ? "step" : undefined}
              aria-label={`Quarter ${q.quarter}${q.failed ? ", a test fails" : ""}`}
              className={q.failed ? "failed" : undefined}
              onClick={() => go(i)}
            >
              {q.quarter}
            </button>
          ))}
        </nav>
        <p className="key">A striped quarter is one where a test fails.</p>
      </section>

      <Cascade levels={story.levels} frames={quarter.frames} index={index} />
    </>
  );
}
