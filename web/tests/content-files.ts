import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parse } from "yaml";

export const CONTENT_ROOT = join(import.meta.dirname, "..", "src", "content");

export type CollectionName = "devlog" | "decisions" | "explainers";

/** All file names in a collection folder. An absent folder is an empty collection. */
export function listFiles(collection: CollectionName): string[] {
  const folder = join(CONTENT_ROOT, collection);
  if (!existsSync(folder)) {
    return [];
  }
  return readdirSync(folder, { withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => entry.name)
    .sort();
}

export function readFrontmatter(
  collection: CollectionName,
  fileName: string,
): Record<string, unknown> {
  const text = readFileSync(join(CONTENT_ROOT, collection, fileName), "utf8");
  const match = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/.exec(text);
  if (match?.[1] === undefined) {
    throw new Error(`${collection}/${fileName} has no frontmatter block`);
  }
  const data: unknown = parse(match[1]);
  if (typeof data !== "object" || data === null || Array.isArray(data)) {
    throw new Error(`${collection}/${fileName} frontmatter is not a mapping`);
  }
  return data as Record<string, unknown>;
}

/** Normalises a YAML date (string or Date) to `YYYY-MM-DD` in UTC. */
export function toIsoDay(value: unknown): string | undefined {
  if (value instanceof Date) {
    return Number.isNaN(value.getTime())
      ? undefined
      : value.toISOString().slice(0, 10);
  }
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}/.test(value)) {
    return value.slice(0, 10);
  }
  return undefined;
}

export function isRealIsoDay(day: string): boolean {
  const date = new Date(`${day}T00:00:00Z`);
  return (
    !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === day
  );
}
