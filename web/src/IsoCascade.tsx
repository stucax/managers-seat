import type { ReactNode } from "react";
import { GATE_WORD, Part, rowsOf, trace, type CascadeProps, type Row } from "./Cascade";
import { gateName } from "./Explain";
import { Person } from "./Figures";
import type { Frame, GateState, Level } from "./protocol";

/*
 * A trial: the same cascade as a flight of steps with water, seen from above.
 * It reads the same frames as the flat drawing, so both always show the same values.
 *
 * x runs down to the right (along a step), y down to the left (down the steps), z is up.
 */
const WIDTH = 480;
const ORIGIN = { x: 222, y: 174 };
const COS = 0.866;
const LENGTH = 130; // of a step
const CHANNEL = 24; // centre of the stream on a step
const STREAM = 38;
const HEAD = 30; // the town stands this much above the first step
const SIZE = { level: { depth: 20, drop: 45 }, gate: { depth: 14, drop: 28 } };
const TANK = { x: 51, y: 3, length: 42, depth: 14, height: 34 };
const PERSON = 112;
const PLOT = 13; // of one borrower
const TOWN = { columns: 10, rows: 8, x: -10 - 10 * 13, y: -78 };

const at = (x: number, y: number, z = 0) => ({ x: ORIGIN.x + (x - y) * COS, y: ORIGIN.y + (x + y) / 2 - z });
const path = (...corners: [number, number, number][]) =>
  corners.map((c, i) => `${i ? "L" : "M"}${at(...c).x.toFixed(1)} ${at(...c).y.toFixed(1)}`).join(" ");
const shape = (...corners: [number, number, number][]) => `${path(...corners)} Z`;

type Box = { x: number; y: number; z: number; length: number; depth: number; height: number };

/** The three visible faces of a block. z is its top. */
function Block({ x, y, z, length, depth, height }: Box) {
  const [r, f, b] = [x + length, y + depth, z - height];
  return (
    <>
      <path d={shape([x, f, z], [r, f, z], [r, f, b], [x, f, b])} className="front" />
      <path d={shape([r, y, z], [r, f, z], [r, f, b], [r, y, b])} className="side" />
      <path d={shape([x, y, z], [r, y, z], [r, f, z], [x, f, z])} className="roof" />
    </>
  );
}

/** Draw flat things on a face. Inside, x runs along the step, and y forwards or down. */
function On({ face, x, y, z, children }: { face: "roof" | "front" | "side"; x: number; y: number; z: number; children: ReactNode }) {
  const p = at(x, y, z);
  const [across, down] = face === "roof" ? [[COS, 0.5], [-COS, 0.5]] : face === "front" ? [[COS, 0.5], [0, 1]] : [[-COS, 0.5], [0, 1]];
  return <g transform={`matrix(${[...across!, ...down!, p.x, p.y].join(" ")})`}>{children}</g>;
}

function Water({ flow, length, live }: { flow: number; length: number; live: boolean }) {
  const share = flow > 0.0005 ? Math.max(0.08, flow) : 0;
  return (
    <>
      <rect x={CHANNEL - STREAM / 2} y={0} width={STREAM} height={length} className="money stream" style={{ transform: `scaleX(${share})`, transformOrigin: `${CHANNEL}px 0` }} />
      {live && share > 0 && <line x1={CHANNEL} x2={CHANNEL} y1={0} y2={length} className="ripple" />}
    </>
  );
}

type Step = Row & { y: number; z: number; depth: number; drop: number };

