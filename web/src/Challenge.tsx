import { useEffect, useRef, useState } from "react";
import saved from "./challenges.json";
import { Building, type Sign } from "./Town";

// Written by research/challenges.py. Every figure and sentence comes from the engine.
type Band = { side: 0 | 1 | null; text: string; share: number; value: string };
type Choice = { label: string; short: string; gain: string; danger: string };
type Challenge = {
  id: string;
  when: string;
  title: string;
  teaser: string;
  situation: string[];
  choices: Choice[];
  lesson: { name: string; what: string; weigh: string[] };
  result: {
    headline: string[];
    average: string;
    luck: string;
    bands: Band[];
    table: { name: string; values: string[] }[];
  };
};

const CHALLENGES = saved.challenges as Challenge[];
const PREFIX = "#decision=";

type Look = { sector: string; risk: number; sign?: Sign; chosen?: "sell" | "buy" };
// What each choice looks like in the town.
const LOOKS: Record<string, [Look, Look]> = {
  gate: [
    { sector: "Logistics", risk: 5, sign: "storm", chosen: "sell" },
    { sector: "Logistics", risk: 5, sign: "storm" },
  ],
  cheap: [{ sector: "Retail", risk: 5 }, { sector: "Healthcare", risk: 2 }],
  wait: [{ sector: "Food", risk: 4 }, { sector: "Logistics", risk: 4 }],
};

function Scene({ look }: { look: Look }) {
  return (
    <svg viewBox="-24 -44 48 68" className="iso portrait" aria-hidden="true">
      <Building {...look} person />
    </svg>
  );
}

/** The decision named in the address, if there is one. */
export function challengeInHash(hash: string): string | null {
  const id = hash.startsWith(PREFIX) ? hash.slice(PREFIX.length) : null;
  return CHALLENGES.some((c) => c.id === id) ? id : null;
}

function rememberChallenge(id: string | null) {
  history.replaceState(null, "", id ? PREFIX + id : location.pathname + location.search);
}

/** The way in, on the first screen of the game. */
export function ChallengeList({ onOpen, onStudy }: { onOpen: (id: string) => void; onStudy: () => void }) {
  return (
    <section className="short" aria-label="Three short decisions">
      <h3>Only two minutes? Take one decision</h3>
      <div className="cards">
        {CHALLENGES.map((c) => (
          <button key={c.id} type="button" className="card" onClick={() => onOpen(c.id)}>
            <Scene look={LOOKS[c.id]![0]} />
            <strong>{c.title}</strong>
          </button>
        ))}
      </div>
      <p>
        <button type="button" className="link" onClick={onStudy}>
          Study: what does it cost to wait for a loan?
        </button>
      </p>
    </section>
  );
}

type Props = { id: string; onOpen: (id: string) => void; onStudy: () => void; onLeave: () => void };

export function ChallengePage({ id, onOpen, onStudy, onLeave }: Props) {
  const index = CHALLENGES.findIndex((c) => c.id === id);
  const c = CHALLENGES[index]!;
  const next = CHALLENGES[index + 1];
  const [chosen, setChosen] = useState<number | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const outcome = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    rememberChallenge(id);
    scrollTo({ top: 0 });
    title.current?.focus({ preventScroll: true });
    return () => rememberChallenge(null);
  }, [id]);

  useEffect(() => {
    if (chosen === null) return;
    outcome.current?.focus({ preventScroll: true });
    outcome.current?.scrollIntoView({ block: "start" });
  }, [chosen]);

  return (
    <main className="challenge">
      <header>
        <p className="when">
          Decision {index + 1} of {CHALLENGES.length} · {c.when}
        </p>
        <h2 ref={title} tabIndex={-1}>
          {c.title}
        </h2>
        {c.situation.map((line) => (
          <p key={line}>{line}</p>
        ))}
      </header>

      <section aria-label="Your choice">
        <h3>{chosen === null ? "What do you do?" : "You had two choices"}</h3>
        <div className="moments">
          {c.choices.map((choice, i) => (
            <article key={choice.label} className={chosen === i ? "option chosen" : "option"}>
              <Scene look={LOOKS[id]![i]!} />
              <h4>{choice.label}</h4>
              <ul className="facts">
                <li className="good">{choice.gain}</li>
                <li className="bad">{choice.danger}</li>
              </ul>
              {chosen === null ? (
                <button type="button" className="primary" onClick={() => setChosen(i)}>
                  Choose this
                </button>
              ) : (
                chosen === i && <p className="yours">Your choice</p>
              )}
            </article>
          ))}
        </div>
      </section>

      {chosen !== null && (
        <>
          <section aria-label="What could have happened">
            <h3 ref={outcome} tabIndex={-1}>
              What could have happened
            </h3>
            <p className="lead">{c.result.headline.join(" ")}</p>
            <p>{c.result.average}</p>
            <Futures bands={c.result.bands} choices={c.choices} chosen={chosen} />
            <details>
              <summary>Compare the two choices in numbers</summary>
            <table>
              <thead>
                <tr>
                  <td />
                  {c.choices.map((choice) => (
                    <th key={choice.short} scope="col">
                      {choice.short}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {c.result.table.map((row) => (
                  <tr key={row.name}>
                    <th scope="row">{row.name}</th>
                    {row.values.map((value, i) => (
                      <td key={i}>{value}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            </details>
          </section>

          <section aria-label="The lesson">
            <h3>The lesson: {c.lesson.name.toLowerCase()}</h3>
            <p>{c.lesson.what}</p>
            <details>
              <summary>What a manager would weigh</summary>
              <ul className="points">
                {c.lesson.weigh.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
            </details>
            <details>
              <summary>How the {saved.futures} futures were made</summary>
              <p>
                All start from this moment, and the luck is drawn again from the next quarter on. Both choices face the same
                futures, and the automatic manager plays the rest. It is this game's own model, with synthetic data.
              </p>
            </details>
          </section>
        </>
      )}

      <div className="controls">
        {chosen !== null && next && (
          <button type="button" className="primary" onClick={() => onOpen(next.id)}>
            Next decision
          </button>
        )}
        {chosen !== null && id === "wait" && (
          <button type="button" onClick={onStudy}>
            See what waiting costs
          </button>
        )}
        <button type="button" className={chosen !== null && !next ? "primary" : undefined} onClick={onLeave}>
          {chosen !== null ? "Play the whole game" : "Back to the game"}
        </button>
      </div>
    </main>
  );
}

/** One bar for each size of difference, from one choice winning by a lot to the other. */
function Futures({ bands, choices, chosen }: { bands: Band[]; choices: Choice[]; chosen: number }) {
  const largest = Math.max(...bands.map((b) => b.share));
  const sides = [0, null, 1] as const;
  return (
    <figure className="futures">
      <figcaption>
        <strong>How much more did the owners receive?</strong> Bars count futures in every 100.
      </figcaption>
      {sides.map((side) => (
        <div key={String(side)} role="group" aria-label={side === null ? "Level" : `${choices[side]!.short} did better`}>
          {side !== null && (
            <p className={`side s${side}`}>
              {choices[side]!.short} did better{side === chosen && " (your choice)"}
            </p>
          )}
          <ul>
            {bands
              .filter((b) => b.side === side)
              .map((b) => (
                <li key={b.text}>
                  <span className="range">{b.text}</span>
                  <span className="track">
                    <span className={`fill s${side}`} style={{ width: `${(b.share / largest) * 100}%` }} />
                    <span className="count">{b.value}</span>
                  </span>
                </li>
              ))}
          </ul>
        </div>
      ))}
    </figure>
  );
}
