// The small things of the home: rugs, and what lies on the furniture and the floor. They are only
// for the eye. The cars drive over the rugs, and Claude never hears of any of this.
import { type Box, FURNITURE, type FurnitureKind, type RoomId, roomAt } from "./home.ts";
import type { Tint } from "./look.ts";

export type Rug = { room: RoomId; box: Box; look: "plain" | "stripes" };
type Form =
  | { form: "ball"; radius: number }
  | { form: "round"; radius: number; height: number }
  | { form: "box"; w: number; d: number; height: number };
// x and y are the middle of a thing, and z is the height of its underside.
export type SmallThing = Form & { x: number; y: number; z: number; tint: Tint };

const ball = (x: number, y: number, radius: number, tint: Tint, z = 0): SmallThing => ({ form: "ball", x, y, z, radius, tint });
const round = (x: number, y: number, radius: number, height: number, tint: Tint, z = 0): SmallThing => ({ form: "round", x, y, z, radius, height, tint });
const box = (x: number, y: number, w: number, d: number, height: number, tint: Tint, z = 0): SmallThing => ({ form: "box", x, y, z, w, d, height, tint });

// The height of the side that carries things (src/shapes.ts).
const TOP = {
  bed: 0.54, bookcase: 1.4, box: 0.28, coffee: 0.4, counter: 0.92, desk: 0.71, dresser: 0.74, island: 0.92, piano: 1.06,
  shelf: 0.5, sink: 0.81, sofa: 0.46, table: 0.7, tub: 0.52, tv: 0.42, wardrobe: 1.5, washer: 0.86,
} as const satisfies Partial<Record<FurnitureKind, number>>;

// Puts things on a piece of furniture. Here x, y, and z start at the middle of its top, so the
// things go along when the piece moves in home.json. `which` counts pieces of one kind in a room.
function on(room: RoomId, kind: keyof typeof TOP, things: readonly SmallThing[], which = 0): SmallThing[] {
  const piece = FURNITURE.filter((thing) => thing.kind === kind && roomAt([thing.x, thing.y])?.id === room)[which]!;
  return things.map((thing) => ({ ...thing, x: piece.x + thing.x, y: piece.y + thing.y, z: TOP[kind] + thing.z }));
}

const plate = (x: number, y: number, glassAt: number): SmallThing[] => [
  round(x, y, 0.14, 0.02, "white"), round(x, y, 0.08, 0.03, "popLight"), round(x, y + glassAt, 0.04, 0.12, "sky"),
];
const vase = (x: number, y: number, pot: Tint, flowers: Tint): SmallThing[] => [
  round(x, y, 0.08, 0.18, pot), ball(x - 0.05, y, 0.09, flowers, 0.16), ball(x + 0.07, y + 0.03, 0.08, flowers, 0.2), ball(x, y - 0.06, 0.07, "leaf", 0.17),
];
const pileOfBooks = (x: number, y: number, first: Tint, second: Tint): SmallThing[] => [
  box(x, y, 0.32, 0.24, 0.06, first), box(x + 0.02, y + 0.01, 0.26, 0.2, 0.05, second, 0.06),
];
const shoes = (x: number, y: number, tint: Tint): SmallThing[] => [box(x, y, 0.1, 0.24, 0.09, tint), box(x + 0.13, y, 0.1, 0.24, 0.09, tint)];

export const RUGS: readonly Rug[] = [
  { room: "living", box: [2, 1.35, 4.95, 3.7], look: "plain" },
  { room: "kitchen", box: [11, 1.3, 13.4, 2.1], look: "stripes" },
  { room: "dining", box: [17.1, 1.55, 20.05, 5.4], look: "plain" },
  { room: "bed", box: [24.9, 1.7, 27.6, 4.7], look: "plain" },
  { room: "hall", box: [9, 8.65, 21, 9.45], look: "stripes" },
  { room: "den", box: [0.95, 10.75, 2.95, 13.05], look: "stripes" },
  { room: "bath", box: [7.95, 13.15, 9.05, 13.8], look: "stripes" },
  { room: "study", box: [12.2, 11.9, 14.85, 14.4], look: "plain" },
  { room: "laundry", box: [17.25, 12.7, 18.45, 13.35], look: "stripes" },
  { room: "music", box: [21.1, 13.8, 23.45, 15.75], look: "plain" },
  { room: "spare", box: [25.2, 11.4, 27.2, 13.95], look: "stripes" },
];

