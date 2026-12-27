import { useEffect, useRef, useState } from "react";
import saved from "./delays.json";

// Written by research/delays.py. Every figure and sentence with a number comes from the engine.
const HASH = "#study=delays";
export const studyInHash = (hash: string) => hash === HASH;

const X = (day: number) => 50 + (day / 56) * 500;
const Y = (height: number) => 250 - height * 210;
const LINES = [
  { key: "unpaid", name: "Without compensation" },
  { key: "paid", name: "With compensation" },
] as const;

export function Delays({ onLeave }: { onLeave: () => void }) {
  const title = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    history.replaceState(null, "", HASH);
    scrollTo({ top: 0 });
    title.current?.focus({ preventScroll: true });
    return () => history.replaceState(null, "", location.pathname + location.search);
  }, []);

  return (
    <main className="challenge">
      <header>
        <p className="when">A small study</p>
        <h2 ref={title} tabIndex={-1}>
          What does it cost to wait for a loan?
        </h2>
        <p>A loan bought today can take weeks to arrive. Until then, it earns nothing for the fund.</p>
        <p className="lead">{saved.headline}</p>
        <p>{saved.scale}</p>
      </header>

      <section aria-label="Results">
        <Chart />
        <details>
          <summary>See all the numbers</summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <td />
                  <th scope="colgroup" colSpan={2}>
                    Normal times
                  </th>
                  <th scope="colgroup" colSpan={2}>
                    Recession
                  </th>
                </tr>
                <tr>
                  <th scope="col">Days</th>
                  {[0, 1].flatMap((n) => [
                    <th key={`${n}a`} scope="col">
                      With
                    </th>,
                    <th key={`${n}b`} scope="col">
                      Without
                    </th>,
                  ])}
                </tr>
              </thead>
              <tbody>
                {saved.table.map((row) => (
                  <tr key={row.day}>
                    <th scope="row">{row.day}</th>
                    {row.values.map((value, i) => (
                      <td key={i}>{value}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="key">
            Cost for the owners, with and without compensation. The part after ± is the margin of error from luck.
          </p>
        </details>
      </section>

      <section aria-label="What it shows">
        <h3>What it shows</h3>
        <ul className="points">
          {saved.findings.map((f) => (
            <li key={f.title}>
              <strong>{f.title}</strong> {f.text}
            </li>
          ))}
        </ul>
      </section>

      <section aria-label="How it was done">
        <h3>How it was done</h3>
        <p>
          The automatic manager played {saved.games} games in normal times and {saved.games} in a recession. Each game was
          then repeated with the same trades and the same events. Only the days until delivery changed.
        </p>
        <h4>What it leaves out</h4>
        <ul className="points">
          <li>The delivery times are chosen to test the idea. They are not market data.</li>
          <li>Cash waiting for a loan earns nothing here. In a real fund it may earn some interest, so the true cost can be lower.</li>
          <li>Fees, extra work and trades that fall through are not counted, so the true cost can also be higher.</li>
          <li>Loans that are sold leave at once. In real life, sales are slow too.</li>
        </ul>
      </section>

      <div className="controls">
        <button type="button" className="primary" onClick={onLeave}>
          Back to the game
        </button>
      </div>
    </main>
  );
}

/** Two lines that part at the target date. Pointing at a day, or moving to it with Tab, shows its values. */
function Chart() {
  const points = saved.points;
  const [picked, setPicked] = useState(points.length - 1);
  const p = points[picked]!;
  return (
    <figure className="futures delays">
      <figcaption>
        <strong>What the owners lose, by days until delivery.</strong> Normal times, over the whole game.
      </figcaption>
      <svg viewBox="0 0 570 300" role="group" aria-label="Cost for the owners by days until delivery">
        <line className="base" x1={X(0)} x2={X(56)} y1={Y(0)} y2={Y(0)} />
        <line className="target" x1={X(14)} x2={X(14)} y1={Y(1)} y2={Y(0)} />
        <text x={X(14) + 6} y={Y(1) + 26}>
          Target date
        </text>
        <text x={X(0) - 8} y={Y(0) + 5} textAnchor="end">
          €0
        </text>
        <line className="grid" x1={X(0)} x2={X(56)} y1={Y(1)} y2={Y(1)} />
        <text x={X(0)} y={Y(1) - 10}>
          {saved.top}
        </text>
        {points
          .filter((q) => q.day % 14 === 0)
          .map((q) => (
            <text key={q.day} x={X(q.day)} y={Y(0) + 24} textAnchor="middle">
              {q.day === 56 ? "56 days" : q.day}
            </text>
          ))}
        <line className="picked" x1={X(p.day)} x2={X(p.day)} y1={Y(1)} y2={Y(0)} />
        {LINES.map(({ key }) => (
          <g key={key} className={key}>
            <polyline points={points.map((q) => `${X(q.day)},${Y(q[key].height)}`).join(" ")} />
            <circle cx={X(p.day)} cy={Y(p[key].height)} r={5} />
          </g>
        ))}
        {points.map((q, i) => (
          <rect
            key={q.day}
            tabIndex={0}
            role="img"
            aria-label={`${q.day} days: ${q.paid.text} with compensation, ${q.unpaid.text} without`}
            x={X(q.day) - 31}
            y={0}
            width={62}
            height={280}
            onPointerEnter={() => setPicked(i)}
            onClick={() => setPicked(i)}
            onFocus={() => setPicked(i)}
          />
        ))}
      </svg>
      <p className="readout">
        <strong>If every loan takes {p.day} days</strong>
        {LINES.map(({ key, name }) => (
          <span key={key} className={`side ${key}`}>
            {name}: {p[key].text}
          </span>
        ))}
      </p>
    </figure>
  );
}
