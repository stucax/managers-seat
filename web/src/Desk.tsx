import { useRef, useState } from "react";
import type { Draft, GameReply, LoanRow, Screen } from "./protocol";

const MAX_TRADES = 3;

type Props = {
  screen: Screen;
  busy: boolean;
  draft: (actions: string[]) => Promise<GameReply>;
  onConfirm: (actions: string[]) => void;
  onLeave: () => void;
};

/** The manager's desk: read the news, choose, see the effect, confirm. */
export function Desk({ screen, busy, draft, onConfirm, onLeave }: Props) {
  const [actions, setActions] = useState<string[]>([]);
  const [effect, setEffect] = useState<Draft | null>(null);
  const [problem, setProblem] = useState("");
  const [asking, setAsking] = useState(false);
  const [all, setAll] = useState(false);
  const plan = useRef<HTMLHeadingElement>(null);
  const locked = asking || busy;

  // The engine checks every change. A refused trade leaves the plan as it was.
  async function change(next: string[]): Promise<boolean> {
    if (next.length === 0) {
      setActions([]);
      setEffect(null);
      setProblem("");
      return true;
    }
    setAsking(true);
    const reply = await draft(next);
    setAsking(false);
    if (!reply.ok) {
      setProblem(reply.error);
      return false;
    }
    setActions(next);
    setEffect(reply.draft!);
    setProblem("");
    return true;
  }

  // Buttons are not disabled while the engine answers, or the keyboard would lose its place.
  async function toggle(action: string) {
    if (locked) return;
    if (!actions.includes(action)) {
      await change([...actions, action]);
      return;
    }
    const rest = actions.filter((a) => a !== action);
    // Without this sale there may be no cash for the purchases: drop them too.
    if (!(await change(rest))) {
      await change(rest.filter((a) => a.startsWith("sell:")));
      setProblem("The purchases were removed too, because this sale was paying for them.");
    }
  }

  const worrying = screen.loans.filter((loan) => loan.attention);
  const shown = all ? screen.loans : worrying;
  const nameOf = (id: string) => [...screen.loans, ...screen.offers].find((row) => row.id === id)!.name;
  const row = (kind: "sell" | "buy") => (loan: LoanRow) => {
    const action = `${kind}:${loan.id}`;
    const chosen = actions.includes(action);
    return (
      <Row
        key={loan.id}
        loan={loan}
        chosen={chosen}
        verb={kind === "sell" ? "Sell" : "Buy"}
        disabled={!chosen && actions.length >= MAX_TRADES}
        onToggle={() => toggle(action)}
      />
    );
  };

  return (
    <main className="desk">
      <header className="desk-head">
        <h2>
          Quarter {screen.quarter} of {screen.quarters}
        </h2>
        <p className="when">{screen.scenario_name}</p>
        <button type="button" onClick={onLeave}>
          Leave the game
        </button>
      </header>

      <section className="meters" aria-label="Your fund today">
        {screen.meters.map((m) => (
          <details key={m.id} className={`meter ${m.state}`}>
            <summary>
              <span>{m.label}</span>
              <strong>{m.text}</strong>
              <span className="word">{m.word}</span>
            </summary>
            <p>{m.plain}</p>
          </details>
        ))}
      </section>

      <section className="news" aria-label="News">
        <h3>What happened</h3>
        {screen.news.length === 0 ? (
          <p>{screen.last ? "A quiet quarter. No company changed much." : "Your first quarter. All 80 companies are paying."}</p>
        ) : (
          <ul>
            {screen.news.map((n) => (
              <li key={n.text} className={n.tone}>
                {n.text}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="loans" aria-label="Your loans">
        <h3>{all ? "All your loans" : "Your loans to watch"}</h3>
        <p className="key">Rumours are often wrong. Open a loan to see what selling it would mean.</p>
        {shown.length === 0 && <p>Nothing worrying this quarter.</p>}
        {shown.map(row("sell"))}
        <button type="button" onClick={() => setAll(!all)}>
          {all ? "Show only the ones to watch" : `Show all ${screen.loans.length} loans`}
        </button>
      </section>

      <section className="offers" aria-label="Loans for sale">
        <h3>Loans you can buy</h3>
        {screen.can_buy ? (
          <>
            <p className="key">These five are for sale this quarter only.</p>
            {screen.offers.map(row("buy"))}
          </>
        ) : (
          <p>The time for buying is over. From now on, the money that comes back repays the lenders.</p>
        )}
      </section>

      <section className="plan" aria-label="Your decision">
        <h3 ref={plan} tabIndex={-1}>
          Your decision
        </h3>
        {problem && <p role="alert">{problem}</p>}
        {effect ? (
          <>
            <ul className="chosen">
              {effect.trades.map((t) => (
                <li key={t.id}>
                  <span>
                    <strong>{nameOf(t.id)}</strong> {t.text}
                  </span>
                  <button
                    type="button"
                    aria-label={`Remove ${nameOf(t.id)}`}
                    onClick={() => {
                      plan.current?.focus({ preventScroll: true }); // this button is about to go
                      toggle(actions.find((a) => a.endsWith(`:${t.id}`))!);
                    }}
                  >
                    Remove
                  </button>
                </li>
              ))}
            </ul>
            <dl className="effects">
              {effect.effects
                .filter((e) => e.verdict !== "same")
                .map((e) => (
                  <div key={e.id}>
                    <dt>{e.label}</dt>
                    <dd>
                      {e.before} → <strong>{e.after}</strong> {e.verdict && <span className="word">{e.verdict}</span>}
                    </dd>
                  </div>
                ))}
            </dl>
            {effect.warning && <p role="alert">{effect.warning}</p>}
          </>
        ) : (
          <p>Up to {MAX_TRADES} trades. Doing nothing is also a decision.</p>
        )}
        <button type="button" className="primary" disabled={locked} onClick={() => onConfirm(actions)}>
          {busy ? "Running…" : actions.length ? "Confirm and run the quarter" : "Change nothing and run the quarter"}
        </button>
      </section>

      {/* On small screens the decision is far below: keep its state in view. */}
      <div className="bar">
        <p>{problem || (actions.length ? `${actions.length} of ${MAX_TRADES} trades chosen` : "No trades chosen yet")}</p>
        <button
          type="button"
          className="primary"
          onClick={() => {
            plan.current?.scrollIntoView();
            plan.current?.focus({ preventScroll: true });
          }}
        >
          Review
        </button>
      </div>
    </main>
  );
}

function Row(props: { loan: LoanRow; chosen: boolean; verb: string; disabled: boolean; onToggle: () => void }) {
  const { loan, chosen, verb, disabled, onToggle } = props;
  return (
    <details className={chosen ? "loan chosen" : "loan"}>
      <summary>
        <span className="who">
          <strong>{loan.name}</strong>
          <span>{loan.sector}</span>
        </span>
        {loan.flag_text && <span className={`flag ${loan.flag}`}>{loan.flag_text}</span>}
        <span className="risk">
          <span className="dots" aria-hidden="true">
            {[1, 2, 3, 4, 5].map((n) => (
              <i key={n} className={n <= loan.risk ? "on" : undefined} />
            ))}
          </span>
          {loan.risk_text}
        </span>
        <span className="price">
          Pays <b>{loan.pays}</b> · price <b>{loan.price}</b>
        </span>
      </summary>
      <dl>
        <dt>What you gain</dt>
        <dd>{loan.gain}</dd>
        <dt>What you risk</dt>
        <dd>{loan.danger}</dd>
        <dt>Details</dt>
        <dd>
          {loan.size} loan, rated {loan.rating}. The price is for every €100 of loan.
          {loan.arrival && ` ${loan.arrival}.`}
        </dd>
      </dl>
      <button type="button" aria-pressed={chosen} disabled={disabled} onClick={onToggle}>
        {chosen ? `Do not ${verb.toLowerCase()}` : verb}
      </button>
    </details>
  );
}
