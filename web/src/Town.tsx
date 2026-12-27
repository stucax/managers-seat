import { Person } from "./Figures";
import type { LoanRow } from "./protocol";

/*
 * The town: every loan is a building, seen from above like the cascade.
 * x runs down to the right, y down to the left, z is up.
 */
const COS = 0.866;
export const at = (x: number, y: number, z = 0) => ({ x: (x - y) * COS, y: (x + y) / 2 - z });
type Corner = [x: number, y: number, z: number];
const shape = (...corners: Corner[]) =>
  corners.map((c, i) => `${i ? "L" : "M"}${at(...c).x.toFixed(1)} ${at(...c).y.toFixed(1)}`).join(" ") + " Z";

type BoxProps = { x: number; y: number; z?: number; w: number; d: number; h: number; className?: string };

export function Box({ x, y, z = 0, w, d, h, className }: BoxProps) {
  const [r, f, t] = [x + w, y + d, z + h];
  return (
    <g className={className}>
      <path d={shape([x, f, t], [r, f, t], [r, f, z], [x, f, z])} className="front" />
      <path d={shape([r, y, t], [r, f, t], [r, f, z], [r, y, z])} className="side" />
      <path d={shape([x, y, t], [r, y, t], [r, f, t], [x, f, t])} className="roof" />
    </g>
  );
}

const PLOT = 20; // side of one plot

const KIND: Record<string, "office" | "factory" | "shop" | "school"> = {
  Software: "office", Telecoms: "office", "Business services": "office",
  Packaging: "factory", Chemicals: "factory", Construction: "factory", Logistics: "factory",
  Food: "shop", Retail: "shop", Leisure: "shop",
  Healthcare: "school", Education: "school",
};
const TOP = { office: 27, factory: 24, shop: 16, school: 19 };

/** A row of windows on the two visible walls. */
function Windows({ x, y, w, d, z }: { x: number; y: number; w: number; d: number; z: number }) {
  return (
    <>
      <path d={shape([x + 2, y + d, z + 3], [x + w - 2, y + d, z + 3], [x + w - 2, y + d, z], [x + 2, y + d, z])} className="window" />
      <path d={shape([x + w, y + 2, z + 3], [x + w, y + d - 2, z + 3], [x + w, y + d - 2, z], [x + w, y + 2, z])} className="window" />
    </>
  );
}

/** The shape tells the kind of business, and the roof how risky the loan is. */
function Business({ sector }: { sector: string }) {
  const kind = KIND[sector] ?? "office";
  if (kind === "office") {
    return (
      <>
        <Box x={4} y={4} w={12} d={12} h={25} />
        {[5, 11, 17].map((z) => <Windows key={z} x={4} y={4} w={12} d={12} z={z} />)}
        <Box x={4} y={4} z={25} w={12} d={12} h={2} className="top" />
      </>
    );
  }
  if (kind === "factory") {
    return (
      <>
        <Box x={4} y={3} w={4} d={4} h={22} />
        <Box x={4} y={3} z={22} w={4} d={4} h={2} className="top" />
        <Box x={2} y={7} w={16} d={10} h={10} />
        <Windows x={2} y={7} w={16} d={10} z={4} />
        <Box x={2} y={7} z={10} w={16} d={10} h={2} className="top" />
      </>
    );
  }
  if (kind === "shop") {
    return (
      <>
        <Box x={3} y={3} w={14} d={12} h={12} />
        <Windows x={3} y={3} w={14} d={12} z={2} />
        <g className="top">
          <path d={shape([3, 15, 10], [17, 15, 10], [17, 19, 6], [3, 19, 6])} className="roof" />
        </g>
        <Box x={3} y={3} z={12} w={14} d={12} h={2} className="top" />
      </>
    );
  }
  const tip: Corner = [10, 10, 19];
  return (
    <>
      <Box x={3} y={3} w={14} d={14} h={10} />
      <Windows x={3} y={3} w={14} d={14} z={4} />
      <g className="top">
        <path d={shape([3, 17, 10], [17, 17, 10], tip)} className="roof" />
        <path d={shape([17, 3, 10], [17, 17, 10], tip)} className="side" />
      </g>
    </>
  );
}

export type Sign = "storm" | "flag" | "down" | "up" | "stopped" | "";

