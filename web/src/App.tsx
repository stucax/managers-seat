import { useEffect, useRef, useState } from "react";
import { Cascade } from "./Cascade";
import { Compare } from "./Compare";
import { ExplainPanel, HelpContext, HelpMark, type Topic } from "./Explain";
import { GLOSSARY, type TermId } from "./glossary";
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
      {reply?.ok ? (
        <Player data={reply.data} />
      ) : (
        <main className="layout">
          <Masthead help={false} />
          {reply === null ? (
            <p className="status" role="status">
              Starting the engine in your browser. The first visit can take a few seconds.
            </p>
          ) : (
            <p className="status" role="alert">
              The engine could not start. Check your connection and reload the page. ({reply.error})
            </p>
          )}
        </main>
      )}
      <footer>
        Educational project with synthetic data and fictional names. Not investment advice.
      </footer>
    </>
  );
}

function Masthead({ help }: { help: boolean }) {
  return (
    <header className="masthead">
      <h1>The Manager's Seat</h1>
      <p>
        A CLO {help && <HelpMark term="clo" />} borrows from investors, lends to companies, and
        shares out what the companies pay. Follow the money.
      </p>
    </header>
  );
}

// Long enough to read the sentence.
const readingTime = (text: string) => 900 + text.length * 30;

const VISITED = "managers-seat-visited";

function firstVisit(): boolean {
  try {
    return localStorage.getItem(VISITED) === null;
  } catch {
    return true; // storage blocked: offer the tour again
  }
}

