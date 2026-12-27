// The shape of engine/view.py. Every value and sentence comes from the engine.

export type LevelState = {
  paid: number;
  due: number;
  redirected: number;
  fill: number;
  short: boolean;
  text: string;
  redirected_text: string;
};

export type GateState = {
  state: "waiting" | "open" | "closed" | "cured";
  text: string;
  minimum: string;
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
};

export type Quarter = {
  quarter: number;
  period: string;
  failed: boolean;
  frames: Frame[];
  summary: string[];
};

export type Level = { id: string; name: string; plain: string };

export type Story = {
  id: string;
  title: string;
  plain: string;
  levels: Level[];
  quarters: Quarter[];
};

export type AppData = { stories: Story[] };

export type EngineReply = { ok: true; data: AppData } | { ok: false; error: string };
