import type { LevelState } from "./protocol";

/**
 * The person beside a tank. Drawn from the feet up, 40 units tall.
 * The mood comes from the engine: waiting, happy (paid) or worried (short of cash).
 */
export function Person({ id, x, y, mood, active }: { id: string; x: number; y: number; mood: LevelState["mood"]; active: boolean }) {
  return (
    <g transform={`translate(${x} ${y})`} aria-hidden="true">
      <g className={`person who-${id} ${mood}${active ? " active" : ""}`}>
        <path d="M-3.5 -25 h7 l2.5 13 h-12 z" className="shirt" />
        <path d="M-5 0 L0 -13 L5 0 M0 -13 V-26" />
        <line x1="0" y1="-24" x2="0" y2="-13" className="arm left" />
        <g className="arm right">
          <line x1="0" y1="-24" x2="0" y2="-13" />
          {id === "manager" && <rect x="-4" y="-13" width="8" height="6" className="prop" />}
          <circle cx="0" cy="-9.5" r="3.5" className="coin" />
        </g>
        <g className="head">
          <circle cx="0" cy="-32" r="6.5" className="face" />
          <circle cx="-2.3" cy="-33.5" r="0.9" className="eye" />
          <circle cx="2.3" cy="-33.5" r="0.9" className="eye" />
          <path d={mood === "happy" ? "M-3 -30.5 q3 3.2 6 0" : mood === "worried" ? "M-2.6 -28.6 q2.6 -2.8 5.2 0" : "M-2.2 -29.8 h4.4"} className="mouth" />
          {id === "E" && <path d="M-8 -35.5 h16 M-6.3 -35.5 a6.3 6.3 0 0 1 12.6 0 z" className="prop" />}
          {id === "equity" && <path d="M-8.5 -36.5 h17 M-4.8 -36.5 v-7 h9.6 v7 z" className="prop" />}
        </g>
      </g>
    </g>
  );
}

/** One person alone, beside text. */
export function Avatar({ id, mood }: { id: string; mood: LevelState["mood"] }) {
  return (
    <svg viewBox="-16 -46 32 48" className="avatar" aria-hidden="true">
      <Person id={id} x={0} y={0} mood={mood} active={false} />
    </svg>
  );
}

const PER_ROW = 40;

/** One small building per borrower, two rows. The empty places are loans repaid or recovered. */
export function Borrowers({ each, x, y, width }: { each: string; x: number; y: number; width: number }) {
  const pitch = width / PER_ROW;
  return (
    <g className="borrowers" aria-hidden="true">
      {[...each].map((state, i) => (
        <g key={i} transform={`translate(${x + (i % PER_ROW) * pitch} ${y + Math.floor(i / PER_ROW) * 15})`} className={`borrower ${state}`}>
          <path d="M0 11 V3 L4 0 L8 3 V11 Z" className="house" />
          <path d="M1 2 L7 10 M7 2 L1 10" className="cross" />
        </g>
      ))}
    </g>
  );
}
