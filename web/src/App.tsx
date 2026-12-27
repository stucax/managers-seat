import { useEffect, useRef, useState } from "react";
import { challengeInHash } from "./Challenge";
import { Compare } from "./Compare";
import { studyInHash } from "./Delays";
import { Drawing } from "./Drawing";
import { ExplainPanel, HelpContext, HelpMark, type Topic } from "./Explain";
import { GLOSSARY, type TermId } from "./glossary";
import { readingTime, useFollowCash, useKeepPartVisible } from "./follow";
import { Game, type Ask } from "./Game";
import { Checker } from "./Checker";
import { Home, type Mode } from "./Home";
import { Investors } from "./Investors";
import { fromHash } from "./link";
import type { AppData, FromWorker, GameReply } from "./protocol";

type Engine = { state: "starting" } | { state: "failed"; error: string } | { state: "ready"; data: AppData; ask: Ask };

function useEngine(): Engine {
  const [engine, setEngine] = useState<Engine>({ state: "starting" });
  useEffect(() => {
    const worker = new Worker(new URL("./engine.worker.ts", import.meta.url), { type: "module" });
    const waiting = new Map<number, (reply: GameReply) => void>();
    let count = 0;
    const ask: Ask = (request) =>
      new Promise((resolve) => {
        waiting.set(++count, resolve);
        worker.postMessage({ id: count, request });
      });
    worker.onmessage = ({ data: message }: MessageEvent<FromWorker>) => {
      if (message.type === "ready") setEngine({ state: "ready", data: message.data, ask });
      else if (message.type === "failed") setEngine({ state: "failed", error: message.error });
      else {
        waiting.get(message.id)?.(message.reply);
        waiting.delete(message.id);
      }
    };
    worker.onerror = (event) =>
      setEngine({ state: "failed", error: event.message || "The worker failed to load." });
    return () => worker.terminate();
  }, []);
  return engine;
}

const NAV: [Mode, string][] = [["learn", "Learn"], ["play", "Play"], ["check", "Check a trade"]];
const CHECK = "#check";

export function App() {
  const engine = useEngine();
  const [mode, setMode] = useState<Mode>(
    fromHash(location.hash) || challengeInHash(location.hash) || studyInHash(location.hash)
      ? "play"
      : location.hash === CHECK ? "check" : "home",
  );

  const [invited, setInvited] = useState(false); // came in by the first door

  // Someone pasted another game in the address bar.
  useEffect(() => {
    const reload = () => location.reload();
    addEventListener("hashchange", reload);
    return () => removeEventListener("hashchange", reload);
  }, []);

  function show(next: Mode, byDoor = false) {
    setInvited(byDoor);
    setMode(next);
    history.replaceState(null, "", next === "check" ? CHECK : location.pathname + location.search);
    scrollTo({ top: 0 });
  }

  return (
    <>
      <header className="masthead">
        <h1>
          <button type="button" onClick={() => show("home")}>
            The Manager's Seat
          </button>
        </h1>
        <nav aria-label="Main" className="modes">
          {NAV.map(([to, name]) => (
            <button
              key={to}
              type="button"
              aria-pressed={mode === to || (to === "learn" && mode === "investors")}
              onClick={() => show(to)}
            >
              {name}
            </button>
          ))}
        </nav>
      </header>
      {mode === "home" ? (
        <Home onOpen={(to) => show(to, true)} />
      ) : mode === "investors" ? (
        <Investors onLearn={() => show("learn")} />
      ) : engine.state === "starting" ? (
        <p className="status" role="status">
          Starting the engine in your browser. The first visit can take a few seconds.
        </p>
      ) : engine.state === "failed" ? (
        <p className="status" role="alert">
          The engine could not start. Check your connection and reload the page. ({engine.error})
        </p>
      ) : mode === "check" ? (
        <Checker ask={engine.ask} />
      ) : mode === "play" ? (
        <Game scenarios={engine.data.scenarios} ask={engine.ask} />
      ) : (
        <Player data={engine.data} invited={invited} onPlay={() => show("play")} onInvestors={() => show("investors")} />
      )}
      <footer>
        Educational project with synthetic data and fictional names. Not investment advice.{" "}
        <a href="https://github.com/stucax/managers-seat" target="_blank" rel="noreferrer">
          Code, assumptions and tests
        </a>
      </footer>
    </>
  );
}

const VISITED = "managers-seat-visited";

function firstVisit(): boolean {
  try {
    return localStorage.getItem(VISITED) === null;
  } catch {
    return true; // storage blocked: offer the tour again
  }
}

type PlayerProps = { data: AppData; invited: boolean; onPlay: () => void; onInvestors: () => void };

function Player({ data, invited, onPlay, onInvestors }: PlayerProps) {
  const [storyId, setStoryId] = useState(data.stories[0]!.id);
  const [quarterIndex, setQuarter] = useState(0);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [fast, setFast] = useState(false);
  const [welcome, setWelcome] = useState(() => invited || firstVisit());
  const [tourStep, setTourStep] = useState<number | null>(null);
  const [detailed, setDetailed] = useState(false);
  const [marks, setMarks] = useState(true);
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

  useFollowCash(playing || tour !== null, [storyId, quarterIndex, index, tourStep]);
  useKeepPartVisible(opener, [topics]);

  function closeTopic() {
    setTopics([]);
    const back = opener.current;
    if (back instanceof HTMLElement || back instanceof SVGElement) back.focus();
  }

  const topic = topics.at(-1);

  return (
    <HelpContext value={{ marks, open: openTopic }}>
      <main className={topic ? "layout explaining" : "layout"}>
        <p className="intro">
          A CLO <HelpMark term="clo" /> borrows from investors and lends to companies.
        </p>

        {welcome ? (
          <section className="now" aria-label="Welcome">
            <p className="sentence">Who gets paid first, and who loses if things go wrong?</p>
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
                <button type="button" className="primary" onClick={onPlay}>
                  Play the game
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
                  {ended ? "Explore" : "Leave"}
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
            !guided && <p className="key">Select anything in the drawing to see how it was worked out.</p>
          )}
        </div>

        <Drawing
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
            {ended ? quarter.summary.map((line) => <p key={line}>{line}</p>) : <p>Shown once the cash is paid out.</p>}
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
            Striped: a safety check fails. <HelpMark term="oc" />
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
            <button type="button" onClick={onInvestors}>
              Who invests?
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
