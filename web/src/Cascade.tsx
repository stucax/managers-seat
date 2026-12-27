import type { ReactNode } from "react";
import { gateName, type Topic } from "./Explain";
import { Borrowers, Person } from "./Figures";
import type { Frame, GateState, Level, Quarter } from "./protocol";

// Drawing units. The drawing is narrow so that its text stays readable on a phone.
const WIDTH = 480;
const CHANNEL = 200; // centre of the main pipe
const PIPE = 46;
const STREAM = 38; // width of the stream when all the cash is there
const TANK = { x: 254, width: 54, height: 44 };
const PERSON = 328; // centre of the figure beside each tank
const LABEL = 348;
const RETURN = 18; // the pipe that takes redirected cash back up
const FUNNEL = 78; // where the cash enters, below the borrowers
const TOP = FUNNEL + 24;

export type Row = { id: string; kind: "level" | "gate" };

// Where each gate sits: right after this level.
const GATE_AFTER: Record<string, string[]> = {
  B: ["A/B"],
  C: ["C"],
  D: ["D"],
  E: ["E", "Reinvestment"],
};

type Placed = Row & { y: number };

/** Levels and gates, in the order the cash meets them. */
export const rowsOf = (levels: Level[]): Row[] =>
  levels.flatMap((level) => [
    { id: level.id, kind: "level" as const },
    ...(GATE_AFTER[level.id] ?? []).map((id) => ({ id, kind: "gate" as const })),
  ]);

function layout(levels: Level[]): { rows: Placed[]; height: number } {
  let y = TOP;
  const rows = rowsOf(levels).map((row) => {
    const middle = y + (row.kind === "level" ? 28 : 22);
    y += row.kind === "level" ? 58 : 46;
    return { ...row, y: middle };
  });
  return { rows, height: y + 4 };
}

/** How far down the cash has come, how much arrives at each row, and what was sent back up. */
export function trace(rows: Row[], frames: Frame[], index: number) {
  const frame = frames[index]!;
  const rowOf = (id: string | null, kind: Row["kind"]) => rows.findIndex((row) => row.id === id && row.kind === kind);
  const after: (number | undefined)[] = rows.map(() => undefined);
  const returns = new Map<string, boolean>(); // by gate; true while it is happening
  let reached = -1;
  let gate: string | null = null;
  frames.slice(0, index + 1).forEach((f, i) => {
    if (f.stage !== frame.stage) return;
    if (f.kind === "test") gate = f.focus;
    if (f.diverted && gate) {
      returns.set(gate, i === index);
      after[reached] = f.flow;
    } else if (f.focus) {
      const isGate = f.kind === "test" || f.focus === "Reinvestment";
      reached = Math.max(reached, rowOf(f.focus, isGate ? "gate" : "level"));
      after[reached] = f.flow;
    }
  });
  let flow = 1;
  const arriving = rows.map((_, i) => {
    const here = i <= reached ? flow : 0;
    flow = after[i] ?? flow;
    return here;
  });
  return { reached, arriving, returns };
}

const width = (flow: number) => (flow > 0.0005 ? Math.max(3, flow * STREAM) : 0);

export type CascadeProps = {
  levels: Level[];
  frames: Frame[];
  borrowers: Quarter["borrowers"];
  index: number;
  moving: boolean;
  detailed: boolean;
  onSelect: (topic: Topic) => void;
};

/** A part of the drawing that opens its explanation, by mouse or keyboard. */
export function Part(props: {
  label: string;
  className: string;
  area: { x: number; y: number; width: number; height: number };
  onSelect: () => void;
  children: ReactNode;
}) {
  return (
    <g
      role="button"
      tabIndex={0}
      aria-label={`${props.label}. Explain`}
      className={`part ${props.className}`}
      onClick={(event) => {
        event.currentTarget.focus();
        props.onSelect();
      }}
      onKeyDown={(event) => {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        props.onSelect();
      }}
    >
      <rect {...props.area} className="hit" />
      {props.children}
    </g>
  );
}

