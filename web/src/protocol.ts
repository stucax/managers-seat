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

export type AppData = { stories: Story[]; tour: TourStep[] };

export type EngineReply = { ok: true; data: AppData } | { ok: false; error: string };
