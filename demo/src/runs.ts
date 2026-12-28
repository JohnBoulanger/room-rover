// The recorded runs. Each one is its own small file, and the page loads only the one it plays.
import type { Run } from "./run.ts";

export type Hides = "usual" | "anywhere";

const files = import.meta.glob<Run>("./runs/*.json", { import: "default" });
const names = Object.keys(files);
const isAnywhere = (name: string): boolean => name.includes("/anywhere-");
let last = "";

export const hasRunsFor = (hides: Hides): boolean => names.some((name) => isAnywhere(name) === (hides === "anywhere"));

// A random run, and never the same hiding place two times in a row.
export async function pickRun(hides: Hides): Promise<Run> {
  const choices = names.filter((name) => isAnywhere(name) === (hides === "anywhere") && name !== last);
  last = choices[Math.floor(Math.random() * choices.length)]!;
  return files[last]!();
}

export async function runOf(id: string): Promise<Run | undefined> {
  return files[`./runs/${id}.json`]?.();
}
