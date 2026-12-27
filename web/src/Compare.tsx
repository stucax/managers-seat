import { useState } from "react";
import type { Quarter } from "./protocol";

/** Two quarters side by side. The arrow only says which value is larger. */
export function Compare({ quarters, current }: { quarters: Quarter[]; current: number }) {
  const [first, setFirst] = useState(0);
  const [second, setSecond] = useState<number | null>(null);
  // Until the reader picks one, the second column follows the quarter on screen.
  const other = second ?? (current === first ? Math.min(first + 1, quarters.length - 1) : current);
  const a = quarters[first]!;
  const b = quarters[other]!;

  const picker = (label: string, value: number, onChange: (value: number) => void) => (
    <select aria-label={label} value={value} onChange={(event) => onChange(Number(event.target.value))}>
      {quarters.map((q, i) => (
        <option key={q.quarter} value={i}>
          Quarter {q.quarter}
        </option>
      ))}
    </select>
  );

  return (
    <details className="compare">
      <summary>Compare two quarters</summary>
      <table>
        <thead>
          <tr>
            <td />
            <th scope="col">{picker("First quarter to compare", first, setFirst)}</th>
            <th scope="col">{picker("Second quarter to compare", other, setSecond)}</th>
          </tr>
        </thead>
        <tbody>
          {a.table.map((row, i) => {
            const next = b.table[i]!;
            const change = next.text === row.text ? "" : next.value > row.value ? "▲" : "▼";
            return (
              <tr key={row.label}>
                <th scope="row">{row.label}</th>
                <td>{row.text}</td>
                <td>
                  {change && <span aria-label={change === "▲" ? "higher" : "lower"}>{change} </span>}
                  {next.text}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </details>
  );
}
