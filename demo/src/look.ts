// Every colour of the demo, and the size of its large pixels. The page gets the same colours as CSS
// variables (src/page.ts). The look is the one of the town on my website: late sun, dark outlines, and
// cream panels. No thing has the red or the yellow of a car, so the cars stand out (tests/look.test.ts).
import type { RoomId } from "./home.ts";

export const PLAYER_COLOUR = "#f0503c";
export const CLAUDE_COLOUR = "#f7c02c";
export const INK = "#26374c";
export const PANEL = "#fffaf0";
// The second kind of button.
export const SOFT = "#cfe0ec";
export const SKY = "#9dbdd8";

export const PAINT = {
  ink: "#26374c", white: "#fbf7ee", cream: "#f1e2c4", trim: "#e2dac8",
  wood: "#b97f4e", woodDark: "#8c5a34", woodLight: "#d3a06a", ebony: "#5b3a2a", ebonyLight: "#74503a",
  steel: "#b3bfcc", steelDark: "#8b99ab", slate: "#34445c", enamel: "#eaf0f3", stone: "#c9c0b1", marble: "#f3ede0",
  teal: "#2f8f8c", tealLight: "#4aa19c", tealDark: "#24706f",
  blue: "#3f6ea8", blueLight: "#5f8fc6", plum: "#7d5a93", plumLight: "#9c7ab0",
  rose: "#c96f86", roseLight: "#de92a3", green: "#5c8f68", greenLight: "#7bae82",
  peach: "#e8a98a", clay: "#c98a62", bread: "#cf9a68", brass: "#c9b48a", cardboard: "#cda878",
  leaf: "#4f9450", leafMid: "#68ab56", leafLight: "#86c065", earth: "#5a4334",
  water: "#8fd0e2", glass: "#bcdcea", glow: "#fff0bd", flame: "#ffe0a8", screen: "#8ff5ff",
  fur: "#5b5350", skin: "#d79c72", hair: "#3a2a22",
} as const;
export type Paint = keyof typeof PAINT;

type Floor = { lay: "planks" | "herringbone" | "tiles"; colours: readonly string[] };
type RoomLook = { wall: string; pop: Paint; popLight: Paint; floor: Floor; rug: readonly [base: string, line: string, dots: string] };
const OAK: Floor = { lay: "planks", colours: ["#d9a870", "#cf9c64", "#e0b27c"] };
const WALNUT: Floor = { lay: "planks", colours: ["#c89a6b", "#bd8f61", "#d2a577"] };
const parquet = (colours: readonly string[]): Floor => ({ lay: "herringbone", colours });
const tiles = (light: string, dark: string): Floor => ({ lay: "tiles", colours: [light, dark] });

// "pop" is the accent of a room, and rooms next to each other never share one.
export const ROOM_LOOKS: Record<RoomId, RoomLook> = {
  living: { wall: "#a9c4bd", pop: "blue", popLight: "blueLight", floor: OAK, rug: ["#4f79a8", "#f1e2c4", "#9fc3d8"] },
  kitchen: { wall: "#f0dcae", pop: "teal", popLight: "tealLight", floor: tiles("#f3e8d0", "#a9c6bd"), rug: ["#2f8f8c", "#f1e2c4", "#8fc9bf"] },
  dining: { wall: "#93b397", pop: "green", popLight: "greenLight", floor: parquet(OAK.colours), rug: ["#6d9a78", "#f1e2c4", "#c9dcb8"] },
  bed: { wall: "#dcb6bb", pop: "rose", popLight: "roseLight", floor: WALNUT, rug: ["#c98a9a", "#f6e6e2", "#e7b9c1"] },
  hall: { wall: "#ead0a6", pop: "clay", popLight: "peach", floor: { lay: "planks", colours: ["#c99560", "#c08a56", "#d09f6a"] }, rug: ["#34586f", "#f1e2c4", "#d9a88c"] },
  den: { wall: "#aea2cd", pop: "plum", popLight: "plumLight", floor: WALNUT, rug: ["#7d6aa3", "#f1e2c4", "#c3b5dc"] },
  bath: { wall: "#abd0dc", pop: "blue", popLight: "blueLight", floor: tiles("#eef4f4", "#a8cbd8"), rug: ["#5f8fc6", "#fbf7ee", "#cfe3f2"] },
  study: { wall: "#a9bd94", pop: "green", popLight: "greenLight", floor: parquet(WALNUT.colours), rug: ["#5c8f68", "#f1e2c4", "#a9cba4"] },
  laundry: { wall: "#b7cbe0", pop: "blue", popLight: "blueLight", floor: tiles("#f1ece0", "#b9c9da"), rug: ["#5f8fc6", "#fbf7ee", "#cfe3f2"] },
  music: { wall: "#c79bb8", pop: "plum", popLight: "plumLight", floor: WALNUT, rug: ["#7d5a93", "#f1e2c4", "#c9a9d6"] },
  spare: { wall: "#a5cbc4", pop: "teal", popLight: "tealLight", floor: WALNUT, rug: ["#57aaa4", "#f1e2c4", "#bfe3dc"] },
};

// The land around the house (src/garden.ts).
export const GARDEN = {
  grass: "#86b35c", grassDark: "#76a24f", grassLight: "#98c56d",
  leaf: "#528f49", leafLight: "#6cab54", leafTop: "#90c86a", trunk: "#8c5a34", earth: "#7a5640",
  plank: "#c99a6b", plankLine: "#a87746", stone: "#c9c0b1", pavement: "#dccdb3", joint: "#c5b393", road: "#5b6880",
  door: "#2f8f8c", carPaint: "#3f6ea8", glass: "#bcdcea", tyre: "#34445c", white: "#fbf7ee",
  pink: "#de92a3", violet: "#9c7ab0", blue: "#5f8fc6",
} as const;

// The part of the house that Claude has not seen yet, when you ride with it.
export const UNSEEN = "#738dab";
// The view of the laser scanner: what it has not seen, the floor that it saw, and what it hit.
export const SCAN = { back: "#141d2b", floor: "#26374c", hit: "#8ff5ff" } as const;
export const CHART = { floor: "#f3ead8", seen: "#f8dc8c" } as const;

// About this many square pixels fit in the height of the screen. More of them make the picture
// sharper and smaller. The town on my website uses the same number, so the two look like one place.
export const PIXEL_ROWS = 400;
export const SUN = { colour: "#ffdfad", strength: 3.3 } as const;
export const SKY_LIGHT = { above: "#cfe2ff", below: "#d9b48c", strength: 1.55 } as const;
export const EDGES = { normalEdgeStrength: 0.22, depthEdgeStrength: 0.35 } as const;
