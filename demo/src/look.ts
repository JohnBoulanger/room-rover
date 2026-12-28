// Every colour of the demo, and the size of its large pixels. The page gets the same colours as CSS
// variables (src/page.ts). The house has only calm blues, so the two cars and the dog stand out.
export const PLAYER_COLOUR = "#f0503c";
export const CLAUDE_COLOUR = "#f8c22c";
export const INK = "#26374c";
export const PANEL = "#ffffff";
export const BACK = "#bcd0e4";

export const HOUSE = {
  wall: "#ffffff", paint: "#e4ebf2", floor: "#eef2f5", thing: "#8fa9c4", light: "#b9cbdd", dark: "#6c87a5",
} as const;
export type Tint = "thing" | "light" | "dark";

// The part of the house that Claude has not seen yet, when you watch it think.
export const UNSEEN = "#a3b9cf";
// The view of the laser scanner: what it has not seen, the floor that it saw, and what it hit.
export const SCAN = { back: "#141d2b", floor: "#26374c", hit: "#8ff5ff" } as const;
export const CHART = { floor: "#f4f7fa", seen: "#fbe5a0" } as const;

export const PIXEL_ROWS = 240;
export const SUN = 0.45;
export const SKY_LIGHT = 0.68;