/** What the engine says about this loan, as one sign. Words repeat it wherever the loan is opened. */
export function signOf(loan: LoanRow): Sign {
  if (loan.flag === "stopped") return "stopped";
  if (loan.news === "bad") return "storm";
  if (loan.news === "good") return "flag";
  return loan.flag === "worse" ? "down" : loan.flag === "better" ? "up" : "";
}

/** The way in for the hand that shows a mood: who stands at the door. */
export const moodOf = (sign: Sign) =>
  sign === "flag" || sign === "up" ? "happy" : sign === "" ? "waiting" : "worried";

function SignMark({ sign, z }: { sign: Sign; z: number }) {
  const p = at(10, 10, z);
  return (
    <g transform={`translate(${p.x} ${p.y})`} className={`sign ${sign}`}>
      {sign === "storm" && (
        <>
          <path d="M-9 -7 a5 5 0 0 1 3 -9 a7 7 0 0 1 12 -1 a5 5 0 0 1 3 10 z" className="cloud" />
          <path d="M1 -7 l-4 6 h4 l-2 5" className="bolt" />
        </>
      )}
      {sign === "flag" && <path d="M0 2 V-16 h10 l-3 3.5 l3 3.5 h-10" className="banner" />}
      {sign === "down" && <path d="M-4 -14 h8 v5 h4 l-8 9 l-8 -9 h4 z" className="arrow-mark" />}
      {sign === "up" && <path d="M-4 0 h8 v-6 h4 l-8 -9 l-8 9 h4 z" className="arrow-mark" />}
      {sign === "stopped" && <path d="M-8 -2 L8 14 M8 -2 L-8 14" className="cross-mark" />}
    </g>
  );
}

type BuildingProps = { sector: string; risk: number; sign?: Sign; chosen?: "sell" | "buy" | ""; person?: boolean; scale?: number };

/** One building on its plot. The origin is the far corner of the plot. */
export function Building({ sector, risk, sign = "", chosen = "", person = false, scale = 1 }: BuildingProps) {
  const top = TOP[KIND[sector] ?? "office"];
  const feet = at(21, 17);
  const tag = at(10, 10, top + 6);
  return (
    <g transform={scale === 1 ? undefined : `scale(${scale})`} className={`building risk-${risk} ${chosen}`}>
      <path d={shape([0, 0, 0], [PLOT, 0, 0], [PLOT, PLOT, 0], [0, PLOT, 0])} className="ground" />
      <Business sector={sector} />
      {sign && !chosen && <SignMark sign={sign} z={sign === "stopped" ? top - 4 : top + 2} />}
      {person && (
        <g transform={`translate(${feet.x} ${feet.y}) scale(0.5)`}>
          <Person id="company" x={0} y={0} mood={moodOf(sign)} active={false} />
        </g>
      )}
      {chosen && (
        <g transform={`translate(${tag.x} ${tag.y})`} className={`tag ${chosen}`}>
          <rect x={-15} y={-12} width={30} height={14} rx={2} />
          <text y={-1.5} textAnchor="middle">{chosen === "sell" ? "SELL" : "BUY"}</text>
        </g>
      )}
    </g>
  );
}

/** One building alone, for a card. */
export function Portrait({ loan }: { loan: LoanRow }) {
  const sign = signOf(loan);
  return (
    <svg viewBox="-24 -36 50 62" className="portrait" aria-hidden="true">
      <Building sector={loan.sector} risk={loan.risk} sign={sign} person />
    </svg>
  );
}

const COLUMNS = 10;
const ROWS = 8;
const PITCH = 27;
const SHOP_PITCH = 50;
const SHOP = { x: 6, y: ROWS * PITCH + 30 };
const DESK = { x: COLUMNS * PITCH + 24, y: 4.6 * PITCH };

/** Opening loans keep their own plot, and new ones take the empty plots in order. */
function plots(loans: LoanRow[]): (LoanRow | null)[] {
  const byId = [...loans].sort((a, b) => a.id.localeCompare(b.id, "en", { numeric: true }));
  const board: (LoanRow | null)[] = Array(COLUMNS * ROWS).fill(null);
  const fresh: LoanRow[] = [];
  for (const loan of byId) {
    const place = /^L(\d+)$/.exec(loan.id);
    if (place) board[Number(place[1]) - 1] = loan;
    else fresh.push(loan);
  }
  return board.map((loan) => loan ?? fresh.shift() ?? null);
}