export function IsoCascade({ levels, frames, borrowers, index, moving, detailed, onSelect }: CascadeProps) {
  const rows = rowsOf(levels);
  const frame = frames[index]!;
  const { reached, arriving, returns } = trace(rows, frames, index);

  let [y, z] = [0, 0];
  const steps: Step[] = rows.map((row) => {
    const step = { ...row, y, z, ...SIZE[row.kind] };
    y += step.depth;
    z -= step.drop;
    return step;
  });
  const end = steps.at(-1)!;
  const height = at(LENGTH, end.y + end.depth, end.z - end.drop).y + 8;
  const cash = frames.find((f) => f.stage === frame.stage)!.cash_text;
  const source = frame.stage === "interest" ? "Interest" : "Loan money";
  const classA = steps.find((s) => s.id === "A")!;

  return (
    <svg className={moving ? "cascade iso moving" : "cascade iso"} viewBox={`0 0 ${WIDTH} ${height}`} role="group" aria-label="The cascade, from the first to be paid to the last">
      <Part label={borrowers.text} className="" area={{ x: 14, y: 0, width: WIDTH - 28, height: 20 }} onSelect={() => onSelect({ kind: "term", id: "default" })}>
        <text x={WIDTH / 2} y={13} textAnchor="middle">{borrowers.text}</text>
        <Town each={borrowers.each} />
      </Part>

      {[...returns].map(([id, live]) => {
        const g = steps.find((s) => s.id === id && s.kind === "gate")!;
        const from = g.y + g.depth / 2;
        const to = classA.y + classA.depth / 2;
        const d = path([4, from, g.z + 5], [-18, from, g.z + 5], [-18, from, classA.z + 14], [-18, to, classA.z + 14], [6, to, classA.z + 14]);
        return (
          <g key={id}>
            <path d={d} className="return-wall" />
            <path d={d} className="return" />
            {live && <path d={d} className="ripple" fill="none" />}
          </g>
        );
      })}

      <Part label={`${source}: ${cash} comes in`} className="" area={{ x: 318, y: 92, width: 160, height: 42 }} onSelect={() => onSelect({ kind: "inflow" })}>
        <Block x={-10} y={-20} z={HEAD} length={58} depth={20} height={HEAD} />
        <On face="roof" x={0} y={-20} z={HEAD}>
          <rect x={-10} y={3} width={CHANNEL + STREAM / 2 + 10} height={17} className="money" />
        </On>
        <On face="front" x={0} y={0} z={HEAD}>
          <Water flow={1} length={HEAD} live={reached === 0} />
        </On>
        <text x={322} y={108} className="inflow">{source}</text>
        <text x={322} y={125}>{cash} comes in</text>
      </Part>

      {steps.map((step, i) => {
        const level = step.kind === "level" ? levels.find((l) => l.id === step.id)! : null;
        const next = arriving[i + 1] ?? 0;
        const base = (
          <>
            <Block x={0} y={step.y} z={step.z} length={LENGTH} depth={step.depth} height={step.drop} />
            <On face="roof" x={0} y={step.y} z={step.z}>
              <Water flow={arriving[i]!} length={step.depth} live={i === reached} />
            </On>
            <On face="front" x={0} y={step.y + step.depth} z={step.z}>
              <Water flow={next} length={step.drop} live={i + 1 === reached} />
            </On>
          </>
        );
        return level ? (
          <TankStep key={step.id} step={step} level={level} frame={frame} onSelect={onSelect}>{base}</TankStep>
        ) : (
          <GateStep key={`gate-${step.id}`} step={step} gate={frame.gates[step.id]!} active={frame.focus === step.id && frame.kind === "test"} detailed={detailed} onSelect={onSelect}>{base}</GateStep>
        );
      })}
    </svg>
  );
}

function TankStep({ step, level, frame, onSelect, children }: { step: Step; level: Level; frame: Frame; onSelect: CascadeProps["onSelect"]; children: ReactNode }) {
  const state = frame.levels[level.id]!;
  const active = frame.focus === level.id && frame.kind === "payment";
  const label = at(LENGTH, step.y, step.z);
  const feet = at(PERSON, step.y + 11, step.z);
  const [x, y, top] = [TANK.x, step.y + TANK.y, step.z + TANK.height];
  const [r, f] = [x + TANK.length, y + TANK.depth];
  const grow = { transform: `scaleY(${state.fill})`, transformOrigin: `0 ${TANK.height}px` };
  return (
    <Part
      label={[level.name, state.text, state.redirected_text].filter(Boolean).join(", ")}
      className={`tank who-${level.id}${active ? " active" : ""}`}
      area={{ x: label.x + 3, y: label.y - 5, width: WIDTH - label.x - 3, height: 50 }}
      onSelect={() => onSelect({ kind: "level", id: level.id })}
    >
      {children}
      {active && frame.amount > 0 && (
        <On face="roof" x={0} y={step.y} z={step.z}>
          <rect x={CHANNEL} y={7} width={TANK.x - CHANNEL} height={6} className="money" />
        </On>
      )}
      <path d={shape([x, y, step.z], [r, y, step.z], [r, y, top], [x, y, top])} className="glass" />
      <g className="filling" style={{ opacity: state.fill > 0 ? 1 : 0 }}>
        <On face="front" x={x} y={f} z={top}>
          <rect width={TANK.length} height={TANK.height} className="money level" style={grow} />
        </On>
        <On face="side" x={r} y={y} z={top}>
          <rect width={TANK.depth} height={TANK.height} className="money dark level" style={grow} />
        </On>
        <path
          d={shape([x, y, step.z], [r, y, step.z], [r, f, step.z], [x, f, step.z])}
          className="money light level"
          style={{ transform: `translateY(${-state.fill * TANK.height}px)` }}
        />
      </g>
      <path d={shape([x, f, step.z], [r, f, step.z], [r, f, top], [x, f, top])} className="glass" />
      <path d={shape([r, y, step.z], [r, f, step.z], [r, f, top], [r, y, top])} className="glass" />
      <path d={shape([x, y, top], [r, y, top], [r, f, top], [x, f, top])} className="rim" />
      <Person id={level.id} x={feet.x} y={feet.y} mood={state.mood} active={active} />
      <text x={label.x + 8} y={label.y + 9} className="name">{level.name}</text>
      <text x={label.x + 8} y={label.y + 25} className={!state.text ? "note role" : state.short ? "amount short" : "amount"}>
        {state.text || level.role}
      </text>
      {(state.redirected_text || state.short) && (
        <text x={label.x + 8} y={label.y + 40} className="note">{state.redirected_text || "not paid in full"}</text>
      )}
    </Part>
  );
}

