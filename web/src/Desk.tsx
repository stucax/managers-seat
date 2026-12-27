import { useEffect, useRef, useState } from "react";
import { ComplianceTable, SimpleRules, TestPanel } from "./Compliance";
import { HelpContext, HelpMark, TermPanel } from "./Explain";
import { Avatar } from "./Figures";
import type { TermId } from "./glossary";
import type { ComplianceRow, Draft, GameReply, LoanRow, Screen } from "./protocol";
import { Portrait, Town } from "./Town";

const MAX_TRADES = 3;

// The explanation of each figure the engine sends.
const METER_TERM: Record<string, TermId> = { room: "safety", owners: "value", weak: "ccc", cash: "cash" };
const EFFECT_TERM: Record<string, TermId> = { room: "safety", interest: "interest", losses: "losses", weak: "ccc", cash: "cash" };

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

/** The manager's town: see who is in trouble, choose, see the effect, run the quarter. */
export function Desk({ screen, busy, pro, draft, onConfirm, onLeave }: Props) {
  const [actions, setActions] = useState<string[]>([]);
  const [effect, setEffect] = useState<Draft | null>(null);
  const [problem, setProblem] = useState("");
  const [asking, setAsking] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);
  const [term, setTerm] = useState<TermId | null>(null);
  const [test, setTest] = useState<ComplianceRow | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const from = useRef<HTMLElement | null>(null); // where the loan was chosen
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
  async function toggle(action: string): Promise<boolean> {
    if (locked) return false;
    if (!actions.includes(action)) return change([...actions, action]);
    const rest = actions.filter((a) => a !== action);
    // Without this sale there may be no cash for the purchases: drop them too.
    if (!(await change(rest))) {
      await change(rest.filter((a) => a.startsWith("sell:")));
      setProblem("The purchases were removed too, because this sale was paying for them.");
    }
    return true;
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

  function pick(id: string) {
    from.current = document.activeElement as HTMLElement;
    setProblem("");
    setPicked(id);
  }

  function drop() {
    setPicked(null);
    if (from.current?.isConnected) from.current.focus({ preventScroll: true });
  }

  const everyone = [...screen.loans, ...screen.offers];
  const loan = everyone.find((x) => x.id === picked);
  const calling = everyone.filter((x) => x.headline || x.flag === "stopped" || x.flag === "worse");
  const nameOf = (id: string) => everyone.find((x) => x.id === id)!.name;
  const actionOf = (x: LoanRow) => `${x.arrival !== undefined ? "buy" : "sell"}:${x.id}`;
  const cash = screen.meters.find((m) => m.id === "cash")!.text;
  const bad = screen.meters.some((m) => m.state === "bad");
  const mood = bad ? "worried" : screen.news.some((n) => n.tone === "bad") ? "waiting" : "happy";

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
            Quarter {screen.quarter} <span>of {screen.quarters}</span>
          </h2>
          <ol className="track" aria-hidden="true">
            {Array.from({ length: screen.quarters }, (_, i) => (
              <li key={i} className={i + 1 < screen.quarter ? "done" : i + 1 === screen.quarter ? "now-at" : undefined} />
            ))}
          </ol>
          <p className="when">{screen.scenario_name}</p>
          <button type="button" onClick={onLeave}>
            Leave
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

        <section className="map" aria-label="Your town">
          <Town
            loans={screen.loans}
            offers={screen.offers}
            open={screen.can_buy}
            picked={picked}
            actions={actions}
            cash={cash}
            mood={mood}
            onPick={pick}
          />
          <ul className="legend">
            <li className="r1">Low risk</li>
            <li className="r3">Medium</li>
            <li className="r5">Very high</li>
            <li className="bad">Bad news</li>
            <li className="good">Good news</li>
          </ul>
        </section>

        <div className="side">
          {loan ? (
            <LoanCard
              key={loan.id}
              loan={loan}
              pro={pro}
              chosen={actions.includes(actionOf(loan))}
              full={actions.length >= MAX_TRADES}
              problem={problem}
              onClose={() => {
                setProblem("");
                drop();
              }}
              onToggle={async () => {
                if (await toggle(actionOf(loan))) drop();
              }}
            />
          ) : (
            <section className="speech" aria-label="What happened">
              <Avatar id="manager" mood={mood} />
              {screen.news.length > 0 ? (
                <ul className="facts">
                  {screen.news.map((n) => (
                    <li key={n.text} className={n.tone}>
                      {n.text}
                    </li>
                  ))}
                </ul>
              ) : (
                <p>
                  {screen.last
                    ? "A quiet quarter. No company changed much."
                    : "Every building is a company that owes you money. A storm cloud is bad news. Select one."}
                </p>
              )}
            </section>
          )}

          <section className="plan" aria-label="Your decision">
            <h3 ref={plan} tabIndex={-1}>
              Your trades
            </h3>
            <ul className="slots">
              {Array.from({ length: MAX_TRADES }, (_, i) => {
                const t = effect?.trades[i];
                if (!t) return <li key={i} className="free">Free</li>;
                return (
                  <li key={t.id}>
                    <strong>{nameOf(t.id)}</strong>
                    <span>{t.text}</span>
                    <button
                      type="button"
                      aria-label={`Remove ${nameOf(t.id)}`}
                      onClick={() => {
                        plan.current?.focus({ preventScroll: true }); // this button is about to go
                        toggle(actions.find((a) => a.endsWith(`:${t.id}`))!);
                      }}
                    >
                      ×
                    </button>
                  </li>
                );
              })}
            </ul>
            {!loan && problem && <p role="alert">{problem}</p>}
            {effect && (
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
            )}
            {effect?.warning && <p role="alert">{effect.warning}</p>}
            <button type="button" className="primary" disabled={locked} onClick={() => onConfirm(actions)}>
              {busy ? "Running…" : actions.length ? "Run the quarter" : "Run without trades"}
            </button>
          </section>
        </div>

        <section className="callers" aria-label="At your door">
          <h3>
            At your door <HelpMark term="news" />
          </h3>
          {calling.length === 0 && <p>Nobody this quarter.</p>}
          <ul>
            {calling.map((x) => (
              <li key={x.id}>
                <button
                  type="button"
                  className={x.news === "good" ? "caller good" : "caller"}
                  aria-pressed={picked === x.id}
                  onClick={(event) => {
                    event.currentTarget.focus(); // Safari does not focus buttons on click
                    pick(x.id);
                  }}
                >
                  <Portrait loan={x} />
                  <span>
                    <strong>{x.headline || x.flag_text}</strong>
                    <span>
                      {x.name}
                      {x.arrival !== undefined && " · for sale"}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>

        <div className="more">
          {pro ? (
            <ComplianceTable
              rows={screen.compliance}
              after={effect?.compliance ?? null}
              onOpen={(row) => {
                opener.current = document.activeElement as HTMLElement;
                setTerm(null);
                setTest(row);
              }}
            >
              <Simpler />
            </ComplianceTable>
          ) : (
            screen.can_buy && <SimpleRules rules={screen.rules} />
          )}
          <details className="all">
            <summary>All your loans as a list ({screen.loans.length})</summary>
            <ul>
              {screen.loans.map((x) => (
                <li key={x.id}>
                  <button type="button" onClick={() => pick(x.id)}>
                    <Dots risk={x.risk} />
                    <strong>{x.name}</strong>
                    <span>{pro ? `${x.rating} · ${x.pro.margin} · ${x.pro.price}` : `${x.pays} · ${x.price}`}</span>
                  </button>
                </li>
              ))}
            </ul>
          </details>
        </div>

        {/* On small screens the decision is below the town: keep it one tap away. */}
        <div className="bar">
          <p>{actions.length ? `${actions.length} of ${MAX_TRADES} trades` : "No trades yet"}</p>
          <button
            type="button"
            className="primary"
            onClick={() => {
              plan.current?.scrollIntoView({ block: "center" });
              plan.current?.focus({ preventScroll: true });
            }}
          >
            Decide
          </button>
        </div>
      </main>
    </HelpContext>
  );
}

function Simpler() {
  return (
    <details>
      <summary>Simpler than a real deal</summary>
      <ul className="points">
        <li>Two years of reinvestment, not four or five.</li>
        <li>No Class F, refinancing or call. One currency, quarterly loans.</li>
        <li>Fixed quality limits, not a matrix.</li>
        <li>Scores, default odds, prices and delivery times are illustrative.</li>
      </ul>
    </details>
  );
}

function Dots({ risk }: { risk: number }) {
  return (
    <span className={`dots r${risk}`} aria-hidden="true">
      {[1, 2, 3, 4, 5].map((n) => (
        <i key={n} className={n <= risk ? "on" : undefined} />
      ))}
    </span>
  );
}

type CardProps = {
  loan: LoanRow;
  chosen: boolean;
  full: boolean; // no trades left
  pro: boolean;
  problem: string;
  onToggle: () => void;
  onClose: () => void;
};

/** The company you are looking at: its news, its figures and the one thing you can do. */
function LoanCard({ loan, chosen, full, pro, problem, onToggle, onClose }: CardProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus({ preventScroll: true }), []);
  const buying = loan.arrival !== undefined;
  const verb = buying ? "Buy" : "Sell";
  const details = pro
    ? [loan.size, `${loan.pro.life} left`, loan.pro.score && `score ${loan.pro.score}`, loan.pro.moved, loan.pro.settles]
    : [loan.size, `rated ${loan.rating}`, loan.arrival?.toLowerCase()];
  return (
    <section className="loan-card" aria-label={loan.name} onKeyDown={(event) => event.key === "Escape" && onClose()}>
      <header>
        <Portrait loan={loan} />
        <div>
          <h3 ref={heading} tabIndex={-1}>
            {loan.name}
          </h3>
          <p>
            {loan.sector} · {buying ? "for sale" : "you own it"}
          </p>
        </div>
        <button type="button" onClick={onClose} aria-label="Close">
          ×
        </button>
      </header>
      {(loan.headline || loan.flag_text) && (
        <p className={loan.news === "good" || loan.flag === "better" ? "bubble good" : "bubble"}>{loan.headline || loan.flag_text}</p>
      )}
      <dl className="figures">
        <div>
          <dt>
            {pro ? "Rating" : "Risk"} <HelpMark term="risk" />
          </dt>
          <dd>
            {pro ? loan.rating : loan.risk_text.replace(" risk", "")} <Dots risk={loan.risk} />
          </dd>
        </div>
        <div>
          <dt>
            {pro ? "Margin" : "Pays"} <HelpMark term={pro ? "margin" : "pays"} />
          </dt>
          <dd>{pro ? loan.pro.margin : loan.pays}</dd>
        </div>
        <div>
          <dt>
            {pro ? (buying ? "Ask" : "Bid") : "Price"} <HelpMark term="price" />
          </dt>
          <dd>{pro ? loan.pro.price : loan.price}</dd>
        </div>
      </dl>
      <ul className="facts">
        <li className="good">{loan.gain}</li>
        <li className="bad">{loan.danger}</li>
      </ul>
      <p className="key">{details.filter(Boolean).join(" · ")}</p>
      {problem && <p role="alert">{problem}</p>}
      {full && !chosen && <p role="alert">You have used your {MAX_TRADES} trades.</p>}
      <div className="controls">
        <button type="button" className="primary" disabled={full && !chosen} onClick={onToggle}>
          {chosen ? `Do not ${verb.toLowerCase()}` : verb}
        </button>
        <HelpMark term={buying ? "buy" : "sell"} />
      </div>
    </section>
  );
}
