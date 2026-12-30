// What furniture hides. Here each piece is a few boxes, with its back to the north, and then turned to
// its wall. The cars and the camera look past these boxes. scene/furniture.ts draws the pieces.
import { isInWall } from "./grid.ts";
import { distance, type Furniture, type FurnitureKind, FURNITURE, type Point, roomAt, type Side } from "./home.ts";
import { TOWARDS_CAMERA } from "./view-angle.ts";

type Block = { x0: number; y0: number; x1: number; y1: number; z0: number; z1: number };
type Shape = (w: number, d: number) => Block[];

const block = (x0: number, y0: number, x1: number, y1: number, z0: number, z1: number): Block => ({ x0, y0, x1, y1, z0, z1 });

const legs = (w: number, d: number, inset: number, size: number, top: number): Block[] =>
  [[inset, inset], [w - inset - size, inset], [inset, d - inset - size], [w - inset - size, d - inset - size]].map(
    ([x, y]) => block(x!, y!, x! + size, y! + size, 0, top),
  );

const SHAPES: Record<FurnitureKind, Shape> = {
  table: (w, d) => [...legs(w, d, 0.03, 0.07, 0.62), block(0, 0, w, d, 0.62, 0.7)],
  coffee: (w, d) => [
    block(0.05, 0.05, w - 0.05, d - 0.05, 0, 0.06),
    block(0.12, 0.12, 0.2, d - 0.12, 0.06, 0.34),
    block(w - 0.2, 0.12, w - 0.12, d - 0.12, 0.06, 0.34),
    block(0, 0, w, d, 0.34, 0.4),
  ],
  desk: (w, d) => [
    block(0, 0, 0.3, d, 0, 0.64),
    block(w - 0.08, 0, w, d, 0, 0.64),
    block(0, 0, w, d, 0.64, 0.71),
    block(0.15, 0.1, 0.27, 0.22, 0.71, 1.02),
    block(w / 2 - 0.1, 0.08, w / 2 + 0.35, 0.14, 0.75, 1.05),
  ],
  chair: (w, d) => [block(0.02, 0.02, w - 0.02, d - 0.02, 0.1, 0.42), block(0, 0, w, 0.07, 0.1, 0.86)],
  stool: (w, d) => [...legs(w, d, 0.05, 0.05, 0.43), block(0.03, 0.03, w - 0.03, d - 0.03, 0.42, 0.5)],
  counter: (w, d) => [
    block(0, 0, w, d, 0, 0.84),
    block(-0.03, 0, w + 0.03, d + 0.04, 0.84, 0.92),
  ],
  island: (w, d) => [block(0, 0, w, d, 0, 0.84), block(-0.05, -0.05, w + 0.05, d + 0.05, 0.84, 0.92)],
  fridge: (w, d) => [block(0, 0, w, d, 0, 1.02), block(0, 0, w, d, 1.05, 1.62), block(0.07, d, 0.12, d + 0.04, 0.6, 1.5)],
  shelf: (w, d) => [
    block(0, 0, w, d, 0, 0.5),
    block(0.1, 0.05, 0.35, d - 0.05, 0.5, 0.76),
    block(0.55, 0.05, 0.85, d - 0.05, 0.5, 0.68),
  ],
  bookcase: (w, d) => [
    block(0, 0, w, 0.04, 0, 1.4),
    block(0, 0, 0.05, d, 0, 1.4),
    block(w - 0.05, 0, w, d, 0, 1.4),
    ...[0, 0.44, 0.89, 1.35].map((z) => block(0.02, 0.02, w - 0.02, d, z, z + 0.05)),
  ],
  wardrobe: (w, d) => [
    block(0, 0, w, d - 0.03, 0, 1.5),
    block(0.03, d - 0.03, w / 2 - 0.01, d, 0.05, 1.46),
    block(w / 2 + 0.01, d - 0.03, w - 0.03, d, 0.05, 1.46),
    block(w / 2 - 0.09, d, w / 2 - 0.05, d + 0.03, 0.62, 0.9),
    block(w / 2 + 0.05, d, w / 2 + 0.09, d + 0.03, 0.62, 0.9),
  ],
  dresser: (w, d) => [
    block(0, 0, w, d, 0, 0.36),
    block(0, 0, w, d, 0.38, 0.74),
    ...[0.18, 0.56].map((z) => block(w / 2 - 0.12, d, w / 2 + 0.12, d + 0.025, z, z + 0.05)),
    block(w * 0.6, d * 0.3, w * 0.8, d * 0.7, 0.74, 1),
  ],
  bin: (w, d) => [block(0, 0, w, d, 0, 0.5)],
  box: (w, d) => [block(0, 0, w, d, 0, 0.28)],
  tv: (w, d) => [block(0, 0, w, d, 0, 0.42), block(w * 0.12, d * 0.3, w * 0.88, d * 0.45, 0.46, 1.08)],
  sofa: (w, d) => [
    block(0, 0, w, 0.22, 0, 0.86),
    block(0, 0.22, 0.2, d, 0, 0.6),
    block(w - 0.2, 0.22, w, d, 0, 0.6),
    block(0.2, 0.22, w / 2 - 0.01, d - 0.03, 0, 0.46),
    block(w / 2 + 0.01, 0.22, w - 0.2, d - 0.03, 0, 0.46),
  ],
  bed: (w, d) => [
    block(0, 0, w, 0.08, 0, 0.98),
    block(0.02, 0.08, w - 0.02, d, 0, 0.26),
    block(0.04, 0.1, w - 0.04, 0.72, 0.26, 0.5),
    block(0.02, 0.72, w - 0.02, d - 0.02, 0.26, 0.54),
    block(0.14, 0.16, w / 2 - 0.06, 0.52, 0.5, 0.62),
    block(w / 2 + 0.06, 0.16, w - 0.14, 0.52, 0.5, 0.62),
  ],
  dogbed: (w, d) => [
    block(0, 0, w, d, 0, 0.08),
    block(0, 0, w, 0.12, 0, 0.24),
    block(0, 0.12, 0.12, d - 0.12, 0, 0.24),
    block(w - 0.12, 0.12, w, d - 0.12, 0, 0.24),
    block(0, d - 0.12, w, d, 0, 0.16),
  ],
  toilet: (w, d) => [block(0.02, 0, w - 0.02, 0.2, 0, 0.78), block(0.05, 0.2, w - 0.05, d, 0, 0.42)],
  sink: (w, d) => [block(0, 0, w, d, 0, 0.7), block(0, 0, w, d, 0.7, 0.8), block(w / 2 - 0.2, 0.14, w / 2 + 0.2, d - 0.06, 0.8, 0.81), block(w / 2 - 0.03, 0.03, w / 2 + 0.03, 0.2, 0.8, 0.98)],
  tub: (w, d) => [block(0, 0, w, d, 0, 0.5), block(0.14, 0.14, w - 0.14, d - 0.14, 0.44, 0.52), block(w - 0.1, d / 2 - 0.05, w - 0.04, d / 2 + 0.05, 0.5, 0.72)],
  washer: (w, d) => [
    block(0, 0, w, d, 0, 0.86),
    block(w / 2 - 0.2, d, w / 2 + 0.2, d + 0.03, 0.2, 0.6),
    block(w / 2 - 0.15, d + 0.02, w / 2 + 0.15, d + 0.045, 0.25, 0.55),
    block(0.07, d, 0.3, d + 0.02, 0.7, 0.78),
  ],
  piano: (w, d) => [
    block(0, 0, w, d - 0.24, 0, 1.06),
    block(0, d - 0.26, w, d, 0.52, 0.64),
    block(0.06, d - 0.22, w - 0.06, d - 0.01, 0.64, 0.67),
    block(0.04, d - 0.1, 0.12, d - 0.02, 0, 0.52),
    block(w - 0.12, d - 0.1, w - 0.04, d - 0.02, 0, 0.52),
  ],
  drums: (w, d) => [
    block(w / 2 - 0.3, d / 2 - 0.2, w / 2 + 0.3, d / 2 + 0.4, 0, 0.5),
    block(0.05, 0.1, 0.5, 0.55, 0, 0.6),
    block(w - 0.5, 0.1, w - 0.05, 0.55, 0, 0.66),
    block(w / 2 - 0.2, 0, w / 2 + 0.2, 0.3, 0, 0.42),
  ],
  plant: (w, d) => [block(0.06, 0.06, w - 0.06, d - 0.06, 0, 0.32)],
  lamp: (w, d) => [
    block(0.05, 0.05, w - 0.05, d - 0.05, 0, 0.05),
    block(w / 2 - 0.02, d / 2 - 0.02, w / 2 + 0.02, d / 2 + 0.02, 0.05, 1.1),
    block(0, 0, w, d, 1.1, 1.42),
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
  block(x - LEAF_REACH_M, y - LEAF_REACH_M, x + LEAF_REACH_M, y + LEAF_REACH_M, 0.3, 1.3);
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

// The camera of the picture looks along this line, so it says what the visitor sees. Each place needs a
// free line from the left, the middle, and the right of the dog, over furniture and the low walls.
const LOW_WALL_M = 0.55;
export const isInPlainView = ([x, y]: Point): boolean =>
  [-0.15, 0, 0.15].every((side) =>
    Array.from({ length: 50 }, (_, i) => i * 0.05).every((far) => {
      const [a, b, z] = [x + side + far * TOWARDS_CAMERA[0], y - side + far * TOWARDS_CAMERA[2], 0.12 + far * TOWARDS_CAMERA[1]];
      return !(z < LOW_WALL_M && isInWall([a, b])) && !ALL_BLOCKS.some((thing) => holds(thing, a, b, z));
    }),
  );

// Claude sees his room, and up to 6 m through an open door (demo_home.py). So your car does too.
const FAR_M = 6;
export const carSees = (car: Point, dog: Point): boolean =>
  (roomAt(car) === roomAt(dog) || distance(car, dog) <= FAR_M) && canSee([...car, EYE_M], dog);
