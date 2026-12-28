// Each piece of furniture is a few boxes. The boxes are drawn with the back of the piece to the
// north and then turned, so a sofa needs one description for all four walls.
import { SMALL_THINGS } from "./decor.ts";
import { isInWall } from "./grid.ts";
import { distance, type Furniture, type FurnitureKind, FURNITURE, type Point, roomAt, type Side } from "./home.ts";
import type { Tint } from "./look.ts";

type Block = { x0: number; y0: number; x1: number; y1: number; z0: number; z1: number; tint: Tint };
type Shape = (w: number, d: number) => Block[];

const block = (x0: number, y0: number, x1: number, y1: number, z0: number, z1: number, tint: Tint): Block => ({ x0, y0, x1, y1, z0, z1, tint });

const legs = (w: number, d: number, inset: number, size: number, top: number): Block[] =>
  [[inset, inset], [w - inset - size, inset], [inset, d - inset - size], [w - inset - size, d - inset - size]].map(
    ([x, y]) => block(x!, y!, x! + size, y! + size, 0, top, "woodDark"),
  );

function books(w: number, d: number): Block[] {
  const tints: Tint[] = ["teal", "rose", "white", "sun", "pop", "sky"];
  const row: Block[] = [];
  let count = 0;
  for (const shelf of [0.05, 0.49, 0.94]) {
    for (let x = 0.08; x < w - 0.18; x += 0.085 + (count % 3) * 0.02) {
      if (count++ % 7 === 5) {
        x += 0.08;
        continue;
      }
      const height = 0.24 + ((count * 5) % 4) * 0.03;
      row.push(block(x, 0.06, x + 0.07 + (count % 3) * 0.015, d - 0.06, shelf, shelf + height, tints[count % 6]!));
    }
  }
  return row;
}

const blackKeys = (w: number, d: number): Block[] =>
  Array.from({ length: 9 }, (_, i) => 0.14 + i * ((w - 0.28) / 9)).map((x) => block(x, d - 0.22, x + 0.05, d - 0.1, 0.67, 0.69, "ink"));

