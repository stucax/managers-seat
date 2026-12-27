// The shape of engine/view.py. Every value and sentence comes from the engine.

export type LevelState = {
  paid: number;
  due: number;
  redirected: number;
  fill: number;
  short: boolean;
  text: string;
  redirected_text: string;
  mood: "waiting" | "happy" | "worried";
  why: number[]; // frames of this quarter that explain it
};

export type GateState = {
  state: "waiting" | "open" | "closed" | "cured";
  text: string;
  minimum: string;
  per_100: string;
  why: number[];
};

export type Detail = {
  title: string;
  plain: string;
  formula: string;
  worked: string[];
  inputs: { label: string; value: string }[];
};

export type Frame = {
  kind: "collect" | "payment" | "test" | "kept";
  stage: "interest" | "principal";
  focus: string | null;
  text: string;
  cash_text: string;
  flow: number;
  levels: Record<string, LevelState>;
  gates: Record<string, GateState>;
  diverted: boolean;
  amount: number;
  detail: Detail | null;
};

export type Quarter = {
  quarter: number;
  period: string;
  failed: boolean;
  borrowers: { each: string; text: string }; // one letter per loan: p pays, s stopped, g gone
  frames: Frame[];
  summary: string[];
  table: { label: string; value: number; text: string }[];
};

export type Level = { id: string; name: string; plain: string; role: string };

export type Story = {
  id: string;
  title: string;
  plain: string;
  levels: Level[];
  quarters: Quarter[];
};

export type TourStep = { story: string; quarter: number; frame: number; text: string; seconds: number };

export type Scenario = { id: string; name: string; plain: string; rate: string };

export type AppData = { stories: Story[]; tour: TourStep[]; scenarios: Scenario[] };

// The game. See engine/play.py.

export type Game = { seed: number; scenario: string; history: string[][] }; // decisions, one list per quarter

export type GameRequest =
  | ({ kind: "screen" | "report" } & Game)
  | ({ kind: "draft"; actions: string[] } & Game)
  | { kind: "example" }
  | { kind: "check"; portfolio: string; settings: DealSettings; sells: SellForm[]; buys: BuyForm[] };

export type Meter = {
  id: string;
  label: string;
  text: string;
  state: "good" | "warn" | "bad";
  word: string;
  plain: string;
};

export type LoanRow = {
  id: string;
  name: string;
  sector: string;
  rating: string;
  risk: number; // 0 stopped paying, 1 low to 5 very high
  risk_text: string;
  size: string;
  pays: string;
  price: string;
  flag: "" | "stopped" | "bad" | "worse" | "good" | "better";
  flag_text: string;
  attention: boolean;
  gain: string;
  danger: string;
  news: "good" | "bad" | "";
  headline: string;
  arrival?: string; // only for loans on offer
  pro: { margin: string; price: string; life: string; score: string; moved?: string; settles?: string };
};

type TestState = { id: string; value: string; cushion: string; state: "good" | "warn" | "bad" };
export type ComplianceRow = TestState & { group: string; name: string; limit: string; detail: Detail };
export type ComplianceAfter = TestState & { verdict: "same" | "better" | "worse" };
export type SimpleRule = TestState & { name: string; limit: string; plain: string };

export type Draft = {
  effects: { id: string; label: string; before: string; after: string; verdict: "" | "same" | "better" | "worse" }[];
  trades: { id: string; text: string }[];
  compliance: ComplianceAfter[];
  warning: string;
};

export type Screen = {
  scenario_name: string;
  quarter: number;
  quarters: number;
  can_buy: boolean;
  meters: Meter[];
  compliance: ComplianceRow[]; // professional view
  rules: SimpleRule[]; // the quality tests, in everyday words
  news: { tone: "good" | "bad"; text: string }[];
  news_guide: string;
  loans: LoanRow[];
  offers: LoanRow[];
  levels: Level[];
  last: Quarter | null;
  end: { title: string; irr_text: string; irr_plain: string;
    lines: string[];
    people: { id: string; name: string; mood: "happy" | "worried"; text: string }[];
  } | null;
};

export type ToldDecision = { what: string; effect: string; why: string; after: string };

export type Report = {
  verdict: string;
  table: { name: string; irr: string; received: string; lenders: string; safe: boolean }[];
  manager: string;
  best: ToldDecision | null;
  costliest: ToldDecision | null;
  note: string;
  delay: string;
};

// The trade checker. See engine/checker.py. The form is sent as it was typed.

export type SellForm = { id: string; price: string; par: string };
export type BuyForm = {
  company: string;
  sector: string;
  rating: string;
  par: string;
  margin: string;
  price: string;
  life: string;
  days: string;
  score?: string;
};
export type DealSettings = {
  cash: string;
  euribor: string;
  reinvestment: string;
  classes: { name: string; balance: string; margin: string; oc: string; ic: string }[];
  limits: Record<"ccc" | "issuer" | "sector" | "score" | "margin" | "life" | "companies", string>;
};
export type Example = {
  portfolio: string;
  settings: DealSettings;
  refused: { sells: SellForm[]; buys: BuyForm[] };
  accepted: { sells: SellForm[]; buys: BuyForm[] };
};
export type CheckRow = ComplianceRow & { after: string; verdict: "same" | "better" | "worse" };
export type Check = {
  verdict: "none" | "yes" | "warn" | "no";
  title: string;
  reasons: string[];
  kept: string[];
  lines: string[];
  rows: CheckRow[];
  cash: { before: string; after: string };
  par: string;
  interest: string;
  wait: { text: string; others: { days: string; text: string }[] } | null;
  summary: string;
  notes: string[];
  own_scores: boolean;
  positions: { id: string; name: string; price: string; text: string }[];
  note: string;
};

export type GameReply = { ok: true; screen?: Screen; draft?: Draft; report?: Report; example?: Example; check?: Check } | { ok: false; error: string };

export type FromWorker =
  | { type: "ready"; data: AppData }
  | { type: "failed"; error: string }
  | { type: "answer"; id: number; reply: GameReply };