type TownProps = {
  loans: LoanRow[];
  offers: LoanRow[];
  open: boolean; // may still buy
  picked: string | null;
  actions: string[];
  cash: string;
  mood: "waiting" | "happy" | "worried";
  onPick: (id: string) => void;
};

export function Town({ loans, offers, open, picked, actions, cash, mood, onPick }: TownProps) {
  const chosenOf = (id: string) => (actions.includes(`sell:${id}`) ? "sell" : actions.includes(`buy:${id}`) ? "buy" : "");

  const place = (loan: LoanRow, x: number, y: number, scale: number) => {
    const p = at(x, y);
    const sign = signOf(loan);
    const told = sign !== "" || loan.arrival !== undefined;
    const label = [loan.name, loan.arrival !== undefined ? "for sale" : "your loan", loan.risk_text, loan.headline || loan.flag_text]
      .filter(Boolean).join(", ");
    return (
      <g
        key={loan.id}
        role="button"
        aria-label={label}
        aria-pressed={picked === loan.id}
        tabIndex={told || picked === loan.id ? 0 : -1} // the quiet ones are also in the list below
        className={picked === loan.id ? "place picked" : "place"}
        transform={`translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`}
        onClick={() => onPick(loan.id)}
        onKeyDown={(event) => {
          if (event.key !== "Enter" && event.key !== " ") return;
          event.preventDefault();
          onPick(loan.id);
        }}
      >
        <title>{loan.name}</title>
        <Building sector={loan.sector} risk={loan.risk} sign={sign} chosen={chosenOf(loan.id)} person={told} scale={scale} />
      </g>
    );
  };

  const city = at(0, 0);
  const office = at(DESK.x, DESK.y);
  return (
    <svg className="iso town-map" viewBox="-262 -34 528 330" role="group" aria-label="Your loans as a town, and the loans for sale in front">
      <g transform={`translate(${city.x} ${city.y})`}>
        <Box x={-6} y={-6} z={-7} w={COLUMNS * PITCH + 6} d={ROWS * PITCH + 6} h={7} className="island" />
        <Box x={SHOP.x - 6} y={SHOP.y - 6} z={-7} w={5 * SHOP_PITCH + 4} d={SHOP_PITCH + 2} h={7} className="island market" />
        <Box x={DESK.x - 6} y={DESK.y - 6} z={-7} w={62} d={62} h={7} className="island desk-island" />
      </g>

      {plots(loans).map((loan, i) => {
        const [x, y] = [(i % COLUMNS) * PITCH, Math.floor(i / COLUMNS) * PITCH];
        if (loan) return place(loan, x, y, 1);
        const p = at(x, y);
        return (
          <g key={`empty-${i}`} transform={`translate(${p.x} ${p.y})`} aria-hidden="true">
            <path d={shape([1, 1, 0], [19, 1, 0], [19, 19, 0], [1, 19, 0])} className="empty-plot" />
          </g>
        );
      })}

      {/* Your office: the cash that waits, and you. */}
      <g transform={`translate(${office.x} ${office.y})`} className="office" aria-hidden="true">
        <Box x={2} y={2} w={24} d={24} h={34} />
        {[7, 15, 23].map((z) => <Windows key={z} x={2} y={2} w={24} d={24} z={z} />)}
        <Box x={2} y={2} z={34} w={24} d={24} h={3} className="crown" />
        {[0, 1, 2].map((n) => <Box key={n} x={34} y={4} z={n * 5} w={14} d={10} h={4} className="bill" />)}
        <Person id="manager" x={at(26, 42).x} y={at(26, 42).y} mood={mood} active={false} />
      </g>
      <g className="map-label" aria-hidden="true">
        <text x={office.x + 2} y={office.y + 72} textAnchor="middle">You, with {cash}</text>
        <text x={-256} y={204}>{open ? "For sale" : "Market closed"}</text>
      </g>

      {offers.map((loan, i) => place(loan, SHOP.x + i * SHOP_PITCH, SHOP.y, 1.75))}
    </svg>
  );
}