export function Cascade({ levels, frames, borrowers, index, moving, detailed, onSelect }: CascadeProps) {
  const { rows, height } = layout(levels);
  const frame = frames[index]!;
  const { reached, arriving, returns } = trace(rows, frames, index);
  const yOf = (id: string, kind: Row["kind"]) => rows.find((row) => row.id === id && row.kind === kind)!.y;
  const segments = rows.map((row, i) => ({ from: i === 0 ? TOP - 14 : rows[i - 1]!.y, to: row.y, flow: arriving[i]!, live: i === reached }));
  const inflow = `${frame.stage === "interest" ? "Interest" : "Loan money"}: ${frames.find((f) => f.stage === frame.stage)!.cash_text} comes in`;
  const aY = yOf("A", "level");

  return (
    <svg className={moving ? "cascade moving" : "cascade"} viewBox={`0 0 ${WIDTH} ${height}`} role="group" aria-label="The cascade, from the first to be paid to the last">
      <defs>
        <pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" className="hatch-ground" />
          <line x1="0" y1="0" x2="0" y2="6" className="hatch-line" />
        </pattern>
      </defs>

      <Part label={borrowers.text} className="" area={{ x: 14, y: 0, width: WIDTH - 28, height: 50 }} onSelect={() => onSelect({ kind: "term", id: "default" })}>
        <text x={WIDTH / 2} y={13} textAnchor="middle">
          {borrowers.text}
        </text>
        <Borrowers each={borrowers.each} x={22} y={20} width={WIDTH - 40} />
      </Part>
      <Part label={inflow} className="" area={{ x: 70, y: FUNNEL - 25, width: 260, height: 24 }} onSelect={() => onSelect({ kind: "inflow" })}>
        <text x={CHANNEL} y={FUNNEL - 9} textAnchor="middle" className="inflow">
          {inflow}
        </text>
      </Part>
      <path d={`M${CHANNEL - 40} ${FUNNEL} L${CHANNEL - PIPE / 2} ${TOP - 6} M${CHANNEL + 40} ${FUNNEL} L${CHANNEL + PIPE / 2} ${TOP - 6}`} className="wall" />
      <rect x={CHANNEL - STREAM / 2} y={FUNNEL + 2} width={STREAM} height={TOP - FUNNEL - 8} className="money" />

      {[-1, 1].map((side) => (
        <line
          key={side}
          x1={CHANNEL + (side * PIPE) / 2}
          x2={CHANNEL + (side * PIPE) / 2}
          y1={TOP - 6}
          y2={rows.at(-1)!.y + 12}
          className="wall"
        />
      ))}

      {segments.map((s, i) => {
        const w = width(s.flow);
        return (
          <g key={i}>
            <rect
              x={CHANNEL - STREAM / 2}
              y={s.from}
              width={STREAM}
              height={s.to - s.from}
              className="money stream"
              style={{ transform: `scaleX(${w / STREAM})`, transformOrigin: `${CHANNEL}px 0` }}
            />
            {s.live && w > 0 && <line x1={CHANNEL} x2={CHANNEL} y1={s.from} y2={s.to} className="ripple" />}
          </g>
        );
      })}

      {rows.map((row) =>
        row.kind === "level" ? (
          <Tank key={row.id} row={row} level={levels.find((l) => l.id === row.id)!} frame={frame} onSelect={onSelect} />
        ) : (
          <Gate key={`gate-${row.id}`} row={row} gate={frame.gates[row.id]!} active={frame.focus === row.id && frame.kind === "test"} detailed={detailed} onSelect={onSelect} />
        ),
      )}

      {[...returns].map(([id, live]) => {
        const y = yOf(id, "gate") - 20;
        const d = `M${CHANNEL - PIPE / 2} ${y} H${RETURN} V${aY - 14} H${CHANNEL - PIPE / 2 - 4}`;
        return (
          <g key={id}>
            <path d={d} className="return-wall" />
            <path d={d} className="return" />
            {live && <path d={d} className="ripple" fill="none" />}
            <path d={`M${CHANNEL - PIPE / 2 - 12} ${aY - 22} l12 8 l-12 8 z`} className="arrow" />
          </g>
        );
      })}
    </svg>
  );
}

