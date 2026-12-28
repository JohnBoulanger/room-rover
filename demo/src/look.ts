// Every colour of the demo, and the size of its large pixels. The page gets the same colours as CSS
// variables (src/page.ts). The walls and the floor are pale, and the furniture has colours. No
// furniture has the red or the yellow of a car, so the cars stand out (tests/decor.test.ts).
import type { RoomId } from "./home.ts";

export const PLAYER_COLOUR = "#f0503c";
export const CLAUDE_COLOUR = "#f8c22c";
export const INK = "#26374c";
export const PANEL = "#ffffff";
export const BACK = "#bcd0e4";

export const HOUSE = { wall: "#ffffff", paint: "#dbe5ef" } as const;

export const TINTS = {
  wood: "#dcb48a",
  woodDark: "#a67d5e",
  white: "#ffffff",
  cabinet: "#7d9fd6",
  ink: "#33425f",
  leaf: "#4fb079",
  glow: "#fff0bd",
  water: "#94dcee",
  sky: "#9cc3f5",
  sun: "#f3b183",
  rose: "#f29bb5",
  teal: "#2fa596",
  steel: "#b4c1d3",
} as const;
// "pop" is the colour of the room that a thing stands in, and "popLight" is a lighter one.
export type Tint = keyof typeof TINTS | "pop" | "popLight";

type Floor = { lay: "boards" | "tiles"; colour: string; line: string };
const boards: Floor = { lay: "boards", colour: "#eee2d2", line: "#dbcab4" };
const tiles: Floor = { lay: "tiles", colour: "#e9f1f5", line: "#c9dae4" };

export const ROOM_LOOKS: Record<RoomId, { floor: Floor; pop: string; popLight: string; rug: string }> = {
  living: { floor: boards, pop: "#4a83e6", popLight: "#86aff5", rug: "#fbd9c5" },
  kitchen: { floor: tiles, pop: "#dd5f86", popLight: "#f0a0b8", rug: "#f0a0b8" },
  dining: { floor: boards, pop: "#3f9fae", popLight: "#8accd5", rug: "#c5e4e4" },
  bed: { floor: boards, pop: "#e27a9b", popLight: "#f4b3c6", rug: "#dcd3f4" },
  hall: { floor: boards, pop: "#2fa596", popLight: "#8dd3c8", rug: "#8dbfe0" },
  den: { floor: boards, pop: "#8a6cd4", popLight: "#b7a2ea", rug: "#cfd8fa" },
  bath: { floor: tiles, pop: "#4a9fdc", popLight: "#9fd0f2", rug: "#9fd0f2" },
  study: { floor: boards, pop: "#4c9f6b", popLight: "#93cca6", rug: "#d3e8cf" },
  laundry: { floor: tiles, pop: "#4a83e6", popLight: "#86aff5", rug: "#b9d3f7" },
  music: { floor: boards, pop: "#b45bb8", popLight: "#d79ddb", rug: "#ead2ee" },
  spare: { floor: boards, pop: "#2fa596", popLight: "#8dd3c8", rug: "#f9d3dc" },
};

// The part of the house that Claude has not seen yet, when you watch it think.
export const UNSEEN = "#a3b9cf";
// The view of the laser scanner: what it has not seen, the floor that it saw, and what it hit.
export const SCAN = { back: "#141d2b", floor: "#26374c", hit: "#8ff5ff" } as const;
export const CHART = { floor: "#f4f7fa", seen: "#fbe5a0" } as const;

export const PIXEL_ROWS = 240;
export const SUN = 0.45;
export const SKY_LIGHT = 0.68;