const SHAPES: Record<FurnitureKind, Shape> = {
  table: (w, d) => [...legs(w, d, 0.03, 0.07, 0.62), block(0, 0, w, d, 0.62, 0.7, "wood")],
  coffee: (w, d) => [
    block(0.05, 0.05, w - 0.05, d - 0.05, 0, 0.06, "woodDark"),
    block(0.12, 0.12, 0.2, d - 0.12, 0.06, 0.34, "woodDark"),
    block(w - 0.2, 0.12, w - 0.12, d - 0.12, 0.06, 0.34, "woodDark"),
    block(0, 0, w, d, 0.34, 0.4, "wood"),
  ],
  desk: (w, d) => [
    block(0, 0, 0.3, d, 0, 0.64, "woodDark"),
    block(w - 0.08, 0, w, d, 0, 0.64, "woodDark"),
    block(0, 0, w, d, 0.64, 0.71, "wood"),
    block(0.15, 0.1, 0.27, 0.22, 0.71, 1.02, "glow"),
    block(w / 2 - 0.1, 0.08, w / 2 + 0.35, 0.14, 0.75, 1.05, "ink"),
  ],
  chair: (w, d) => [block(0.02, 0.02, w - 0.02, d - 0.02, 0.1, 0.42, "pop"), block(0, 0, w, 0.07, 0.1, 0.86, "pop")],
  stool: (w, d) => [...legs(w, d, 0.05, 0.05, 0.43), block(0.03, 0.03, w - 0.03, d - 0.03, 0.42, 0.5, "pop")],
  counter: (w, d) => [
    block(0, 0, w, d, 0, 0.84, "cabinet"),
    block(-0.03, 0, w + 0.03, d + 0.04, 0.84, 0.92, "white"),
    ...[0.65, 1.3, 1.95, 2.6, 3.25].map((x) => block(x, d, x + 0.03, d + 0.015, 0.06, 0.8, "ink")),
    // The sink with its tap, a toaster, the stove with four rings, and a jar.
    block(0.72, 0.12, 1.24, 0.5, 0.92, 0.93, "steel"),
    block(0.8, 0.19, 1.16, 0.44, 0.93, 0.94, "ink"),
    block(0.95, 0.04, 1.01, 0.26, 0.93, 1.16, "steel"),
    block(0.2, 0.14, 0.52, 0.36, 0.92, 1.14, "pop"),
    block(1.6, 0.06, 2.3, 0.56, 0.92, 0.95, "ink"),
    ...[[1.68, 0.12], [2.02, 0.12], [1.68, 0.34], [2.02, 0.34]].map(([x, y]) => block(x!, y!, x! + 0.2, y! + 0.16, 0.95, 0.96, "steel")),
    block(2.55, 0.12, 2.75, 0.3, 0.92, 1.22, "glow"),
  ],
  island: (w, d) => [block(0, 0, w, d, 0, 0.84, "cabinet"), block(-0.05, -0.05, w + 0.05, d + 0.05, 0.84, 0.92, "white")],
  fridge: (w, d) => [block(0, 0, w, d, 0, 1.02, "white"), block(0, 0, w, d, 1.05, 1.62, "white"), block(0.07, d, 0.12, d + 0.04, 0.6, 1.5, "steel")],
  shelf: (w, d) => [
    block(0, 0, w, d, 0, 0.5, "wood"),
    block(0.1, 0.05, 0.35, d - 0.05, 0.5, 0.76, "pop"),
    block(0.55, 0.05, 0.85, d - 0.05, 0.5, 0.68, "glow"),
  ],
  bookcase: (w, d) => [
    block(0, 0, w, 0.04, 0, 1.4, "wood"),
    block(0, 0, 0.05, d, 0, 1.4, "wood"),
    block(w - 0.05, 0, w, d, 0, 1.4, "wood"),
    ...[0, 0.44, 0.89, 1.35].map((z) => block(0.02, 0.02, w - 0.02, d, z, z + 0.05, "wood")),
    ...books(w, d),
  ],
  wardrobe: (w, d) => [
    block(0, 0, w, d - 0.03, 0, 1.5, "wood"),
    block(0.03, d - 0.03, w / 2 - 0.01, d, 0.05, 1.46, "white"),
    block(w / 2 + 0.01, d - 0.03, w - 0.03, d, 0.05, 1.46, "white"),
    block(w / 2 - 0.09, d, w / 2 - 0.05, d + 0.03, 0.62, 0.9, "woodDark"),
    block(w / 2 + 0.05, d, w / 2 + 0.09, d + 0.03, 0.62, 0.9, "woodDark"),
  ],
  dresser: (w, d) => [
    block(0, 0, w, d, 0, 0.36, "wood"),
    block(0, 0, w, d, 0.38, 0.74, "wood"),
    ...[0.18, 0.56].map((z) => block(w / 2 - 0.12, d, w / 2 + 0.12, d + 0.025, z, z + 0.05, "woodDark")),
    block(w * 0.6, d * 0.3, w * 0.8, d * 0.7, 0.74, 1, "glow"),
  ],
  bin: (w, d) => [block(0, 0, w, d, 0, 0.5, "cabinet")],
  box: (w, d) => [block(0, 0, w, d, 0, 0.28, "wood")],
  tv: (w, d) => [block(0, 0, w, d, 0, 0.42, "woodDark"), block(w * 0.12, d * 0.3, w * 0.88, d * 0.45, 0.46, 1.08, "ink")],
  sofa: (w, d) => [
    block(0, 0, w, 0.22, 0, 0.86, "pop"),
    block(0, 0.22, 0.2, d, 0, 0.6, "pop"),
    block(w - 0.2, 0.22, w, d, 0, 0.6, "pop"),
    block(0.2, 0.22, w / 2 - 0.01, d - 0.03, 0, 0.46, "popLight"),
    block(w / 2 + 0.01, 0.22, w - 0.2, d - 0.03, 0, 0.46, "popLight"),
  ],
  bed: (w, d) => [
    block(0, 0, w, 0.08, 0, 0.98, "woodDark"),
    block(0.02, 0.08, w - 0.02, d, 0, 0.26, "wood"),
    block(0.04, 0.1, w - 0.04, 0.72, 0.26, 0.5, "white"),
    block(0.02, 0.72, w - 0.02, d - 0.02, 0.26, 0.54, "pop"),
    block(0.14, 0.16, w / 2 - 0.06, 0.52, 0.5, 0.62, "white"),
    block(w / 2 + 0.06, 0.16, w - 0.14, 0.52, 0.5, 0.62, "white"),
  ],
  dogbed: (w, d) => [
    block(0, 0, w, d, 0, 0.08, "white"),
    block(0, 0, w, 0.12, 0, 0.24, "pop"),
    block(0, 0.12, 0.12, d - 0.12, 0, 0.24, "pop"),
    block(w - 0.12, 0.12, w, d - 0.12, 0, 0.24, "pop"),
    block(0, d - 0.12, w, d, 0, 0.16, "pop"),
  ],
  toilet: (w, d) => [block(0.02, 0, w - 0.02, 0.2, 0, 0.78, "white"), block(0.05, 0.2, w - 0.05, d, 0, 0.42, "white")],
  sink: (w, d) => [block(0, 0, w, d, 0, 0.7, "cabinet"), block(0, 0, w, d, 0.7, 0.8, "white"), block(w / 2 - 0.2, 0.14, w / 2 + 0.2, d - 0.06, 0.8, 0.81, "steel"), block(w / 2 - 0.03, 0.03, w / 2 + 0.03, 0.2, 0.8, 0.98, "steel")],
  tub: (w, d) => [block(0, 0, w, d, 0, 0.5, "white"), block(0.14, 0.14, w - 0.14, d - 0.14, 0.44, 0.52, "water"), block(w - 0.1, d / 2 - 0.05, w - 0.04, d / 2 + 0.05, 0.5, 0.72, "steel")],
  washer: (w, d) => [
    block(0, 0, w, d, 0, 0.86, "white"),
    block(w / 2 - 0.2, d, w / 2 + 0.2, d + 0.03, 0.2, 0.6, "steel"),
    block(w / 2 - 0.15, d + 0.02, w / 2 + 0.15, d + 0.045, 0.25, 0.55, "ink"),
    block(0.07, d, 0.3, d + 0.02, 0.7, 0.78, "sky"),
  ],
  piano: (w, d) => [
    block(0, 0, w, d - 0.24, 0, 1.06, "woodDark"),
    block(0, d - 0.26, w, d, 0.52, 0.64, "woodDark"),
    block(0.06, d - 0.22, w - 0.06, d - 0.01, 0.64, 0.67, "white"),
    ...blackKeys(w, d),
    block(0.04, d - 0.1, 0.12, d - 0.02, 0, 0.52, "woodDark"),
    block(w - 0.12, d - 0.1, w - 0.04, d - 0.02, 0, 0.52, "woodDark"),
  ],
  drums: (w, d) => [
    block(w / 2 - 0.3, d / 2 - 0.2, w / 2 + 0.3, d / 2 + 0.4, 0, 0.5, "pop"),
    block(0.05, 0.1, 0.5, 0.55, 0, 0.6, "white"),
    block(w - 0.5, 0.1, w - 0.05, 0.55, 0, 0.66, "white"),
    block(w / 2 - 0.2, 0, w / 2 + 0.2, 0.3, 0, 0.42, "ink"),
  ],
  // The leaves are round too: scene/house.ts adds them.
  plant: (w, d) => [block(0.06, 0.06, w - 0.06, d - 0.06, 0, 0.32, "pop")],
  lamp: (w, d) => [
    block(0.05, 0.05, w - 0.05, d - 0.05, 0, 0.05, "ink"),
    block(w / 2 - 0.02, d / 2 - 0.02, w / 2 + 0.02, d / 2 + 0.02, 0.05, 1.1, "ink"),
    block(0, 0, w, d, 1.1, 1.42, "glow"),
  ],
};

