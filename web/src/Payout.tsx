import { useEffect, useRef, useState } from "react";
import { Drawing } from "./Drawing";
import { ExplainPanel, HelpContext, HelpMark, type Topic } from "./Explain";
import { readingTime, useFollowCash, useKeepPartVisible } from "./follow";
import type { Level, Quarter } from "./protocol";

type Props = {
  quarter: Quarter;
  quarters: number;
  levels: Level[];
  pro: boolean; // ratios and test names, as professionals use them
  first: boolean; // the first quarter plays slowly enough to read
  next: string;
  onDone: () => void;
};

/** The quarter that was just decided, running down the cascade. */
export function Payout({ quarter, quarters, levels, pro, first, next, onDone }: Props) {
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [topics, setTopics] = useState<Topic[]>([]);
  const opener = useRef<Element | null>(null);
  const last = quarter.frames.length - 1;
  const ended = index === last;
  const frame = quarter.frames[index]!;
  const topic = topics.at(-1);

  useEffect(() => {
    if (!playing) return;
    if (ended) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setIndex(index + 1), readingTime(frame.text) / (first ? 1 : 3));
    return () => clearTimeout(timer);
  }, [playing, ended, index, first, frame]);

  useFollowCash(playing, [index]);
  useKeepPartVisible(opener, [topics]);

  function open(chosen: Topic) {
    setPlaying(false);
    const inside = document.activeElement?.closest(".panel") != null;
    if (!inside) opener.current = document.activeElement;
    setTopics(inside ? [...topics, chosen] : [chosen]);
  }

  function close() {
    setTopics([]);
    const back = opener.current;
    if (back instanceof HTMLElement || back instanceof SVGElement) back.focus();
  }

  return (
    <HelpContext value={{ marks: true, open }}>
      <main className={topic ? "layout explaining" : "layout"}>
        <section className="now" aria-label="What is happening">
          <p className="when">
            Quarter {quarter.quarter} of {quarters} · {frame.stage === "interest" ? "Interest" : "Loan money"}{" "}
            <HelpMark term={frame.stage} />
          </p>
          <p className="sentence" aria-live={playing ? "off" : "polite"}>
            {frame.text}
          </p>
          <div className="controls">
            {ended ? (
              <button type="button" className="primary" onClick={onDone}>
                {next}
              </button>
            ) : (
              <>
                <button type="button" className="primary" onClick={() => setPlaying(!playing)}>
                  {playing ? "Pause" : "Play"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setIndex(last);
                  }}
                >
                  Skip to the end
                </button>
              </>
            )}
          </div>
        </section>
        <div className="explain">
          {topic ? (
            <ExplainPanel
              topic={topic}
              back={topics.at(-2) ?? null}
              onBack={() => setTopics(topics.slice(0, -1))}
              onClose={close}
              frame={frame}
              quarter={quarter}
              levels={levels}
              detailed={pro}
            />
          ) : (
            <p className="key">Select anything in the drawing to see what it is and how it was worked out.</p>
          )}
        </div>
        <Drawing
          levels={levels}
          frames={quarter.frames}
          borrowers={quarter.borrowers}
          index={index}
          moving={playing}
          detailed={pro}
          onSelect={open}
        />
        <section className="after" aria-label="This quarter">
          <div className="summary" data-shown={ended}>
            <h2>This quarter</h2>
            {ended ? (
              quarter.summary.map((line) => <p key={line}>{line}</p>)
            ) : (
              <p>The summary appears once the cash has been paid out.</p>
            )}
          </div>
        </section>
      </main>
    </HelpContext>
  );
}
