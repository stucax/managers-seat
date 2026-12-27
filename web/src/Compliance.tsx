import { useEffect, useRef } from "react";
import { HelpMark } from "./Explain";
import type { ComplianceAfter, ComplianceRow, SimpleRule } from "./protocol";

const WORD = { good: "Pass", warn: "Close", bad: "Fail" };

type TableProps = {
  rows: ComplianceRow[];
  after: ComplianceAfter[] | null; // with the trades chosen so far
  onOpen: (row: ComplianceRow) => void;
};

/** Every test and limit, as a trustee report lists them. */
export function ComplianceTable({ rows, after, onOpen }: TableProps) {
  const next = new Map(after?.map((row) => [row.id, row]));
  const groups = [...new Set(rows.map((row) => row.group))];
  return (
    <section className="compliance" aria-label="Compliance tests">
      <h3>Compliance tests</h3>
      <p className="key">
        Measured today, before the coming quarter. Select a test to see its rule and calculation.
      </p>
      <div className="tests">
        {groups.map((group) => (
          <table key={group} className={after ? "trading" : undefined}>
            <thead>
              <tr>
                <th scope="col">{group}</th>
                <th scope="col">Today</th>
                {after && <th scope="col">After</th>}
                <th scope="col" className="limit">Limit</th>
                <th scope="col">Result</th>
              </tr>
            </thead>
            <tbody>
              {rows
                .filter((row) => row.group === group)
                .map((row) => {
                  const now = next.get(row.id) ?? row;
                  return (
                    <tr key={row.id}>
                      <th scope="row">
                        <button
                          type="button"
                          className="link"
                          onClick={(event) => {
                            event.currentTarget.focus(); // Safari does not focus buttons on click
                            onOpen(row);
                          }}
                        >
                          {row.name}
                        </button>
                      </th>
                      <td>{row.value}</td>
                      {after && (
                        <td className={`word ${next.get(row.id)?.verdict ?? ""}`}>{next.get(row.id)?.value ?? "–"}</td>
                      )}
                      <td className="limit">{row.limit}</td>
                      <td>
                        <span className={`result-of ${now.state}`}>{WORD[now.state]}</span>
                      </td>
                    </tr>
                  );
                })}
            </tbody>
          </table>
        ))}
      </div>
      <details>
        <summary>What is simpler here than in a real deal</summary>
        <ul className="points">
          <li>Two years of reinvestment and one of repayment. Real European deals usually reinvest for four or five years.</li>
          <li>No Class F, no refinancing or call, one currency, and loans that all pay quarterly.</li>
          <li>One fixed set of quality limits, instead of a matrix the manager can move around.</li>
          <li>Rating scores, default odds, prices and delivery times are illustrative, not agency or market data.</li>
        </ul>
      </details>
    </section>
  );
}

/** The rule, the calculation and the values behind one test. */
export function TestPanel({ row, onClose }: { row: ComplianceRow; onClose: () => void }) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus({ preventScroll: true }), [row.id]);
  return (
    <aside className="panel term" aria-label="Explanation" onKeyDown={(event) => event.key === "Escape" && onClose()}>
      <div className="panel-bar">
        <h2 ref={heading} tabIndex={-1}>
          {row.name}
        </h2>
        <button type="button" onClick={onClose}>
          Close
        </button>
      </div>
      <p>{row.detail.plain}</p>
      {row.detail.worked.map((line) => (
        <p key={line} className="worked">
          {line}
        </p>
      ))}
      <p>
        Limit {row.limit}. Cushion {row.cushion}.
      </p>
      <p className="key">Formula: {row.detail.formula}</p>
      <table>
        <tbody>
          {row.detail.inputs.map(({ label, value }) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              <td>{value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </aside>
  );
}

/** The four quality rules in everyday words, closed until needed. */
export function SimpleRules({ rules }: { rules: SimpleRule[] }) {
  const broken = rules.filter((rule) => rule.state === "bad").length;
  return (
    <section className="compliance" aria-label="Rules for what you buy">
      <details className="rules">
        <summary>
          Rules for what you buy
          <span className={`result-of ${broken ? "bad" : "good"}`}>
            {broken === 0 ? "All kept" : broken === 1 ? "1 is broken" : `${broken} are broken`}
          </span>
        </summary>
        <p className="key">
          A purchase may not break one of these, or make a broken one worse. Selling is always allowed.{" "}
          <HelpMark term="rules" />
        </p>
        <dl>
          {rules.map((rule) => (
            <div key={rule.id}>
              <dt>
                {rule.name}: {rule.value}{" "}
                <span className={`result-of ${rule.state}`}>
                  {rule.state === "bad" ? "Broken" : rule.state === "warn" ? "Close to the limit" : "Kept"}
                </span>
              </dt>
              <dd>
                {rule.plain} Limit: {rule.limit}.
              </dd>
            </div>
          ))}
        </dl>
      </details>
    </section>
  );
}