export const SMALL_THINGS: readonly SmallThing[] = [
  // Living room: cushions, a book and a cup, a board game on the table, and the toys of the dog.
  ...on("living", "sofa", [box(-0.75, 0.12, 0.42, 0.18, 0.32, "sun"), box(0.75, 0.12, 0.42, 0.18, 0.32, "white")]),
  ...on("living", "sofa", [box(-0.15, -0.5, 0.18, 0.4, 0.32, "rose")], 1),
  ...on("living", "coffee", [...pileOfBooks(-0.35, -0.08, "teal", "sun"), round(0.35, 0.12, 0.06, 0.1, "white"), round(0.05, 0.1, 0.12, 0.04, "rose")]),
  ...on("living", "table", [
    box(0, 0, 0.5, 0.5, 0.03, "white"), box(-0.12, -0.12, 0.24, 0.24, 0.035, "ink"), box(0.12, 0.12, 0.24, 0.24, 0.035, "ink"),
    round(0.12, -0.12, 0.05, 0.08, "rose"), round(-0.12, 0.12, 0.05, 0.08, "teal"), round(0.14, 0.14, 0.05, 0.11, "teal"),
  ]),
  ...on("living", "bookcase", [...vase(0, -0.5, "white", "rose"), box(0, 0.4, 0.28, 0.42, 0.2, "sun")]),
  ball(6.86, 0.24, 0.13, "teal"), ball(8.15, 0.2, 0.09, "rose"),
  // Kitchen: fruit and a bread board on the island, a pan on the stove, and the bowls of the dog.
  ...on("kitchen", "island", [
    round(-0.6, -0.1, 0.22, 0.07, "white"), ball(-0.68, -0.14, 0.08, "rose", 0.04), ball(-0.52, -0.13, 0.08, "leaf", 0.04), ball(-0.6, 0.02, 0.08, "sun", 0.04),
    box(0.55, -0.08, 0.5, 0.3, 0.03, "wood"), round(0.48, -0.08, 0.09, 0.1, "sun", 0.03), box(0.7, -0.08, 0.06, 0.2, 0.02, "steel", 0.03),
  ]),
  ...on("kitchen", "counter", [round(-0.17, -0.12, 0.12, 0.12, "teal", 0.04), box(0.02, -0.12, 0.2, 0.05, 0.03, "ink", 0.11), round(1.25, 0, 0.07, 0.14, "white"), round(1.42, -0.08, 0.07, 0.14, "rose")]),
  round(14.28, 0.28, 0.14, 0.08, "pop"), round(14.28, 0.28, 0.1, 0.09, "woodDark"), round(14.28, 0.62, 0.14, 0.08, "cabinet"), round(14.28, 0.62, 0.1, 0.09, "water"),
  ...on("kitchen", "bookcase", [round(0, -0.45, 0.13, 0.2, "cabinet"), box(0, 0.35, 0.26, 0.5, 0.18, "pop")]),
  // Dining room: five places at the table, flowers, and candles.
  ...on("dining", "table", [
    box(0, 0.05, 0.34, 2.3, 0.012, "popLight"), ...plate(-0.4, -0.65, 0.22), ...plate(-0.4, 0.65, 0.22), ...plate(0.4, -0.65, 0.22),
    ...plate(0.4, 0.65, 0.22), ...plate(0, -1.05, 0.22), ...vase(0, 0.05, "teal", "rose"), round(0, 0.6, 0.04, 0.2, "white"), round(0, -0.45, 0.04, 0.2, "white"),
  ]),
  ...on("dining", "dresser", [...vase(-0.55, 0, "white", "sun"), round(-0.15, 0.02, 0.06, 0.2, "teal")]),
  // Bedroom: a blanket on the bed, cushions, books, and slippers.
  ...on("bed", "bed", [box(-0.8, 0, 0.5, 1.84, 0.05, "popLight"), box(0.35, 0, 0.18, 0.5, 0.18, "sky")]),
  ...on("bed", "sofa", [box(-0.55, 0.12, 0.42, 0.18, 0.32, "sky"), box(0.55, 0.12, 0.42, 0.18, 0.32, "white")]),
  ...on("bed", "dresser", [...pileOfBooks(-0.08, 0.12, "teal", "rose")], 1),
  ...on("bed", "dresser", [round(-0.4, 0, 0.06, 0.16, "rose"), round(-0.24, 0.05, 0.05, 0.11, "teal"), box(-0.02, -0.02, 0.2, 0.12, 0.06, "white")], 2),
  ...on("bed", "wardrobe", [box(-0.4, 0, 0.6, 0.36, 0.22, "rose"), box(0.45, 0, 0.44, 0.34, 0.16, "sky")]),
  // Hall: keys, letters, and shoes along the wall.
  ...on("hall", "dresser", [round(-0.35, 0, 0.12, 0.05, "teal"), box(0, 0.02, 0.24, 0.16, 0.03, "white")]),
  ...on("hall", "dresser", [...vase(-0.35, 0, "cabinet", "rose"), box(0, 0.02, 0.24, 0.16, 0.03, "white")], 1),
  ...on("hall", "shelf", [...pileOfBooks(0.4, 0, "teal", "sun")]),
  ...shoes(9.29, 8.09, "teal"), ...shoes(16.35, 8.09, "rose"),
  // Den: a game console with a controller, a puzzle, and toys in and next to the box.
  ...on("den", "sofa", [box(0.02, -0.65, 0.18, 0.4, 0.32, "rose"), box(0.02, 0.65, 0.18, 0.4, 0.32, "sky")]),
  ...on("den", "tv", [box(0.06, 0.72, 0.24, 0.16, 0.05, "white"), box(0.06, -0.74, 0.22, 0.2, 0.12, "teal")]),
  ...on("den", "table", [box(-0.1, 0, 0.5, 0.36, 0.015, "sky"), box(0, 0.05, 0.3, 0.24, 0.02, "leaf"), box(0.34, -0.12, 0.12, 0.1, 0.02, "sun"), box(0.36, 0.14, 0.1, 0.12, 0.02, "rose")]),
  ...on("den", "box", [box(-0.24, 0, 0.2, 0.2, 0.18, "pop"), box(0.02, -0.02, 0.2, 0.2, 0.18, "sun"), ball(0.26, 0.02, 0.12, "teal"), box(-0.1, 0, 0.18, 0.18, 0.16, "sky", 0.18)]),
  box(1.52, 15.28, 0.18, 0.18, 0.18, "rose"), box(1.8, 15.3, 0.16, 0.16, 0.16, "cabinet"),
  // Bathroom: soap and brushes, towels, a rubber duck in the tub, and spare paper.
  ...on("bath", "sink", [round(-0.35, 0.02, 0.05, 0.14, "rose"), round(0.35, 0.02, 0.06, 0.1, "white")]),
  ...on("bath", "shelf", [box(0, 0.28, 0.28, 0.34, 0.1, "pop"), box(0, 0.28, 0.26, 0.32, 0.1, "white", 0.1)]),
  ...on("bath", "tub", [ball(-0.35, 0, 0.12, "sun", 0.02), ball(-0.27, 0, 0.08, "sun", 0.2), round(0.4, 0.08, 0.16, 0.02, "white", 0.02), round(0.55, -0.1, 0.1, 0.02, "white", 0.02)]),
  round(9.69, 12.96, 0.09, 0.13, "white"), round(9.69, 12.96, 0.09, 0.13, "white", 0.14),
  // Study: a keyboard and paper, books, and a globe.
  ...on("study", "desk", [box(-0.12, -0.12, 0.44, 0.15, 0.025, "white"), box(0.38, -0.08, 0.22, 0.3, 0.012, "white"), round(-0.6, -0.08, 0.055, 0.11, "rose")]),
  ...on("study", "coffee", [...pileOfBooks(0, -0.25, "teal", "rose"), round(0.05, 0.25, 0.06, 0.1, "white")]),
  ...on("study", "shelf", [round(0.45, 0, 0.09, 0.05, "woodDark"), ball(0.45, 0, 0.16, "sky", 0.05), ...pileOfBooks(0.1, 0, "sun", "teal")]),
  ...on("study", "sofa", [box(-0.02, -0.5, 0.18, 0.4, 0.32, "sun")]),
  ...on("study", "bookcase", [box(0, -0.45, 0.28, 0.44, 0.2, "sky"), round(0, 0.3, 0.1, 0.2, "sun")]),
  ...on("study", "bookcase", [...vase(0, 0.4, "teal", "rose"), ...pileOfBooks(0, -0.4, "pop", "white")], 1),
  // Laundry: a full basket, soap, and folded towels.
  ...on("laundry", "washer", [box(0, 0, 0.44, 0.34, 0.14, "wood"), box(-0.06, 0, 0.26, 0.28, 0.1, "rose", 0.12), box(0.12, 0.02, 0.18, 0.26, 0.08, "sky", 0.12)]),
  ...on("laundry", "washer", [round(-0.18, 0.05, 0.08, 0.22, "teal"), round(0.02, 0.05, 0.07, 0.17, "sun")], 1),
  ...on("laundry", "shelf", [box(0, 0.3, 0.26, 0.3, 0.09, "white"), box(0, 0.3, 0.24, 0.28, 0.09, "rose", 0.09)]),
  // Music room: notes on the piano, cymbals, and an amplifier on the box.
  ...on("music", "piano", [box(-0.02, 0.1, 0.03, 0.5, 0.24, "white"), box(-0.14, -0.55, 0.22, 0.22, 0.14, "teal")]),
  ...on("music", "box", [box(0, 0, 0.5, 0.34, 0.32, "ink"), box(0.02, 0.17, 0.4, 0.02, 0.2, "steel", 0.06)]),
  round(21.72, 14.98, 0.025, 0.86, "steel"), round(21.72, 14.98, 0.22, 0.03, "glow", 0.86), round(22.98, 14.98, 0.025, 0.94, "steel"), round(22.98, 14.98, 0.24, 0.03, "glow", 0.94),
  // Spare room: boxes on the bookcase, a blanket, a suitcase on the box, and a desk with a keyboard and a plant.
  ...on("spare", "bed", [box(-0.7, 0, 0.5, 1.44, 0.05, "popLight"), box(0.35, 0, 0.18, 0.44, 0.18, "rose")]),
  ...on("spare", "bookcase", [box(-0.45, 0, 0.48, 0.28, 0.22, "sky"), box(0.05, 0, 0.32, 0.26, 0.16, "sun"), round(0.5, 0, 0.1, 0.18, "white"), ball(0.5, 0, 0.15, "leaf", 0.14)]),
  ...on("spare", "box", [box(0, 0, 0.36, 0.46, 0.2, "rose"), box(0, 0, 0.06, 0.18, 0.05, "ink", 0.2)]),
  ...on("spare", "desk", [box(0.1, 0.1, 0.4, 0.15, 0.025, "white"), round(0.55, 0, 0.07, 0.1, "white"), ball(0.55, 0, 0.1, "leaf", 0.08)]),
];