function GateStep({ step, gate, active, detailed, onSelect, children }: { step: Step; gate: GateState; active: boolean; detailed: boolean; onSelect: CascadeProps["onSelect"]; children: ReactNode }) {
  const closed = gate.state === "closed";
  const early = step.id === "Reinvestment";
  const name = gateName(step.id, detailed);
  const word = early && closed ? "Goes off" : early && gate.state === "open" ? "Quiet" : GATE_WORD[gate.state];
  const label = at(LENGTH, step.y, step.z);
  const front = step.y + step.depth - 4;
  const [low, high] = [2, CHANNEL * 2 - 2];
  const post = (x: number) => <Block x={x - 2} y={front} z={step.z + 34} length={4} depth={4} height={34} />;
  return (
    <Part
      label={[name, gate.text && `${gate.text}, ${gate.minimum}`, word].filter(Boolean).join(", ")}
      className={`gate ${gate.state}${active ? " active" : ""}`}
      area={{ x: label.x + 3, y: label.y - 5, width: WIDTH - label.x - 3, height: 34 }}
      onSelect={() => onSelect({ kind: "gate", id: step.id })}
    >
      {children}
      <g className="posts">{post(low)}</g>
      {/* Open: the board is up and the water runs under it. */}
      <g className="board" style={{ transform: `translateY(${closed ? 0 : -18}px)` }}>
        <path d={shape([low, front + 2, step.z], [high, front + 2, step.z], [high, front + 2, step.z + 16], [low, front + 2, step.z + 16])} className="leaf" />
      </g>
      <g className="posts">{post(high)}</g>
      <text x={label.x + 8} y={label.y + 9} className="name">
        {name}
        <tspan dx={8} className="note">{word}</tspan>
      </text>
      {detailed && gate.text && <text x={label.x + 8} y={label.y + 25} className="amount">{`${gate.text} (${gate.minimum})`}</text>}
    </Part>
  );
}

/** One house per borrower. A repaid loan leaves an empty plot. */
function Town({ each }: { each: string }) {
  const length = TOWN.columns * PLOT;
  const depth = TOWN.rows * PLOT;
  return (
    <g className="town" aria-hidden="true">
      <Block x={TOWN.x} y={TOWN.y} z={HEAD} length={length} depth={depth} height={8} />
      {[...each].map((state, i) => {
        const x = TOWN.x + (i % TOWN.columns) * PLOT + 2;
        const y = TOWN.y + Math.floor(i / TOWN.columns) * PLOT + 2;
        const [r, f, wall] = [x + 8, y + 8, HEAD + 9];
        const tip: [number, number, number] = [x + 4, y + 4, HEAD + 14];
        const plot = <path d={shape([x, y, HEAD], [r, y, HEAD], [r, f, HEAD], [x, f, HEAD])} className="plot" />;
        return (
          <g key={i} className={`home ${state}`}>
            {state === "g" ? plot : (
              <>
                <Block x={x} y={y} z={wall} length={8} depth={8} height={9} />
                <path d={shape([x, f, wall], [r, f, wall], tip)} className="tiles" />
                <path d={shape([r, y, wall], [r, f, wall], tip)} className="tiles shade" />
                {state === "s" && <path d={`${path([x, f, HEAD + 14], [r, y, HEAD])} ${path([x, y, HEAD + 9], [r, f, HEAD + 7])}`} className="stop" />}
              </>
            )}
          </g>
        );
      })}
    </g>
  );
}