function turned(b: Block, w: number, d: number, back: Side): Block {
  switch (back) {
    case "n":
      return b;
    case "s":
      return { ...b, x0: w - b.x1, x1: w - b.x0, y0: d - b.y1, y1: d - b.y0 };
    case "w":
      return { ...b, x0: b.y0, x1: b.y1, y0: b.x0, y1: b.x1 };
    case "e":
      return { ...b, x0: w - b.y1, x1: w - b.y0, y0: b.x0, y1: b.x1 };
  }
}

// The boxes of a piece where it stands in the home.
export function blocksOf({ kind, x, y, w, d, back }: Furniture): Block[] {
  const sideways = back === "e" || back === "w";
  const shape = SHAPES[kind](sideways ? d : w, sideways ? w : d);
  const left = x - w / 2;
  const top = y - d / 2;
  return shape
    .map((b) => turned(b, w, d, back))
    .map((b) => ({ ...b, x0: b.x0 + left, x1: b.x1 + left, y0: b.y0 + top, y1: b.y1 + top }));
}

const LEAF_REACH_M = 0.18;
const leavesOf = ({ x, y }: Furniture): Block =>
  block(x - LEAF_REACH_M, y - LEAF_REACH_M, x + LEAF_REACH_M, y + LEAF_REACH_M, 0.3, 1.3, "leaf");
