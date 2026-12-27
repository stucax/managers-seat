import { useRef, useState } from "react";
import { ComplianceTable, SimpleRules, TestPanel } from "./Compliance";
import { HelpContext, HelpMark, TermPanel } from "./Explain";
import type { TermId } from "./glossary";
import type { ComplianceRow, Draft, GameReply, LoanRow, Screen } from "./protocol";

const MAX_TRADES = 3;

// The explanation of each figure the engine sends.
const METER_TERM: Record<string, TermId> = { room: "safety", owners: "value", weak: "ccc", cash: "cash" };
const EFFECT_TERM: Record<string, TermId> = {
  room: "safety",
  interest: "interest",
  losses: "losses",
  weak: "ccc",
  cash: "cash",
};

// The market names of the figures at the top.
const PRO_LABEL: Record<string, string> = {
  room: "Tightest OC cushion",
  owners: "Equity: paid + value today",
  weak: "CCC loans",
  cash: "Principal cash",
};

// The tests repeated beside the decision. The table has them all.
const KEY_TESTS = ["oc:E", "ccc", "score", "margin", "life", "companies"];

type Props = {
  screen: Screen;
  busy: boolean;
  pro: boolean;
  draft: (actions: string[]) => Promise<GameReply>;
  onConfirm: (actions: string[]) => void;
  onLeave: () => void;
};

