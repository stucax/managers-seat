import { createContext, useContext, useEffect, useRef, type ReactNode } from "react";
import { GLOSSARY, TERM_IN_LABEL, type TermId } from "./glossary";
import type { Frame, Level, Quarter } from "./protocol";

/** The checks in the order the cash meets them. */
const CHECKS = ["A/B", "C", "D", "E"];

export function gateName(id: string, detailed: boolean): string {
  if (id === "Reinvestment") return "Early warning";
  return detailed ? `Test ${id}` : `Safety check ${CHECKS.indexOf(id) + 1}`;
}

export type Topic =
  | { kind: "term"; id: TermId }
  | { kind: "level" | "gate"; id: string }
  | { kind: "inflow" };

type Help = { marks: boolean; open: (topic: Topic) => void };
export const HelpContext = createContext<Help>({ marks: true, open: () => {} });

export function HelpMark({ term }: { term: TermId }) {
  const help = useContext(HelpContext);
  if (!help.marks) return null;
  return (
    <button
      type="button"
      className="mark-button"
      aria-label={`What does "${GLOSSARY[term].name}" mean?`}
      onClick={(event) => {
        event.currentTarget.focus(); // Safari does not focus buttons on click
        help.open({ kind: "term", id: term });
      }}
    >
      ?
    </button>
  );
}

type Props = {
  topic: Topic;
  back: Topic | null;
  onBack: () => void;
  onClose: () => void;
  frame: Frame;
  quarter: Quarter;
  levels: Level[];
  detailed: boolean;
};

export function ExplainPanel({ topic, back, onBack, onClose, frame, quarter, levels, detailed }: Props) {
  const heading = useRef<HTMLHeadingElement>(null);
  const key = topic.kind === "inflow" ? "inflow" : `${topic.kind}:${topic.id}`;
  useEffect(() => heading.current?.focus({ preventScroll: true }), [key]);

  return (
    <aside
      className="panel"
      aria-label="Explanation"
      onKeyDown={(event) => event.key === "Escape" && onClose()}
    >
      <div className="panel-bar">
        <h2 ref={heading} tabIndex={-1}>
          {titleOf(topic, levels, detailed)}
        </h2>
        {back && (
          <button type="button" onClick={onBack}>
            Back
          </button>
        )}
        <button type="button" onClick={onClose}>
          Close
        </button>
      </div>
      {topic.kind === "term" ? (
        <Definition id={topic.id} />
      ) : (
        <Why topic={topic} frame={frame} quarter={quarter} levels={levels} />
      )}
    </aside>
  );
}

/** A term on its own, with what it means in the game today. */
export function TermPanel({ term, today, onClose }: { term: TermId; today?: string; onClose: () => void }) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus({ preventScroll: true }), [term]);
  return (
    <aside className="panel term" aria-label="Explanation" onKeyDown={(event) => event.key === "Escape" && onClose()}>
      <div className="panel-bar">
        <h2 ref={heading} tabIndex={-1}>
          {GLOSSARY[term].name}
        </h2>
        <button type="button" onClick={onClose}>
          Close
        </button>
      </div>
      <Definition id={term} />
      {today && (
        <p className="today">
          <strong>In this game</strong> {today}
        </p>
      )}
    </aside>
  );
}

function titleOf(topic: Topic, levels: Level[], detailed: boolean): string {
  if (topic.kind === "term") return GLOSSARY[topic.id].name;
  if (topic.kind === "inflow") return "Cash coming in";
  if (topic.kind === "gate") return gateName(topic.id, detailed);
  return levels.find((level) => level.id === topic.id)!.name;
}

function Definition({ id }: { id: TermId }) {
  const term = GLOSSARY[id];
  return (
    <dl className="definition">
      <dt>What it is</dt>
      <dd>{term.what}</dd>
      <dt>Why it matters</dt>
      <dd>{term.why}</dd>
      <dt>For example</dt>
      <dd>{term.example}</dd>
    </dl>
  );
}

function Why({ topic, frame, quarter, levels }: { topic: Topic; frame: Frame; quarter: Quarter; levels: Level[] }) {
  let intro: ReactNode = null;
  let used: number[] = [];
  let empty = "";
  const cash = frame.stage === "interest" ? "interest" : "loan money";
  // Is there more to come in this part of the quarter?
  const more = quarter.frames.slice(quarter.frames.indexOf(frame) + 1).some((f) => f.stage === frame.stage);
  if (topic.kind === "level") {
    used = frame.levels[topic.id]!.why;
    const isClass = topic.id.length === 1;
    intro = (
      <p>
        {levels.find((level) => level.id === topic.id)!.plain}.{" "}
        {isClass && <HelpMark term="class" />}
        {topic.id === "equity" && <HelpMark term="owners" />}
      </p>
    );
    empty = more
      ? `No ${cash} has reached this level yet. Play the quarter, or go forward.`
      : `No ${cash} reached this level this quarter.`;
  } else if (topic.kind === "gate") {
    used = frame.gates[topic.id]!.why;
    empty = more
      ? "This check has not been made yet. Play the quarter, or go forward."
      : `This check was not needed for the ${cash} this quarter.`;
  } else {
    used = [quarter.frames.findIndex((f) => f.stage === frame.stage)];
  }
  const details = used.map((i) => quarter.frames[i]!.detail).filter((d) => d !== null);

  return (
    <>
      {intro}
      {details.length === 0 && <p>{empty}</p>}
      {details.map((detail, i) => (
        <section key={i} className="why">
          <h3>{detail.title}</h3>
          <p>{detail.plain}</p>
          {detail.worked.map((line) => (
            <p key={line} className="worked">
              {line}
            </p>
          ))}
          <details>
            <summary>Formula and values used</summary>
            <p>{detail.formula}</p>
            <table>
              <tbody>
                {detail.inputs.map(({ label, value }) => {
                  const term = TERM_IN_LABEL.find(([pattern]) => pattern.test(label))?.[1];
                  return (
                    <tr key={label}>
                      <th scope="row">
                        {label} {term && <HelpMark term={term} />}
                      </th>
                      <td>{value}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </details>
        </section>
      ))}
    </>
  );
}