function Tank({ row, level, frame, onSelect }: { row: Placed; level: Level; frame: Frame; onSelect: CascadeProps["onSelect"] }) {
  const state = frame.levels[level.id]!;
  const active = frame.focus === level.id && frame.kind === "payment";
  const top = row.y - TANK.height / 2;
  return (
    <Part
      label={[level.name, state.text, state.redirected_text].filter(Boolean).join(", ")}
      className={active ? "tank active" : "tank"}
      area={{ x: TANK.x - 6, y: top - 5, width: WIDTH - TANK.x, height: TANK.height + 11 }}
      onSelect={() => onSelect({ kind: "level", id: level.id })}
    >
      <line x1={CHANNEL + PIPE / 2} x2={TANK.x} y1={row.y - 14} y2={row.y - 14} className={active && frame.amount > 0 ? "inlet live" : "inlet"} />
      <rect
        x={TANK.x}
        y={top}
        width={TANK.width}
        height={TANK.height}
        className="money level"
        style={{ transform: `scaleY(${state.fill})`, transformOrigin: `0 ${top + TANK.height}px` }}
      />
      <path d={`M${TANK.x} ${top} V${top + TANK.height} H${TANK.x + TANK.width} V${top}`} className="wall" />
      {[0.25, 0.5, 0.75].map((mark) => (
        <line key={mark} x1={TANK.x + TANK.width - 8} x2={TANK.x + TANK.width} y1={top + TANK.height * mark} y2={top + TANK.height * mark} className="mark" />
      ))}
      <Person id={level.id} x={PERSON} y={top + TANK.height} mood={state.mood} active={active} />
      <text x={LABEL} y={row.y - 6} className="name">{level.name}</text>
      <text x={LABEL} y={row.y + 11} className={!state.text ? "note role" : state.short ? "amount short" : "amount"}>
        {state.text || level.role}
      </text>
      {(state.redirected_text || state.short) && (
        <text x={LABEL} y={row.y + 26} className="note">
          {state.redirected_text || "not paid in full"}
        </text>
      )}
    </Part>
  );
}

export const GATE_WORD = { waiting: "", open: "Open", closed: "Closed", cured: "Reopened" };

function Gate({ row, gate, active, detailed, onSelect }: { row: Placed; gate: GateState; active: boolean; detailed: boolean; onSelect: CascadeProps["onSelect"] }) {
  const closed = gate.state === "closed";
  const early = row.id === "Reinvestment";
  const half = PIPE / 2;
  const right = CHANNEL - half - 14;
  const name = gateName(row.id, detailed);
  const word = early && closed ? "Goes off" : early && gate.state === "open" ? "Quiet" : GATE_WORD[gate.state];
  return (
    <Part
      label={[name, gate.text && `${gate.text}, ${gate.minimum}`, word].filter(Boolean).join(", ")}
      className={`gate ${gate.state}${active ? " active" : ""}`}
      area={{ x: 30, y: row.y - 16, width: 268, height: 37 }}
      onSelect={() => onSelect({ kind: "gate", id: row.id })}
    >
      {[-1, 1].map((side) => {
        const hinge = CHANNEL + side * half;
        return (
          <rect
            key={side}
            x={side < 0 ? hinge : hinge - half}
            y={row.y - 4}
            width={half}
            height={8}
            className="leaf"
            style={{ transform: `rotate(${closed ? 0 : side * -82}deg)`, transformOrigin: `${hinge}px ${row.y}px` }}
          />
        );
      })}
      <text x={right} y={row.y - 1} textAnchor="end" className="name">
        {name}
      </text>
      <text x={right} y={row.y + 14} textAnchor="end" className="amount">
        {detailed && gate.text && `${gate.text} (${gate.minimum})`}
      </text>
      <text x={CHANNEL + half + 12} y={row.y + 5} className="note">{word}</text>
    </Part>
  );
}