function Player({ data }: { data: AppData }) {
  const [storyId, setStoryId] = useState(data.stories[0]!.id);
  const [quarterIndex, setQuarter] = useState(0);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [fast, setFast] = useState(false);
  const [welcome, setWelcome] = useState(firstVisit);
  const [tourStep, setTourStep] = useState<number | null>(null);
  const [marks, setMarks] = useState(true);
  const [detailed, setDetailed] = useState(false);
  const [topics, setTopics] = useState<Topic[]>([]);
  const opener = useRef<Element | null>(null);

  const story = data.stories.find((s) => s.id === storyId)!;
  const quarter = story.quarters[quarterIndex]!;
  const frame = quarter.frames[index]!;
  const tour = tourStep === null ? null : data.tour[tourStep]!;
  const ended = tour ? tourStep === data.tour.length - 1 : index === quarter.frames.length - 1;
  const lastQuarter = quarterIndex === story.quarters.length - 1;
  const text = tour ? tour.text : frame.text;
  const guided = welcome || tour !== null; // show only the story and the drawing

  useEffect(() => {
    if (!playing) return;
    if (ended) {
      setPlaying(false);
      return;
    }
    const time = tour ? tour.seconds * 1000 : readingTime(text);
    const timer = setTimeout(() => move(1), !tour && fast ? time / 3 : time);
    return () => clearTimeout(timer);
  }, [playing, ended, storyId, quarterIndex, index, tourStep, fast]);

  function move(by: number) {
    if (tourStep !== null) showTour(tourStep + by);
    else setIndex(Math.min(quarter.frames.length - 1, Math.max(0, index + by)));
  }

  function step(by: number) {
    setPlaying(false);
    move(by);
  }

  function showTour(next: number) {
    const target = data.tour[next];
    if (!target) return;
    setTourStep(next);
    setStoryId(target.story);
    setQuarter(target.quarter);
    setIndex(target.frame);
  }

  function dismissWelcome() {
    setWelcome(false);
    try {
      localStorage.setItem(VISITED, "yes");
    } catch {
      // Storage blocked: nothing to remember.
    }
  }

  function startTour() {
    dismissWelcome();
    setTopics([]);
    showTour(0);
    setPlaying(true);
    scrollTo({ top: 0 });
  }

  function go(q: number, play = false) {
    dismissWelcome();
    setTourStep(null);
    setQuarter(q);
    setIndex(0);
    setPlaying(play);
  }

  function openTopic(topic: Topic) {
    setPlaying(false);
    // A help mark inside the panel can be followed and then left again.
    const inside = document.activeElement?.closest(".panel") != null;
    if (!inside) opener.current = document.activeElement;
    setTopics(inside ? [...topics, topic] : [topic]);
  }

  // On a phone the drawing is taller than the screen: follow the cash down it.
  useEffect(() => {
    const now = document.querySelector(".now")!;
    if ((!playing && !tour) || getComputedStyle(now).position !== "sticky") return;
    const part = document.querySelector(".tank.active, .gate.active") ?? document.querySelector(".cascade .part");
    if (!part) return;
    const box = part.getBoundingClientRect();
    const top = now.getBoundingClientRect().height;
    if (box.top > now.getBoundingClientRect().bottom && box.bottom < innerHeight - 24) return;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    scrollBy({ top: box.top + box.height / 2 - (top + innerHeight) / 2, behavior: calm ? "auto" : "smooth" });
  }, [playing, storyId, quarterIndex, index, tourStep]);

  // On a phone the panel is a sheet over the drawing: keep the chosen part above it.
  useEffect(() => {
    const panel = document.querySelector(".panel");
    const part = opener.current;
    if (!panel || !part?.classList.contains("part") || getComputedStyle(panel).position !== "fixed") return;
    const top = document.querySelector(".now")!.getBoundingClientRect().height;
    const middle = (top + panel.getBoundingClientRect().top) / 2;
    const box = part.getBoundingClientRect();
    scrollBy({ top: box.top + box.height / 2 - middle });
  }, [topics]);

  function closeTopic() {
    setTopics([]);
    const back = opener.current;
    if (back instanceof HTMLElement || back instanceof SVGElement) back.focus();
  }

  const topic = topics.at(-1);

  return (
    <HelpContext value={{ marks, open: openTopic }}>
      <main className={topic ? "layout explaining" : "layout"}>
        <Masthead help />

        {welcome ? (
          <section className="now" aria-label="Welcome">
            <p className="when">First time here?</p>
            <p className="sentence">
              Many people lend money together. Who gets paid first, and who loses if things go
              wrong? See it in 90 seconds.
            </p>
            <div className="controls">
              <button type="button" className="primary" onClick={startTour}>
                Start the tour
              </button>
              <button type="button" onClick={dismissWelcome}>
                Skip
              </button>
            </div>
          </section>
        ) : (
          <section className="now" aria-label="What is happening">
            <p className="when">
              {tour ? (
                <>
                  Guided tour, {tourStep! + 1} of {data.tour.length} · Quarter {quarter.quarter}
                </>
              ) : (
                <>
                  Quarter {quarter.quarter} of {story.quarters.length} ·{" "}
                  {detailed && (
                    <>
                      {quarter.period} <HelpMark term={quarter.period as TermId} /> ·{" "}
                    </>
                  )}
                  {frame.stage === "interest" ? "Interest" : "Loan money"}{" "}
                  <HelpMark term={frame.stage} />
                </>
              )}
            </p>
            <p className="sentence" aria-live={playing && !tour ? "off" : "polite"}>
              {text}
            </p>

            <div className="controls">
              <button type="button" disabled={tour ? tourStep === 0 : index === 0} onClick={() => step(-1)}>
                Back
              </button>
              {!ended ? (
                <button type="button" className="primary" onClick={() => setPlaying(!playing)}>
                  {playing ? "Pause" : "Play"}
                </button>
              ) : tour ? (
                <button type="button" className="primary" onClick={() => go(0)}>
                  Explore
                </button>
              ) : (
                <button
                  type="button"
                  className="primary"
                  onClick={() => (lastQuarter ? go(0) : go(quarterIndex + 1, true))}
                >
                  {lastQuarter ? "Start again" : "Next quarter"}
                </button>
              )}
              <button type="button" disabled={ended} onClick={() => step(1)}>
                Forward
              </button>
              {tour ? (
                <button type="button" onClick={() => go(quarterIndex)}>
                  Leave
                </button>
              ) : (
                <button type="button" aria-pressed={fast} aria-label="Three times faster" onClick={() => setFast(!fast)}>
                  3×
                </button>
              )}
            </div>
          </section>
        )}

        <div className="explain">
          {topic ? (
            <ExplainPanel
              topic={topic}
              back={topics.at(-2) ?? null}
              onBack={() => setTopics(topics.slice(0, -1))}
              onClose={closeTopic}
              frame={frame}
              quarter={quarter}
              levels={story.levels}
              detailed={detailed}
            />
          ) : (
            !guided && <p className="key">Select anything in the drawing to see what it is and how it was worked out.</p>
          )}
        </div>

        <Cascade
          levels={story.levels}
          frames={quarter.frames}
          borrowers={quarter.borrowers}
          index={index}
          moving={playing}
          detailed={detailed}
          onSelect={openTopic}
        />

        {!guided && (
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
                aria-label={`Quarter ${q.quarter}${q.failed ? ", a safety check fails" : ""}`}
                className={q.failed ? "failed" : undefined}
                onClick={() => go(i)}
              >
                {q.quarter}
              </button>
            ))}
          </nav>
          <p className="key">
            A striped quarter is one where a safety check fails.{" "}
            <HelpMark term="oc" />
          </p>
          {detailed && <Compare key={story.id} quarters={story.quarters} current={quarterIndex} />}
        </section>
        )}

        {!guided && (
        <section className="stories-area" aria-label="Stories and help">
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
          <div className="extras">
            <button type="button" aria-pressed={detailed} onClick={() => setDetailed(!detailed)}>
              {detailed ? "Hide the details" : "Show the details"}
            </button>
            <button type="button" onClick={startTour}>
              Guided tour
            </button>
            <button type="button" onClick={() => setMarks(!marks)}>
              {marks ? "Hide the ? marks" : "Show the ? marks"}
            </button>
          </div>
          <details className="words">
            <summary>All the words used here</summary>
            <dl>
              {Object.entries(GLOSSARY).map(([id, term]) => (
                <div key={id}>
                  <dt>{term.name}</dt>
                  <dd>{term.what}</dd>
                </div>
              ))}
            </dl>
          </details>
        </section>
        )}
      </main>
    </HelpContext>
  );
}
