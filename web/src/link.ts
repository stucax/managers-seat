import type { Game } from "./protocol";

// A game fits in the address: version, seed, economy and decisions.
// Example: #game=2~42~base~3~sL07.bQ1-3__sL12  (quarters are separated by "_", trades by ".")
// Change it when new rules would make an old game play out differently.
const VERSION = "2";
const PREFIX = "#game=";
const CODE: Record<string, string> = { "sell:": "s", "buy:": "b" };

export function toHash({ seed, scenario, history }: Game): string {
  const quarters = history.map((actions) =>
    actions.map((action) => action.replace(/^(sell:|buy:)/, (kind) => CODE[kind]!)).join("."),
  );
  // The number of quarters tells "nothing decided yet" from "one quarter without trades".
  return PREFIX + [VERSION, seed, scenario, history.length, quarters.join("_")].join("~");
}

/** Null when there is no game in the address. The engine checks everything else. */
export function fromHash(hash: string): Game | "broken" | null {
  if (!hash.startsWith(PREFIX)) return null;
  const [version, seed, scenario, count, text, ...rest] = hash.slice(PREFIX.length).split("~");
  if (version !== VERSION || !scenario || text === undefined || rest.length) return "broken";
  if (!/^\d{1,9}$/.test(seed!) || !/^\d{1,2}$/.test(count!) || !/^[\w.-]*$/.test(text)) return "broken";
  const quarters = Number(count) === 0 ? [] : text.split("_");
  if (quarters.length !== Number(count)) return "broken";
  const history = quarters.map((quarter) =>
    quarter === "" ? [] : quarter.split(".").map((t) => (t[0] === "s" ? "sell:" : t[0] === "b" ? "buy:" : "") + t.slice(1)),
  );
  return { seed: Number(seed), scenario, history };
}

/** Keep the game in the address, so that reloading the page does not lose it. */
export function remember(game: Game | null) {
  history.replaceState(null, "", game ? toHash(game) : location.pathname + location.search);
}
