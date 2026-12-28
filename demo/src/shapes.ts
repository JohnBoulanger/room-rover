// Each piece of furniture is a few boxes. The boxes are drawn with the back of the piece to the
// north and then turned, so a sofa needs one description for all four walls.
import { isInWall } from "./grid.ts";
import { distance, type Furniture, type FurnitureKind, FURNITURE, type Point, roomAt, type Side } from "./home.ts";
import type { Tint } from "./look.ts";

type Block = { x0: number; y0: number; x1: number; y1: number; z0: number; z1: number; tint: Tint };
type Shape = (w: number, d: number) => Block[];

const block = (x0: number, y0: number, x1: number, y1: number, z0: number, z1: number, tint: Tint): Block => ({ x0, y0, x1, y1, z0, z1, tint });

const legs = (w: number, d: number, inset: number, size: number, top: number): Block[] =>
  [[inset, inset], [w - inset - size, inset], [inset, d - inset - size], [w - inset - size, d - inset - size]].map(
    ([x, y]) => block(x!, y!, x! + size, y! + size, 0, top, "dark"),
  );

function books(w: number, d: number): Block[] {
  const tints: Tint[] = ["thing", "thing", "light", "thing", "thing", "light"];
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
  Array.from({ length: 9 }, (_, i) => 0.14 + i * ((w - 0.28) / 9)).map((x) => block(x, d - 0.22, x + 0.05, d - 0.1, 0.67, 0.69, "dark"));

const SHAPES: Record<FurnitureKind, Shape> = {
  table: (w, d) => [...legs(w, d, 0.03, 0.07, 0.62), block(0, 0, w, d, 0.62, 0.7, "thing")],
  coffee: (w, d) => [
    block(0.05, 0.05, w - 0.05, d - 0.05, 0, 0.06, "dark"),
    block(0.12, 0.12, 0.2, d - 0.12, 0.06, 0.34, "dark"),
    block(w - 0.2, 0.12, w - 0.12, d - 0.12, 0.06, 0.34, "dark"),
    block(0, 0, w, d, 0.34, 0.4, "thing"),
  ],
  desk: (w, d) => [
    block(0, 0, 0.3, d, 0, 0.64, "dark"),
    block(w - 0.08, 0, w, d, 0, 0.64, "dark"),
    block(0, 0, w, d, 0.64, 0.71, "thing"),
    block(0.15, 0.1, 0.27, 0.22, 0.71, 1.02, "light"),
    block(w / 2 - 0.1, 0.08, w / 2 + 0.35, 0.14, 0.75, 1.05, "dark"),
  ],
  chair: (w, d) => [block(0.02, 0.02, w - 0.02, d - 0.02, 0.1, 0.42, "thing"), block(0, 0, w, 0.07, 0.1, 0.86, "thing")],
  stool: (w, d) => [...legs(w, d, 0.05, 0.05, 0.43), block(0.03, 0.03, w - 0.03, d - 0.03, 0.42, 0.5, "thing")],
  counter: (w, d) => [
    block(0, 0, w, d, 0, 0.84, "thing"),
    block(-0.03, 0, w + 0.03, d + 0.04, 0.84, 0.92, "light"),
    block(0.3, 0.14, 0.62, 0.36, 0.92, 1.14, "thing"),
    block(1.5, 0.1, 2.1, 0.46, 0.92, 0.95, "dark"),
    block(2.55, 0.12, 2.75, 0.3, 0.92, 1.22, "light"),
  ],
  island: (w, d) => [block(0, 0, w, d, 0, 0.84, "thing"), block(-0.05, -0.05, w + 0.05, d + 0.05, 0.84, 0.92, "light")],
  fridge: (w, d) => [block(0, 0, w, d, 0, 1.02, "light"), block(0, 0, w, d, 1.05, 1.62, "light")],
  shelf: (w, d) => [
    block(0, 0, w, d, 0, 0.5, "thing"),
    block(0.1, 0.05, 0.35, d - 0.05, 0.5, 0.76, "thing"),
    block(0.55, 0.05, 0.85, d - 0.05, 0.5, 0.68, "light"),
  ],
  bookcase: (w, d) => [
    block(0, 0, w, 0.04, 0, 1.4, "thing"),
    block(0, 0, 0.05, d, 0, 1.4, "thing"),
    block(w - 0.05, 0, w, d, 0, 1.4, "thing"),
    ...[0, 0.44, 0.89, 1.35].map((z) => block(0.02, 0.02, w - 0.02, d, z, z + 0.05, "thing")),
    ...books(w, d),
  ],
  wardrobe: (w, d) => [
    block(0, 0, w, d - 0.03, 0, 1.5, "thing"),
    block(0.03, d - 0.03, w / 2 - 0.01, d, 0.05, 1.46, "light"),
    block(w / 2 + 0.01, d - 0.03, w - 0.03, d, 0.05, 1.46, "light"),
    block(w / 2 - 0.09, d, w / 2 - 0.05, d + 0.03, 0.62, 0.9, "dark"),
    block(w / 2 + 0.05, d, w / 2 + 0.09, d + 0.03, 0.62, 0.9, "dark"),
  ],
  dresser: (w, d) => [
    block(0, 0, w, d, 0, 0.36, "thing"),
    block(0, 0, w, d, 0.38, 0.74, "thing"),
    block(w * 0.6, d * 0.3, w * 0.8, d * 0.7, 0.74, 1, "light"),
  ],
  bin: (w, d) => [block(0, 0, w, d, 0, 0.5, "thing")],
  box: (w, d) => [block(0, 0, w, d, 0, 0.28, "thing")],
  tv: (w, d) => [block(0, 0, w, d, 0, 0.42, "dark"), block(w * 0.12, d * 0.3, w * 0.88, d * 0.45, 0.46, 1.08, "dark")],
  sofa: (w, d) => [
    block(0, 0, w, 0.22, 0, 0.86, "thing"),
    block(0, 0.22, 0.2, d, 0, 0.6, "thing"),
    block(w - 0.2, 0.22, w, d, 0, 0.6, "thing"),
    block(0.2, 0.22, w / 2 - 0.01, d - 0.03, 0, 0.46, "light"),
    block(w / 2 + 0.01, 0.22, w - 0.2, d - 0.03, 0, 0.46, "light"),
  ],
  bed: (w, d) => [
    block(0, 0, w, 0.08, 0, 0.98, "dark"),
    block(0.02, 0.08, w - 0.02, d, 0, 0.26, "thing"),
    block(0.04, 0.1, w - 0.04, 0.72, 0.26, 0.5, "light"),
    block(0.02, 0.72, w - 0.02, d - 0.02, 0.26, 0.54, "thing"),
    block(0.14, 0.16, w / 2 - 0.06, 0.52, 0.5, 0.62, "light"),
    block(w / 2 + 0.06, 0.16, w - 0.14, 0.52, 0.5, 0.62, "light"),
  ],
  dogbed: (w, d) => [
    block(0, 0, w, d, 0, 0.08, "light"),
    block(0, 0, w, 0.12, 0, 0.24, "thing"),
    block(0, 0.12, 0.12, d - 0.12, 0, 0.24, "thing"),
    block(w - 0.12, 0.12, w, d - 0.12, 0, 0.24, "thing"),
    block(0, d - 0.12, w, d, 0, 0.16, "thing"),
  ],
  toilet: (w, d) => [block(0.02, 0, w - 0.02, 0.2, 0, 0.78, "light"), block(0.05, 0.2, w - 0.05, d, 0, 0.42, "light")],
  sink: (w, d) => [block(0, 0, w, d, 0, 0.7, "thing"), block(0, 0, w, d, 0.7, 0.8, "light")],
  tub: (w, d) => [block(0, 0, w, d, 0, 0.5, "light"), block(0.14, 0.14, w - 0.14, d - 0.14, 0.44, 0.52, "light")],
  washer: (w, d) => [
    block(0, 0, w, d, 0, 0.86, "light"),
    block(w / 2 - 0.2, d, w / 2 + 0.2, d + 0.03, 0.2, 0.6, "light"),
    block(w / 2 - 0.15, d + 0.02, w / 2 + 0.15, d + 0.045, 0.25, 0.55, "dark"),
    block(0.07, d, 0.3, d + 0.02, 0.7, 0.78, "light"),
  ],
  piano: (w, d) => [
    block(0, 0, w, d - 0.24, 0, 1.06, "dark"),
    block(0, d - 0.26, w, d, 0.52, 0.64, "dark"),
    block(0.06, d - 0.22, w - 0.06, d - 0.01, 0.64, 0.67, "light"),
    ...blackKeys(w, d),
    block(0.04, d - 0.1, 0.12, d - 0.02, 0, 0.52, "dark"),
    block(w - 0.12, d - 0.1, w - 0.04, d - 0.02, 0, 0.52, "dark"),
  ],
  drums: (w, d) => [
    block(w / 2 - 0.3, d / 2 - 0.2, w / 2 + 0.3, d / 2 + 0.4, 0, 0.5, "thing"),
    block(0.05, 0.1, 0.5, 0.55, 0, 0.6, "light"),
    block(w - 0.5, 0.1, w - 0.05, 0.55, 0, 0.66, "light"),
    block(w / 2 - 0.2, 0, w / 2 + 0.2, 0.3, 0, 0.42, "thing"),
  ],
  // The leaves are round too: scene/house.ts adds them.
  plant: (w, d) => [block(0.06, 0.06, w - 0.06, d - 0.06, 0, 0.32, "thing")],
  lamp: (w, d) => [
    block(0.05, 0.05, w - 0.05, d - 0.05, 0, 0.05, "dark"),
    block(w / 2 - 0.02, d / 2 - 0.02, w / 2 + 0.02, d / 2 + 0.02, 0.05, 1.1, "dark"),
    block(0, 0, w, d, 1.1, 1.42, "light"),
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
  block(x - LEAF_REACH_M, y - LEAF_REACH_M, x + LEAF_REACH_M, y + LEAF_REACH_M, 0.3, 1.3, "thing");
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
export function canSee(from: readonly [number, number, number], dog: Point): boolean {
  const steps = 40;
  // The last fifth of the way is the dog himself.
  for (let step = 0; step < steps * 0.8; step++) {
    const part = step / steps;
    const [x, y, z] = [from[0] + (dog[0] - from[0]) * part, from[1] + (dog[1] - from[1]) * part, from[2] + (DOG_MIDDLE_M - from[2]) * part];
    if ((z < WALL_TOP_M && isInWall([x, y])) || ALL_BLOCKS.some((thing) => holds(thing, x, y, z))) return false;
  }
  return true;
}

// Claude sees his room, and up to 6 m through an open door (demo_home.py). So your car does too.
const FAR_M = 6;
export const carSees = (car: Point, dog: Point): boolean =>
  (roomAt(car) === roomAt(dog) || distance(car, dog) <= FAR_M) && canSee([...car, EYE_M], dog);
