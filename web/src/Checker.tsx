import { useEffect, useRef, useState, type ReactNode } from "react";
import { ComplianceTable, TestPanel } from "./Compliance";
import { Avatar } from "./Figures";
import type { Ask } from "./Game";
import type { BuyForm, Check, CheckRow, DealSettings, Example, SellForm } from "./protocol";

const RATINGS = ["BB", "B+", "B", "B-", "CCC"];
const EMPTY_BUY: BuyForm = { company: "New loan", sector: "Software", rating: "B", par: "5000000", margin: "3.75", price: "99", life: "5", days: "20" };
const LIMITS: [keyof DealSettings["limits"], string, string][] = [
  ["ccc", "CCC loans, at most", "%"],
  ["issuer", "Largest company, at most", "%"],
  ["sector", "Largest sector, at most", "%"],
  ["score", "WARF, at most", ""],
  ["margin", "Average margin, at least", "%"],
  ["life", "Average life, at most", "years"],
  ["companies", "Diversity, at least", ""],
];

/** Old spreadsheets are saved in the Windows alphabet. */
async function readText(file: File): Promise<string> {
  const bytes = await file.arrayBuffer();
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return new TextDecoder("windows-1252").decode(bytes);
  }
}

/** May this trade be done? The page only holds the form: the engine reads, tests and explains. */
export function Checker({ ask }: { ask: Ask }) {
  const [example, setExample] = useState<Example | null>(null);
  const [mine, setMine] = useState(false);
  const [portfolio, setPortfolio] = useState("");
  const [deal, setDeal] = useState<DealSettings | null>(null);
  const [sells, setSells] = useState<SellForm[]>([]);
  const [buys, setBuys] = useState<BuyForm[]>([]);
  const [result, setResult] = useState<Check | null>(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<CheckRow | null>(null);
  const [copied, setCopied] = useState("");
  const opener = useRef<HTMLElement | null>(null);

  useEffect(() => {
    ask({ kind: "example" }).then((reply) => {
      if (!reply.ok) return setError(reply.error);
      const shown = reply.example!;
      setExample(shown);
      setPortfolio(shown.portfolio);
      setDeal(shown.settings);
      setBuys(shown.refused.buys);
    });
  }, []);

  // Every change is checked again, once the typing stops.
  useEffect(() => {
    if (!deal) return;
    let current = true;
    const timer = setTimeout(async () => {
      const reply = await ask({ kind: "check", portfolio, settings: deal, sells, buys });
      if (!current) return;
      setCopied("");
      if (reply.ok) setResult(reply.check!);
      setError(reply.ok ? "" : reply.error);
    }, 200);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [portfolio, deal, sells, buys]);

  if (!example || !deal) {
    return <p className="status" role={error ? "alert" : "status"}>{error || "Preparing the example…"}</p>;
  }

  function load(text: string, own: boolean) {
    setPortfolio(text);
    setMine(own);
    setSells([]);
    setBuys([]);
  }

  function reset() {
    load(example!.portfolio, false);
    setDeal(example!.settings);
  }

  function save() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([example!.portfolio], { type: "text/csv" }));
    link.download = "example-portfolio.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(result!.note);
      setCopied("Copied.");
    } catch {
      setCopied("Your browser did not allow it.");
    }
  }

  const close = () => {
    setOpen(null);
    opener.current?.focus();
  };
  const positions = result?.positions ?? [];
  const changeSell = (i: number, change: Partial<SellForm>) => setSells(sells.map((s, k) => (k === i ? { ...s, ...change } : s)));
  const changeBuy = (i: number, change: Partial<BuyForm>) => setBuys(buys.map((b, k) => (k === i ? { ...b, ...change } : b)));
  const mood = error || result?.verdict === "no" ? "worried" : result?.verdict === "yes" ? "happy" : "waiting";

  return (
    <main className="checker">
      {open && (
        <TestPanel row={{ ...open, value: open.after }} onClose={close} />
      )}
      <header className="checker-head">
        <h2>Can I do this trade?</h2>
        <p>Every test of the deal, before and after. Your portfolio stays on this computer.</p>
      </header>

      <div className="inputs">
        <section aria-label="The trade">
          <h3>The trade</h3>
          {sells.map((s, i) => (
            <fieldset key={i} className="ticket sell">
              <legend>Sell</legend>
              <Field label="Loan" wide>
                <select
                  value={s.id}
                  onChange={(e) => changeSell(i, { id: e.target.value, price: positions.find((p) => p.id === e.target.value)?.price ?? s.price })}
                >
                  {positions.map((p) => (
                    <option key={p.id} value={p.id} disabled={sells.some((other, k) => k !== i && other.id === p.id)}>
                      {p.name} ({p.text})
                    </option>
                  ))}
                </select>
              </Field>
              <Text label="Price" value={s.price} onChange={(price) => changeSell(i, { price })} />
              <Text label="Amount" hint="All of it" value={s.par} onChange={(par) => changeSell(i, { par })} />
              <button type="button" onClick={() => setSells(sells.filter((_, k) => k !== i))}>Remove</button>
            </fieldset>
          ))}
          {buys.map((b, i) => (
            <fieldset key={i} className="ticket buy">
              <legend>Buy</legend>
              <Text label="Company" wide value={b.company} onChange={(company) => changeBuy(i, { company })} />
              <Text label="Sector" value={b.sector} words onChange={(sector) => changeBuy(i, { sector })} />
              <Field label="Rating">
                <select value={b.rating} onChange={(e) => changeBuy(i, { rating: e.target.value })}>
                  {RATINGS.map((r) => <option key={r}>{r}</option>)}
                </select>
              </Field>
              <Text label="Amount (€)" value={b.par} onChange={(par) => changeBuy(i, { par })} />
              <Text label="Price" value={b.price} onChange={(price) => changeBuy(i, { price })} />
              <Text label="Margin (%)" value={b.margin} onChange={(margin) => changeBuy(i, { margin })} />
              <Text label="Years left" value={b.life} onChange={(life) => changeBuy(i, { life })} />
              <Text label="Days to arrive" value={b.days} onChange={(days) => changeBuy(i, { days })} />
              {result?.own_scores && <Text label="Score" value={b.score ?? ""} onChange={(score) => changeBuy(i, { score })} />}
              <button type="button" onClick={() => setBuys(buys.filter((_, k) => k !== i))}>Remove</button>
            </fieldset>
          ))}
          <div className="controls">
            <button
              type="button"
              disabled={!positions.length}
              onClick={() => {
                const next = positions.find((p) => !sells.some((s) => s.id === p.id));
                if (next) setSells([...sells, { id: next.id, price: next.price, par: "" }]);
              }}
            >
              + Sell
            </button>
            <button type="button" onClick={() => setBuys([...buys, EMPTY_BUY])}>+ Buy</button>
          </div>
          {!mine && (
            <p className="tries">
              Try one that{" "}
              <button type="button" className="link" onClick={() => { setSells([]); setBuys(example.refused.buys); }}>fails</button> or{" "}
              <button type="button" className="link" onClick={() => { setSells([]); setBuys(example.accepted.buys); }}>passes</button>.
            </p>
          )}
        </section>

        <section aria-label="The portfolio">
          <h3>The portfolio</h3>
          <p>
            <strong>{mine ? "Yours" : "Example"}</strong>
            {result && `: ${result.summary}`}
          </p>
          {mine && deal === example.settings && (
            <p className="key">The limits and classes are still the example's. Change them below.</p>
          )}
          {result?.notes.map((note) => <p key={note} className="key">{note}</p>)}
          <div className="controls">
            <label className="file">
              Open a CSV file
              <input
                type="file"
                accept=".csv,.tsv,.txt,text/csv"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  e.target.value = ""; // the same file can be opened again after a correction
                  if (file) load(await readText(file), true);
                }}
              />
            </label>
            <button type="button" onClick={save}>Save the example</button>
            {mine && <button type="button" onClick={reset}>Back to the example</button>}
          </div>
          <details>
            <summary>Paste from Excel, or edit</summary>
            <p className="key">First row: Company, Par, Margin, Rating, Price, Years left, Sector.</p>
            <textarea
              aria-label="Portfolio rows"
              rows={8}
              spellCheck={false}
              wrap="off"
              value={portfolio}
              onChange={(e) => {
                setPortfolio(e.target.value);
                setMine(true);
              }}
            />
          </details>
          <details>
            <summary>Limits, cash and classes</summary>
            <div className="fields">
              <Text label="Cash (€)" value={deal.cash} onChange={(cash) => setDeal({ ...deal, cash })} />
              <Text label="Euribor (%)" value={deal.euribor} onChange={(euribor) => setDeal({ ...deal, euribor })} />
              {LIMITS.map(([key, label, unit]) => (
                <Text
                  key={key}
                  label={unit ? `${label} (${unit})` : label}
                  value={deal.limits[key]}
                  onChange={(value) => setDeal({ ...deal, limits: { ...deal.limits, [key]: value } })}
                />
              ))}
              <Text label="Reinvestment OC, at least (%)" value={deal.reinvestment} onChange={(reinvestment) => setDeal({ ...deal, reinvestment })} />
            </div>
            <div className="scroll">
              <table className="classes">
                <thead>
                  <tr>
                    {["Class", "Owed (€)", "Margin %", "OC min %", "IC min %"].map((h) => <th key={h} scope="col">{h}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {deal.classes.map((c, i) => (
                    <tr key={c.name}>
                      <th scope="row">{c.name}</th>
                      {(["balance", "margin", "oc", "ic"] as const).map((key) => (
                        <td key={key}>
                          <input
                            inputMode="decimal"
                            aria-label={`Class ${c.name}, ${key}`}
                            value={c[key]}
                            onChange={(e) =>
                              setDeal({ ...deal, classes: deal.classes.map((x, k) => (k === i ? { ...x, [key]: e.target.value } : x)) })
                            }
                          />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="key">Classes A and B are tested together: put their test on B. Leave a test empty to skip it.</p>
          </details>
        </section>
      </div>

      <section className="answer" aria-label="The answer" aria-live="polite">
        <div className={`verdict ${error ? "warn" : (result?.verdict ?? "none")}`}>
          <Avatar id="manager" mood={mood} />
          <div>
            <h3>{error ? "Something needs fixing" : (result?.title ?? "Checking…")}</h3>
            {error && <p role="alert">{error}</p>}
            {!error && result && (
              <>
                <ul className="points">
                  {[...result.reasons, ...result.kept].map((line) => <li key={line}>{line}</li>)}
                </ul>
                <dl className="figures">
                  <div>
                    <dt>Cash after</dt>
                    <dd>{result.cash.after}</dd>
                  </div>
                  <div>
                    <dt>Par</dt>
                    <dd>{result.par}</dd>
                  </div>
                  <div>
                    <dt>Interest a quarter</dt>
                    <dd>{result.interest}</dd>
                  </div>
                  {result.wait && (
                    <div>
                      <dt>Cost of the wait</dt>
                      <dd>{result.wait.text}</dd>
                    </div>
                  )}
                </dl>
                {result.wait && (
                  <p className="key">
                    Interest missed until the loan arrives. {result.wait.others.map((o) => `${o.days} days: ${o.text}`).join(" · ")}
                  </p>
                )}
                {result.lines.length > 0 && (
                  <p>
                    <button type="button" className="link" onClick={copy}>Copy the result</button> <span role="status">{copied}</span>
                  </p>
                )}
              </>
            )}
          </div>
        </div>
        {!error && result && (
          <ComplianceTable
            rows={result.rows}
            after={result.lines.length ? result.rows.map((r) => ({ ...r, value: r.after })) : null}
            onOpen={(row) => {
              opener.current = document.activeElement as HTMLElement;
              setOpen(result.rows.find((r) => r.id === row.id)!);
            }}
          />
        )}
        <p className="key">A prototype with simplified rules. Not for real trades.</p>
      </section>
    </main>
  );
}

function Field({ label, wide, children }: { label: string; wide?: boolean; children: ReactNode }) {
  return (
    <label className={wide ? "field wide" : "field"}>
      <span>{label}</span>
      {children}
    </label>
  );
}

type TextProps = { label: string; value: string; onChange: (value: string) => void; hint?: string; wide?: boolean; words?: boolean };

function Text({ label, value, onChange, hint, wide, words }: TextProps) {
  return (
    <Field label={label} wide={wide}>
      <input
        inputMode={wide || words ? "text" : "decimal"}
        value={value}
        placeholder={hint}
        onChange={(e) => onChange(e.target.value)}
      />
    </Field>
  );
}
