// The searches that the game plays: the 4 of 16 recordings in which Claude finds the dog. The other
// 12 stay in runs/ and are not in the build. Each one is its own small file, and the page loads only
// the one it plays.
import type { Run } from "./run.ts";

const files = import.meta.glob<Run>("./runs/{desk,table,tub,tv}.json", { import: "default" });

// One of the choices by chance, and never the last one again.
export function another<T>(choices: readonly T[], last: T | undefined, chance = Math.random()): T {
  const others = choices.length > 1 ? choices.filter((choice) => choice !== last) : choices;
  return others[Math.floor(chance * others.length)]!;
}

export const GAME_RUNS = Object.values(files);

let last: string | undefined;

export async function pickRun(): Promise<Run> {
  last = another(Object.keys(files), last);
  return files[last]!();
}

// "Ride with Claude" opens on this search: Claude names the rooms, sees the dog bed, and finds the
// dog in 8 steps.
export const GOOD_RIDE = "tv";

export async function goodRun(): Promise<Run> {
  last = `./runs/${GOOD_RIDE}.json`;
  return files[last]!();
}

export const runOf = async (id: string): Promise<Run | undefined> => files[`./runs/${id}.json`]?.();
