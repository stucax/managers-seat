import { useEffect, useRef, useState } from "react";
import { ChallengeList, ChallengePage, challengeInHash } from "./Challenge";
import { Delays, studyInHash } from "./Delays";
import { Desk } from "./Desk";
import { fromHash, remember } from "./link";
import { Payout } from "./Payout";
import { Report } from "./Report";
import { useStored } from "./stored";
import { at, Building, type Sign } from "./Town";
import type { Game as GameState, GameReply, GameRequest, Scenario, Screen } from "./protocol";

export type Ask = (request: GameRequest) => Promise<GameReply>;

const BAD_LINK = "This link is not valid. It may be incomplete, or from an older version of the game.";

// The weather over three houses says how hard each economy is.
const WEATHER: Record<string, Sign[]> = {
  base: ["flag", "", ""],
  recession: ["", "storm", "down"],
  severe: ["storm", "stopped", "storm"],
};

function Weather({ economy }: { economy: string }) {
  return (
    <svg viewBox="-46 -62 92 96" className="iso" aria-hidden="true">
      {(WEATHER[economy] ?? []).map((sign, i) => {
        const [x, y] = [[0, -24], [-24, 4], [6, 4]][i]!;
        const p = at(x!, y!);
        return (
          <g key={i} transform={`translate(${p.x} ${p.y})`}>
            <Building sector={["Software", "Chemicals", "Food"][i]!} risk={sign === "stopped" ? 0 : sign ? (sign === "flag" ? 1 : 5) : 3} sign={sign} scale={1.1} />
          </g>
        );
      })}
    </svg>
  );
}

/** The seed only names a game. All the luck comes from the engine. */
const newSeed = () => Math.floor(Math.random() * 1_000_000);

export function Game({ scenarios, ask }: { scenarios: Scenario[]; ask: Ask }) {
  const [scenario, setScenario] = useState(scenarios[0]!.id);
  const [game, setGame] = useState<GameState | null>(null);
  const [screen, setScreen] = useState<Screen | null>(null);
  const [phase, setPhase] = useState<"decide" | "payout" | "end">("decide");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [study, setStudy] = useState(() => studyInHash(location.hash));
  const [challenge, setChallenge] = useState(() => challengeInHash(location.hash));
  const [opened, setOpened] = useState(false);
  const [pro, changeView] = useStored("managers-seat-pro");
  const top = useRef<HTMLDivElement>(null);

  // A new screen starts at the top, also for the keyboard and for screen readers.
  useEffect(() => {
    if (!game) return;
    scrollTo({ top: 0 });
    top.current?.focus({ preventScroll: true });
  }, [game, phase]);

  // A game in the address: continue it, or show its result.
  useEffect(() => {
    const linked = fromHash(location.hash);
    if (linked === "broken") setError(BAD_LINK);
    else if (linked) load(linked, true);
  }, []);

  async function load(next: GameState, linked = false) {
    setBusy(true);
    setError("");
    const reply = await ask({ kind: "screen", ...next });
    setBusy(false);
    if (!reply.ok) return setError(linked ? BAD_LINK : reply.error);
    setGame(next);
    setScreen(reply.screen!);
    setOpened(linked);
    setPhase(linked ? (reply.screen!.end ? "end" : "decide") : next.history.length ? "payout" : "decide");
    remember(next);
  }

  const start = (seed: number, economy = scenario) => load({ seed, scenario: economy, history: [] });

  function leave() {
    setGame(null);
    setScreen(null);
    remember(null);
  }

  if (study) return <Delays onLeave={() => setStudy(false)} />;

  function openStudy() {
    setChallenge(null);
    setStudy(true);
  }

  if (challenge) {
    return (
      <ChallengePage
        key={challenge}
        id={challenge}
        onOpen={setChallenge}
        onStudy={openStudy}
        onLeave={() => setChallenge(null)}
      />
    );
  }

  if (!game || !screen) {
    return (
      <main className="start">
        <h2>Take the manager's seat</h2>
        <p className="lead">
          Sell the loans that worry you, buy better ones. Earn for the owners without the lenders losing money.
        </p>
        <fieldset className="economies">
          <legend>Choose the economy</legend>
          {scenarios.map((s) => (
            <label key={s.id}>
              <input type="radio" name="scenario" checked={s.id === scenario} onChange={() => setScenario(s.id)} />
              <Weather economy={s.id} />
              <strong>{s.name}</strong>
              <span>{s.rate}</span>
            </label>
          ))}
        </fieldset>
        <label className="tick">
          <input type="checkbox" checked={pro} onChange={changeView} />
          <span>Professional view: OC, IC and portfolio tests</span>
        </label>
        <div className="controls">
          <button type="button" className="primary" disabled={busy} onClick={() => start(newSeed())}>
            {busy ? "Preparing…" : "Start"}
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        <ChallengeList onOpen={setChallenge} onStudy={openStudy} />
      </main>
    );
  }

  return (
    <div ref={top} tabIndex={-1} className="game" aria-label={`Quarter ${screen.quarter} of ${screen.quarters}`}>
      <div className="view">
        <button type="button" className="link" onClick={changeView}>
          {pro ? "Simple view" : "Professional view"}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {phase === "payout" ? (
        <Payout
          key={game.history.length}
          quarter={screen.last!}
          quarters={screen.quarters}
          levels={screen.levels}
          pro={pro}
          first={game.history.length === 1}
          next={screen.end ? "See the result" : "Next decision"}
          onDone={() => setPhase(screen.end ? "end" : "decide")}
        />
      ) : phase === "end" ? (
        <Report
          screen={screen}
          opened={opened}
          pro={pro}
          busy={busy}
          ask={() => ask({ kind: "report", ...game })}
          onAgain={() => start(game.seed, game.scenario)}
          onNew={leave}
        />
      ) : (
        <Desk
          key={game.history.length}
          screen={screen}
          busy={busy}
          pro={pro}
          draft={(actions) => ask({ kind: "draft", ...game, actions })}
          onConfirm={(actions) => load({ ...game, history: [...game.history, actions] })}
          onLeave={leave}
        />
      )}
    </div>
  );
}
