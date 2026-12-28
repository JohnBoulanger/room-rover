// Every colour of the demo. Each room has its own wall paint, floor, accent ("pop"), and rug.
import type { RoomId } from "./home.ts";

export const PLAYER_COLOUR = "#ff4b33";
export const CLAUDE_COLOUR = "#ffc61a";
export const INK = "#17324d";
export const SKY = ["#a5dffc", "#d5f0ff", "#f0faff"] as const;
export const SHADE = "#3f2f58";
export const GROUND_LIGHT = "#ded2f2";
export const SUNLIGHT = "#fff4e2";

export const TINTS = {
  wall: "#fffdf8",
  wood: "#e6b67d",
  woodDark: "#bd8350",
  white: "#ffffff",
  cabinet: "#6f97dd",
  ink: "#26314d",
  sofa: "#3a7bff",
  sofaLight: "#78a8ff",
  leaf: "#3fbf78",
  glow: "#ffe07a",
  water: "#8fdcf0",
  glass: "#bfe8ff",
  sun: "#ffb52e",
  rose: "#ff9db8",
  teal: "#1fa392",
  steel: "#b9c4d6",
} as const;
// "pop" is the accent colour of the room that the thing stands in.
export type Tint = keyof typeof TINTS | "pop";

export type RoomLook = {
  floor: { lay: "wood" | "tile"; base: string; second: string; tile?: number };
  paint: string;
  pop: string;
  rug: string;
};

const oak = { lay: "wood", base: "#eccb9f", second: "#deb27c" } as const;
const walnut = { lay: "wood", base: "#cf9d70", second: "#bb8558" } as const;
const tiles = (base: string, second: string, tile: number) => ({ lay: "tile", base, second, tile }) as const;

export const ROOM_LOOKS: Record<RoomId, RoomLook> = {
  living: { floor: oak, paint: "#4db3a4", pop: "#3a7bff", rug: "#ffd9c2" },
  kitchen: { floor: tiles("#fbfaf4", "#c3ddd6", 0.7), paint: "#ffa583", pop: "#ff4b33", rug: "#ff9b8a" },
  dining: { floor: walnut, paint: "#6fa8e6", pop: "#ff9a2e", rug: "#ffe3b8" },
  bed: { floor: oak, paint: "#a48bdc", pop: "#ff4b33", rug: "#e6dcfb" },
  hall: { floor: oak, paint: "#ffd27a", pop: "#1fa392", rug: "#ff9b8a" },
  den: { floor: walnut, paint: "#7385de", pop: "#8d5be0", rug: "#cfd8ff" },
  bath: { floor: tiles("#f6fbfb", "#b4e0e5", 0.45), paint: "#62c3d0", pop: "#3a7bff", rug: "#8fb8ff" },
  study: { floor: oak, paint: "#6db27c", pop: "#ff9a2e", rug: "#d5ecd0" },
  laundry: { floor: tiles("#ffffff", "#d3def8", 0.45), paint: "#8fa9ea", pop: "#ff4b33", rug: "#ffffff" },
  music: { floor: walnut, paint: "#ee8078", pop: "#8d5be0", rug: "#ffe9a8" },
  spare: { floor: oak, paint: "#f293ac", pop: "#1fa392", rug: "#ffdbe4" },
};
