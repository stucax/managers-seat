import { useEffect, useState } from "react";
import { Avatar } from "./Figures";
import type { GameReply, Report as Data, Screen, ToldDecision } from "./protocol";

type Props = {
  screen: Screen;
  opened: boolean; // it came from a link
  busy: boolean;
  pro: boolean;
  ask: () => Promise<GameReply>;
  onAgain: () => void;
  onNew: () => void;
};

/** The end of the game: the result, the comparison and the decisions that mattered most. */
export function Report({ screen, opened, busy, pro, ask, onAgain, onNew }: Props) {
  const [report, setReport] = useState<Data | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState("");
  const end = screen.end!;

  useEffect(() => {
    let current = true;
    ask().then((reply) => {
      if (!current) return;
      if (reply.ok) setReport(reply.report!);
      else setError(reply.error);
    });
    return () => {
      current = false;
    };
  }, []);

  async function copy() {
    try {
      await navigator.clipboard.writeText(location.href);
      setCopied("Link copied.");
    } catch {
      setCopied("Select the link above and copy it.");
    }
  }

  return (
    <main className="report">
      {opened && (
        <p className="today">
          <strong>A finished game</strong> “You” is whoever played it. Can you do better?
        </p>
      )}
      <header>
        <p className="when">{screen.scenario_name}</p>
        <h2>{end.title}</h2>
        <p className="result">
          <strong>{end.irr_text}</strong> {end.irr_plain}
        </p>
        {end.lines.map((line) => (
          <p key={line}>{line}</p>
        ))}
        <ul className="cast">
          {end.people.map((x) => (
            <li key={x.id} className={x.mood}>
              <Avatar id={x.id} mood={x.mood} />
              <strong>{x.name}</strong>
              <span>{x.text}</span>
            </li>
          ))}
        </ul>
      </header>

      {error && <p role="alert">{error}</p>}
      {!report && !error && <p role="status">Replaying without each of your trades…</p>}
      {report && (
        <>
          <section aria-label="Comparison">
            <h3>Against the automatic manager</h3>
            <p>{report.verdict}</p>
            <table>
              <thead>
                <tr>
                  <td>Same events for all</td>
                  <th scope="col">{pro ? "Equity IRR" : "Owners, a year"}</th>
                  <th scope="col">{pro ? "Equity distributions" : "Owners received"}</th>
                  <th scope="col">{pro ? "Notes" : "Lenders"}</th>
                </tr>
              </thead>
              <tbody>
                {report.table.map((line, i) => (
                  <tr key={line.name} className={i === 0 ? "you" : undefined}>
                    <th scope="row">{line.name}</th>
                    <td>{line.irr}</td>
                    <td>{line.received}</td>
                    <td className={line.safe ? "safe" : "lost"}>{line.lenders}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <details>
              <summary>How does the automatic manager decide?</summary>
              <p>{report.manager}</p>
            </details>
          </section>

          <section aria-label="Your decisions">
            <h3>Your decisions</h3>
            <div className="moments">
              {report.best && <Moment title="Your best decision" tone="good" sign="+" told={report.best} />}
              {report.costliest && <Moment title="Your costliest decision" tone="bad" sign="−" told={report.costliest} />}
            </div>
            <p className="key">{report.note}</p>
            {report.delay && <p>{report.delay}</p>}
          </section>
        </>
      )}

      <section aria-label="Share">
        <h3>Challenge someone</h3>
        <p>Anyone with this link can play the same game.</p>
        <div className="share">
          <input readOnly aria-label="Link to this game" value={location.href} onFocus={(e) => e.currentTarget.select()} />
          <button type="button" onClick={copy}>
            Copy the link
          </button>
        </div>
        <p role="status" className="key">
          {copied}
        </p>
      </section>

      <div className="controls">
        <button type="button" className="primary" disabled={busy} onClick={onAgain}>
          {opened ? "Play this same game" : "Try the same game again"}
        </button>
        <button type="button" onClick={onNew}>
          New game
        </button>
      </div>
    </main>
  );
}

function Moment({ title, tone, sign, told }: { title: string; tone: "good" | "bad"; sign: string; told: ToldDecision }) {
  return (
    <article className={`moment ${tone}`}>
      <h4>{title}</h4>
      <p className="effect">
        {sign}
        {told.effect}
      </p>
      <p>
        <strong>{told.what}.</strong> {told.after}
      </p>
      <p>{told.why}</p>
    </article>
  );
}
