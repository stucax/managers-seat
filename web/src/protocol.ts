export type EngineInfo = {
  engine: string;
  python: string;
  numpy: string;
  seed: number;
  sample: number[];
};

export type EngineRequest = { seed: number };

export type EngineReply =
  | { ok: true; info: EngineInfo }
  | { ok: false; error: string };