const ALL_BLOCKS: readonly Block[] = FURNITURE.flatMap((thing) =>
  thing.kind === "plant" ? [...blocksOf(thing), leavesOf(thing)] : blocksOf(thing),
);
// The height of the camera on a car.
const EYE_M = 0.42;
const ROOM_TO_SEE_M = 0.06;
const WALL_TOP_M = 1.6;
const DOG_MIDDLE_M = 0.21;

const holds = ({ x0, x1, y0, y1, z0, z1 }: Block, x: number, y: number, z: number): boolean =>
  x > x0 - ROOM_TO_SEE_M && x < x1 + ROOM_TO_SEE_M &&
  y > y0 - ROOM_TO_SEE_M && y < y1 + ROOM_TO_SEE_M &&
  z > z0 - ROOM_TO_SEE_M && z < z1 + ROOM_TO_SEE_M;

// Whether a camera at `from` (x, y, height) sees the dog with no wall or furniture in front of him.
export function canSee(from: readonly [number, number, number], dog: Point, blocks = ALL_BLOCKS): boolean {
  const steps = 40;
  // The last fifth of the way is the dog himself.
  for (let step = 0; step < steps * 0.8; step++) {
    const part = step / steps;
    const [x, y, z] = [from[0] + (dog[0] - from[0]) * part, from[1] + (dog[1] - from[1]) * part, from[2] + (DOG_MIDDLE_M - from[2]) * part];
    if ((z < WALL_TOP_M && isInWall([x, y])) || blocks.some((thing) => holds(thing, x, y, z))) return false;
  }
  return true;
}

const EVERYTHING: readonly Block[] = [
  ...ALL_BLOCKS,
  ...SMALL_THINGS.map((thing) => {
    const [w, d] = thing.form === "box" ? [thing.w / 2, thing.d / 2] : [thing.radius, thing.radius];
    const height = thing.form === "ball" ? thing.radius * 2 : thing.height;
    return block(thing.x - w, thing.y - d, thing.x + w, thing.y + d, thing.z, thing.z + height, thing.tint);
  }),
];
// For the close-up of the dog, no cushion or towel may be in front of him either. In the race they
// hide nothing, because Claude does not know about them.
export const isInFullView = (from: readonly [number, number, number], dog: Point): boolean => canSee(from, dog, EVERYTHING);

// Claude sees his room, and up to 6 m through an open door (demo_home.py). So your car does too.
const FAR_M = 6;
export const carSees = (car: Point, dog: Point): boolean =>
  (roomAt(car) === roomAt(dog) || distance(car, dog) <= FAR_M) && canSee([...car, EYE_M], dog);