/** The manager's desk: read the news, choose, see the effect, confirm. */
export function Desk({ screen, busy, pro, draft, onConfirm, onLeave }: Props) {
  const [actions, setActions] = useState<string[]>([]);
  const [effect, setEffect] = useState<Draft | null>(null);
  const [problem, setProblem] = useState("");
  const [asking, setAsking] = useState(false);
  const [all, setAll] = useState(false);
  const [term, setTerm] = useState<TermId | null>(null);
  const [test, setTest] = useState<ComplianceRow | null>(null);
  const opener = useRef<HTMLElement | null>(null);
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

  /** What a term means in this fund, today. */
  function today(id: TermId): string | undefined {
    if (id === "news") return screen.news_guide;
    return screen.meters.find((m) => METER_TERM[m.id] === id)?.plain;
  }

  function closeTerm() {
    setTerm(null);
    setTest(null);
    opener.current?.focus();
  }

  /** From a headline to the loan it is about. */
  function show(id: string) {
    const loan = document.getElementById(`loan-${id}`);
    if (!(loan instanceof HTMLDetailsElement)) return;
    loan.open = true;
    loan.scrollIntoView({ block: "center" });
    loan.querySelector("summary")!.focus({ preventScroll: true });
  }

  const press = [...screen.loans, ...screen.offers].filter((loan) => loan.headline);
  const watched = screen.loans.filter((loan) => loan.attention);
  const others = screen.loans.filter((loan) => !loan.attention && loan.headline);
  const shown = all ? screen.loans : [...watched, ...others];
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
        pro={pro}
        disabled={!chosen && actions.length >= MAX_TRADES}
        onToggle={() => toggle(action)}
      />
    );
  };

  const help = {
    marks: true,
    open: (topic: { kind: string; id?: string }) => {
      opener.current = document.activeElement as HTMLElement;
      setTest(null);
      if (topic.kind === "term") setTerm(topic.id as TermId);
    },
  };

  return (
    <HelpContext value={help}>
      <main className="desk">
        {test && <TestPanel row={test} onClose={closeTerm} />}
        {term && <TermPanel term={term} today={today(term)} onClose={closeTerm} />}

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
            <div key={m.id} className={`meter ${m.state} for-${m.id}`}>
              <span>
                {pro ? PRO_LABEL[m.id] : m.label} <HelpMark term={METER_TERM[m.id]!} />
              </span>
              <strong>{m.text}</strong>
              <span className="word">{m.word}</span>
            </div>
          ))}
        </section>

        {pro ? (
          <ComplianceTable
            rows={screen.compliance}
            after={effect?.compliance ?? null}
            onOpen={(row) => {
              opener.current = document.activeElement as HTMLElement;
              setTerm(null);
              setTest(row);
            }}
          />
        ) : (
          screen.can_buy && <SimpleRules rules={screen.rules} />
        )}

        <div className="top">
          {!screen.last && (
            <section className="guide" aria-label="How to play">
              <h3>Your first decision, in three steps</h3>
              <ol>
                <li>
                  <strong>Read the news.</strong> It hints at who may be in trouble.
                </li>
                <li>
                  <strong>Sell what worries you.</strong> The more dots, the more serious bad news is.
                </li>
                <li>
                  <strong>Buy with the cash.</strong> Money that waits earns nothing.
                </li>
              </ol>
              <p>Anything unclear? Every ? opens an explanation with an example.</p>
            </section>
          )}

          <section aria-label="What happened">
            <h3>What happened</h3>
            {screen.news.length === 0 ? (
              <p>
                {screen.last
                  ? "A quiet quarter. No company changed much."
                  : "Your first quarter. All 80 companies are paying."}
              </p>
            ) : (
              <ul className="facts">
                {screen.news.map((n) => (
                  <li key={n.text} className={n.tone}>
                    {n.text}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section aria-label="In the news">
            <h3>
              In the news <HelpMark term="news" />
            </h3>
            <p className="key">Hints about the coming quarter. Select one to see the loan.</p>
            {press.length === 0 && <p>No headlines about your loans, or the ones for sale.</p>}
            <ul className="press">
              {press.map((loan) => (
                <li key={loan.id}>
                  <button type="button" className={`story ${loan.news}`} onClick={() => show(loan.id)}>
                    <span className="tag">{loan.news === "bad" ? "Bad news" : "Good news"}</span>
                    <strong>{loan.headline}</strong>
                    <span>
                      {loan.name} · {pro ? loan.rating : loan.risk_text} · {loan.arrival ? "For sale" : "You own it"}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <section className="loans" aria-label="Your loans">
          <h3>
            {all ? "All your loans" : "Your loans to watch"} <HelpMark term="loan" />
          </h3>
          <p className="key">
            Companies that owe you money. What does selling mean? <HelpMark term="sell" />
          </p>
          <Legend pro={pro} />
          {shown.length === 0 && <p>Nothing worrying this quarter.</p>}
          {shown.map(row("sell"))}
          <button type="button" onClick={() => setAll(!all)}>
            {all ? "Show only the ones to watch" : `Show all ${screen.loans.length} loans`}
          </button>
        </section>

        <section className="offers" aria-label="Loans for sale">
          <h3>
            Loans you can buy <HelpMark term="buy" />
          </h3>
          {screen.can_buy ? (
            <>
              <p className="key">Their lenders want to sell them, this quarter only.</p>
              <Legend pro={pro} />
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
                  .filter((e) => e.verdict !== "same" && (!pro || e.id === "interest" || e.id === "cash"))
                  .map((e) => (
                    <div key={e.id}>
                      <dt>
                        {pro && e.id === "cash" ? "Principal cash" : e.label} <HelpMark term={EFFECT_TERM[e.id]!} />
                      </dt>
                      <dd>
                        {e.before} → <strong>{e.after}</strong>{" "}
                        {e.verdict && <span className={`word ${e.verdict}`}>{e.verdict}</span>}
                      </dd>
                    </div>
                  ))}
                {pro &&
                  effect.compliance
                    .filter((c) => c.verdict !== "same" && (KEY_TESTS.includes(c.id) || c.state === "bad"))
                    .map((c) => {
                      const now = screen.compliance.find((r) => r.id === c.id)!;
                      return (
                        <div key={c.id}>
                          <dt>{now.name}</dt>
                          <dd>
                            {now.value} → <strong>{c.value}</strong>{" "}
                            <span className={`word ${c.verdict}`}>
                              {c.verdict}
                              {c.state === "bad" && ", fails"}
                            </span>
                          </dd>
                        </div>
                      );
                    })}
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
    </HelpContext>
  );
}

/** What the figures of a loan mean. */
function Legend({ pro }: { pro: boolean }) {
  if (pro) {
    return (
      <p className="legend">
        <span>
          Rating <HelpMark term="risk" />
        </span>
        <span>
          Margin <HelpMark term="margin" />
        </span>
        <span>
          Price <HelpMark term="price" />
        </span>
        <span>
          Life <HelpMark term="life" />
        </span>
      </p>
    );
  }
  return (
    <p className="legend">
      <span>
        Risk <HelpMark term="risk" />
      </span>
      <span>
        Pays <HelpMark term="pays" />
      </span>
      <span>
        Price <HelpMark term="price" />
      </span>
    </p>
  );
}

type RowProps = {
  loan: LoanRow;
  chosen: boolean;
  verb: string;
  pro: boolean;
  disabled: boolean;
  onToggle: () => void;
};

function Row({ loan, chosen, verb, pro, disabled, onToggle }: RowProps) {
  return (
    <details id={`loan-${loan.id}`} className={chosen ? "loan chosen" : "loan"}>
      <summary>
        <span className="who">
          <strong>{loan.name}</strong>
          <span>{loan.sector}</span>
        </span>
        {loan.flag_text && <span className={`flag ${loan.flag}`}>{loan.flag_text}</span>}
        <span className="risk">
          <span className={`dots r${loan.risk}`} aria-hidden="true">
            {[1, 2, 3, 4, 5].map((n) => (
              <i key={n} className={n <= loan.risk ? "on" : undefined} />
            ))}
          </span>
          {pro ? (
            <>
              <b>{loan.rating}</b> {loan.pro.moved}
            </>
          ) : (
            loan.risk_text
          )}
        </span>
        {pro ? (
          <span className="price">
            <b>{loan.pro.margin}</b> · {verb === "Sell" ? "bid" : "ask"} <b>{loan.pro.price}</b> · {loan.pro.life}
          </span>
        ) : (
          <span className="price">
            Pays <b>{loan.pays}</b> · price <b>{loan.price}</b>
          </span>
        )}
      </summary>
      {loan.headline && (
        <p className={`told ${loan.news}`}>
          {loan.news === "bad" ? "Bad news" : "Good news"}: {loan.headline}.
        </p>
      )}
      <dl>
        <dt>What you gain</dt>
        <dd>{loan.gain}</dd>
        <dt>What you risk</dt>
        <dd>{loan.danger}</dd>
        <dt>Details</dt>
        <dd>
          {loan.size} loan, rated {loan.rating}. The price is for every €100 of loan.
          {pro && loan.pro.score && ` Rating score ${loan.pro.score}.`}
          {pro && loan.pro.settles ? ` ${loan.pro.settles}.` : loan.arrival && ` ${loan.arrival}.`}
        </dd>
      </dl>
      <button type="button" aria-pressed={chosen} disabled={disabled} onClick={onToggle}>
        {chosen ? `Do not ${verb.toLowerCase()}` : verb}
      </button>
    </details>
  );
}
