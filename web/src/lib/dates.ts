import type { IsoDate } from "../data/milestones";

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
] as const;

function monthName(date: Date): string {
  const name = MONTHS[date.getUTCMonth()];
  if (name === undefined) {
    throw new RangeError(`Invalid date: ${String(date)}`);
  }
  return name;
}

/** Formats in UTC so that a frontmatter date never shifts by a day. */
export function formatDate(
  date: Date,
  style: "short" | "long" = "short",
): string {
  const name = monthName(date);
  const month = style === "short" ? name.slice(0, 3) : name;
  return `${String(date.getUTCDate())} ${month} ${String(date.getUTCFullYear())}`;
}

/** The `YYYY-MM-DD` form for the `datetime` attribute. */
export function isoDate(date: Date): string {
  return date.toISOString().slice(0, 10);
}

export function parseIsoDate(value: IsoDate): Date {
  const date = new Date(`${value}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) {
    throw new RangeError(`Invalid ISO date: ${value}`);
  }
  return date;
}
