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
  wood: "#e4ad73",
  woodDark: "#a8703f",
  white: "#ffffff",
  cabinet: "#6594e0",
  ink: "#33425f",
  leaf: "#35c071",
  glow: "#fff0bd",
  water: "#81dbf2",
  sky: "#8abaf7",
  sun: "#f7ae78",
  rose: "#f588a9",
  teal: "#20ac9a",
  steel: "#b4c1d3",
} as const;
// "pop" is the colour of the room that a thing stands in, and "popLight" is a lighter one.
export type Tint = keyof typeof TINTS | "pop" | "popLight";

type Floor = { lay: "boards" | "tiles"; colour: string; line: string };
const boards: Floor = { lay: "boards", colour: "#f3dfc2", line: "#dfc49e" };
const tiles: Floor = { lay: "tiles", colour: "#e2f1f9", line: "#b9d8e8" };

export const ROOM_LOOKS: Record<RoomId, { floor: Floor; pop: string; popLight: string; rug: string }> = {
  living: { floor: boards, pop: "#3a7bed", popLight: "#6da0f7", rug: "#fbcbae" },
  kitchen: { floor: tiles, pop: "#de5088", popLight: "#f385a6", rug: "#f389a9" },
  dining: { floor: boards, pop: "#2aa9bc", popLight: "#6ad2e0", rug: "#ace7e7" },
  bed: { floor: boards, pop: "#ea6891", popLight: "#f698b3", rug: "#cbbcf4" },
  hall: { floor: boards, pop: "#1faf9c", popLight: "#6cdfcd", rug: "#74b9e7" },
  den: { floor: boards, pop: "#7e56e0", popLight: "#a486ef", rug: "#b8c6fa" },
  bath: { floor: tiles, pop: "#379de6", popLight: "#84c7f5", rug: "#89c8f4" },
  study: { floor: boards, pop: "#32b262", popLight: "#70d993", rug: "#bfeab7" },
  laundry: { floor: tiles, pop: "#3a7bed", popLight: "#6da0f7", rug: "#a3c6f8" },
  music: { floor: boards, pop: "#c73ecd", popLight: "#dd7ee4", rug: "#e7bbef" },
  spare: { floor: boards, pop: "#1faf9c", popLight: "#6cdfcd", rug: "#f9bccb" },
};

// The land around the house (src/garden.ts). The grass is pale, so the house stands out from it.
export const GARDEN = {
  grass: "#a9d38f",
  grassDark: "#9dca83",
  grassLight: "#b5dc9c",
  tuft: "#86b96e",
  leaf: "#4fae62",
  leafLight: "#62bf72",
  leafTop: "#7dcf88",
  trunk: "#a8703f",
  earth: "#8a6248",
  plank: "#dcb58a",
  plankLine: "#c49a6c",
  stone: "#e6dcc8",
  pavement: "#d9dde2",
  joint: "#bfc6cf",
  road: "#7d8899",
  door: "#20ac9a",
  carPaint: "#5a8fe6",
  glass: "#bfe4f5",
  tyre: "#33425f",
  white: "#ffffff",
  pink: "#f588a9",
  violet: "#a486ef",
  blue: "#6da0f7",
} as const;

// The part of the house that Claude has not seen yet, when you ride with it.
export const UNSEEN = "#a3b9cf";
// The view of the laser scanner: what it has not seen, the floor that it saw, and what it hit.
export const SCAN = { back: "#141d2b", floor: "#26374c", hit: "#8ff5ff" } as const;
export const CHART = { floor: "#f4f7fa", seen: "#fbe5a0" } as const;

export const PIXEL_ROWS = 240;
export const SUN = 0.45;
export const SKY_LIGHT = 0.68;
