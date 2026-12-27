import { Person } from "./Figures";
import { at, Box, Building } from "./Town";

export type Mode = "home" | "learn" | "investors" | "play" | "check";

const DOORS: { to: Mode; title: string; line: string; box: string; scene: () => React.JSX.Element }[] = [
  { to: "learn", title: "See how a CLO works", line: "90 seconds. Follow the money.", box: "-130 -98 260 212", scene: Steps },
  { to: "play", title: "Play the manager", line: "80 loans, 12 quarters, your decisions.", box: "-104 -96 208 170", scene: Street },
  { to: "check", title: "Check a trade", line: "Would it pass the deal's tests?", box: "-98 -84 196 160", scene: Gate },
];

export function Home({ onOpen }: { onOpen: (mode: Mode) => void }) {
  return (
    <main className="home">
      <p className="lead">A CLO borrows from investors and lends to companies. Someone has to choose the loans.</p>
      <ul className="doors">
        {DOORS.map(({ to, title, line, box, scene: Scene }) => (
          <li key={to}>
            <button type="button" className="door" onClick={() => onOpen(to)}>
              <svg className="iso" viewBox={box} aria-hidden="true">
                <Scene />
              </svg>
              <strong>{title}</strong>
              <span>{line}</span>
            </button>
          </li>
        ))}
      </ul>
      <p>
        <button type="button" className="link" onClick={() => onOpen("investors")}>
          Who invests in CLOs?
        </button>
      </p>
    </main>
  );
}

const STEPS = ["A", "C", "E", "equity"];

/** Water running down four steps, with someone waiting on each. */
function Steps() {
  return (
    <>
      {STEPS.map((id, i) => {
        const [y, z] = [-40 + i * 22, 45 - i * 22];
        const feet = at(38, y + 13, z);
        return (
          <g key={id} className={`who-${id}`}>
            <Box x={-45} y={y} z={z - 22} w={100} d={22} h={22} />
            <Box x={-32} y={y} z={z - 22} w={20} d={22.5 - (i === 3 ? 6 : 0)} h={22.5} className="water" />
            <Person id={id} x={feet.x} y={feet.y} mood={i === 3 ? "waiting" : "happy"} active={false} />
          </g>
        );
      })}
    </>
  );
}

function Street() {
  const spots = [
    { x: -52, y: -36, sector: "Software", risk: 2, sign: "" },
    { x: -8, y: -36, sector: "Food", risk: 1, sign: "flag" },
    { x: -52, y: 8, sector: "Chemicals", risk: 5, sign: "storm" },
    { x: -8, y: 8, sector: "Healthcare", risk: 3, sign: "" },
  ] as const;
  return (
    <>
      <Box x={-60} y={-44} z={-8} w={110} d={92} h={8} className="island" />
      {spots.map((s) => {
        const p = at(s.x, s.y);
        return (
          <g key={s.sector} transform={`translate(${p.x} ${p.y})`}>
            <Building sector={s.sector} risk={s.risk} sign={s.sign} person={s.sign !== ""} scale={1.7} />
          </g>
        );
      })}
    </>
  );
}

/** A trade in front of an open gate. */
function Gate() {
  const manager = at(34, 34);
  const loan = at(-46, -8);
  return (
    <>
      <Box x={-56} y={-34} z={-8} w={112} d={78} h={8} className="island" />
      <g transform={`translate(${loan.x} ${loan.y})`}>
        <Building sector="Telecoms" risk={2} scale={1.6} />
      </g>
      <Box x={6} y={-26} w={6} d={6} h={48} className="post" />
      <Box x={6} y={-26} z={36} w={6} d={60} h={12} className="passed" />
      <Box x={6} y={30} w={6} d={6} h={48} className="post" />
      <Person id="manager" x={manager.x} y={manager.y} mood="happy" active={false} />
    </>
  );
}
