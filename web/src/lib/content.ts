import { getCollection, type CollectionEntry } from "astro:content";
import { AREAS, type Area } from "../data/areas";

export type LogEntry = CollectionEntry<"devlog">;
export type DecisionEntry = CollectionEntry<"decisions">;
export type ExplainerEntry = CollectionEntry<"explainers">;

/** Newest first. Drafts appear only in development. */
export async function getLogEntries(): Promise<LogEntry[]> {
  const entries = await getCollection(
    "devlog",
    ({ data }) => import.meta.env.DEV || !data.draft,
  );
  return entries.sort(
    (a, b) =>
      b.data.date.getTime() - a.data.date.getTime() || b.id.localeCompare(a.id),
  );
}

/** In number order. The file name starts with the four-digit number. */
export async function getDecisions(): Promise<DecisionEntry[]> {
  const entries = await getCollection("decisions");
  return entries.sort((a, b) => a.id.localeCompare(b.id));
}

export function decisionNumber(entry: DecisionEntry): string {
  return entry.id.slice(0, 4);
}

export interface AreaGroup {
  readonly area: Area;
  readonly entries: readonly ExplainerEntry[];
}

/** Grouped by area in stack order. Areas without explainers are left out. */
export async function getExplainersByArea(): Promise<AreaGroup[]> {
  const entries = await getCollection("explainers");
  return AREAS.map((area) => ({
    area,
    entries: entries
      .filter((entry) => entry.data.area === area)
      .sort((a, b) => a.data.title.localeCompare(b.data.title)),
  })).filter((group) => group.entries.length > 0);
}
