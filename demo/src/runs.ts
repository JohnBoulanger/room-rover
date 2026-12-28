// The recorded searches. Each one is its own small file, and the page loads only the one it plays.
import type { Run } from "./run.ts";

const files = import.meta.glob<Run>("./runs/*.json", { import: "default" });

// One of the choices by chance, and never the last one again.
export function another<T>(choices: readonly T[], last: T | undefined, chance = Math.random()): T {
  const others = choices.length > 1 ? choices.filter((choice) => choice !== last) : choices;
  return others[Math.floor(chance * others.length)]!;
}

let last: string | undefined;

export async function pickRun(): Promise<Run> {
  last = another(Object.keys(files), last);
  return files[last]!();
}

export const runOf = async (id: string): Promise<Run | undefined> => files[`./runs/${id}.json`]?.();
