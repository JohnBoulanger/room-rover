/** Ordered from the bottom of the stack to the top. */
export const AREAS = [
  "hardware",
  "power",
  "firmware",
  "ros",
  "navigation",
  "perception",
  "agent",
  "cloud",
  "tooling",
  "website",
] as const;

export type Area = (typeof AREAS)[number];
