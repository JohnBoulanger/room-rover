// The land around the house: the street and the front garden in the south, and the back garden in
// the north. It is only for the eye: no car leaves the house. Every thing is a few boxes, in metres
// on the same map as the house, and z starts at the grass.
import { type Box, HOME_DEPTH, HOME_WIDTH, roomAt } from "./home.ts";
import { GARDEN } from "./look.ts";

export type GardenTint = keyof typeof GARDEN;
export type GardenBlock = { x0: number; y0: number; x1: number; y1: number; z0: number; z1: number; tint: GardenTint };

export const LAND: Box = [-5.5, -7, HOME_WIDTH + 5.5, 21.5];
export const STREET: Box = [-60, 24, HOME_WIDTH + 60, 29.5];
// The front door is in the corner between the study and the music room.
export const PORCH: Box = [16.52, 14.42, 18.93, 17.2];
export const FRONT_PATH: Box = [17.05, 17.2, 18.4, 21.7];
export const DRIVEWAY: Box = [24.8, 15.4, 28.4, 24];
const PATIO: Box = [9.4, -4.6, 16.2, -0.3];

const slab = ([x0, y0, x1, y1]: Box, z0: number, z1: number, tint: GardenTint): GardenBlock => ({ x0, y0, x1, y1, z0, z1, tint });
const block = (x: number, y: number, w: number, d: number, z0: number, z1: number, tint: GardenTint): GardenBlock =>
  slab([x - w / 2, y - d / 2, x + w / 2, y + d / 2], z0, z1, tint);
const steps = (from: number, to: number, step: number): number[] => Array.from({ length: Math.floor((to - from) / step + 1e-6) + 1 }, (_, i) => from + i * step);

// The same numbers at each start, so the garden never changes.
function numbers(seed: number): () => number {
  let state = seed;
  return () => ((state = (state * 16807) % 2147483647) / 2147483647);
}

const tree = (x: number, y: number, size: number): GardenBlock[] => [
  block(x, y, 0.32 * size, 0.32 * size, 0, 0.8 * size, "trunk"),
  block(x, y, 1.7 * size, 1.7 * size, 0.6 * size, 1.3 * size, "leaf"),
  block(x, y, 1.2 * size, 1.2 * size, 1.3 * size, 1.8 * size, "leafLight"),
  block(x, y, 0.65 * size, 0.65 * size, 1.8 * size, 2.15 * size, "leafTop"),
];

const flower = (x: number, y: number, tint: GardenTint): GardenBlock[] => [
  block(x, y, 0.09, 0.09, 0, 0.24, "leaf"), block(x, y, 0.24, 0.24, 0.24, 0.38, tint),
];

const PETALS: GardenTint[] = ["white", "pink", "violet", "blue"];

// Earth with rows of flowers, in front of a wall.
function flowerBed(bed: Box): GardenBlock[] {
  const [left, top, right, bottom] = bed;
  const rows = [top + 0.22, bottom - 0.22];
  const plants = rows.flatMap((y, row) => steps(left + 0.25 + row * 0.2, right - 0.2, 0.42).flatMap((x, i) => flower(x, y, PETALS[(i + row) % 4]!)));
  return [slab(bed, 0, 0.06, "earth"), ...plants];
}

// A white fence. It starts and ends at a post.
function fence(x0: number, y0: number, x1: number, y1: number): GardenBlock[] {
  const isFlat = y0 === y1;
  const posts = isFlat ? steps(x0, x1, 0.6).map((x) => block(x, y0, 0.2, 0.12, 0, 0.8, "white")) : steps(y0, y1, 0.6).map((y) => block(x0, y, 0.12, 0.2, 0, 0.8, "white"));
  const half = isFlat ? [0, 0.035] : [0.035, 0];
  const rails = [0.25, 0.55].map((z) => slab([x0 - half[0]!, y0 - half[1]!, x1 + half[0]!, y1 + half[1]!], z, z + 0.1, "white"));
  return [...posts, ...rails];
}

const hedge = (box: Box): GardenBlock[] => [slab(box, 0, 0.85, "leaf"), slab([box[0] + 0.1, box[1] + 0.1, box[2] - 0.1, box[3] - 0.1], 0.85, 0.95, "leafLight")];

function borders(): GardenBlock[] {
  const [left, top, right, bottom] = LAND;
  const [gate, drive] = [[FRONT_PATH[0] - 0.2, FRONT_PATH[2] + 0.2], [DRIVEWAY[0] - 0.3, DRIVEWAY[2] + 0.3]] as const;
  return [
    ...fence(left, top, right, top), ...fence(left, top, left, 14), ...fence(right, top, right, 14),
    ...hedge([left - 0.3, 14.3, left + 0.4, bottom]), ...hedge([right - 0.4, 14.3, right + 0.3, bottom]),
    ...fence(left + 0.7, bottom, gate[0], bottom), ...fence(gate[1], bottom, drive[0], bottom), ...fence(drive[1], bottom, right - 0.7, bottom),
  ];
}

function street(): GardenBlock[] {
  const [left, top, right, bottom] = STREET;
  const pavement: Box = [left, 22.1, right, 23.7];
  return [
    slab([left, top, right, bottom], 0, 0.02, "road"),
    slab(pavement, 0, 0.05, "pavement"), slab([left, 23.7, right, top], 0, 0.09, "white"), slab([left, bottom, right, bottom + 0.3], 0, 0.09, "white"),
    ...steps(left, right, 1.6).map((x) => slab([x, pavement[1], x + 0.06, pavement[3]], 0.05, 0.06, "joint")),
    ...steps(left, right, 2.4).map((x) => block(x, (top + bottom) / 2, 1.2, 0.14, 0.02, 0.03, "white")),
  ];
}

function front(): GardenBlock[] {
  const [left, top, right, bottom] = PORCH;
  const door = (left + right) / 2;
  const planks = steps(top + 0.35, bottom - 0.1, 0.35).map((y) => slab([left, y, right, y + 0.05], 0.13, 0.14, "plankLine"));
  const stones = steps(FRONT_PATH[1] + 0.15, FRONT_PATH[3] - 0.5, 0.92).map((y, i) => block(door + (i % 2 ? 0.06 : -0.06), y + 0.35, 1.3, 0.74, 0, 0.05, "stone"));
  const pots = [left + 0.35, right - 0.35].flatMap((x) => [block(x, bottom - 0.4, 0.42, 0.42, 0.13, 0.5, "blue"), block(x, bottom - 0.4, 0.6, 0.6, 0.5, 0.95, "leafLight"), block(x, bottom - 0.4, 0.3, 0.3, 0.95, 1.05, "pink")]);
  return [
    slab(PORCH, 0, 0.13, "plank"), ...planks, ...stones, ...pots,
    // The door is cut at the height of the walls, as all of the house is.
    block(door, top - 0.05, 1.3, 0.12, 0.13, 0.78, "white"), block(door, top, 1.02, 0.1, 0.13, 0.74, "door"), block(door + 0.36, top + 0.07, 0.08, 0.06, 0.45, 0.53, "white"),
    block(door, top + 0.5, 1.1, 0.6, 0.14, 0.17, "violet"),
    ...flowerBed([10.1, 17.2, 16.2, 18.05]), ...flowerBed([0.3, 15.7, 9.6, 16.55]), ...flowerBed([19.4, 16.35, 23.6, 17.2]),
    // The letter box.
    block(19.2, 21.0, 0.12, 0.12, 0, 0.8, "trunk"), block(19.2, 21.0, 0.36, 0.62, 0.8, 1.15, "blue"), block(19.2, 21.32, 0.26, 0.03, 0.88, 1.08, "white"),
  ];
}

function driveway(): GardenBlock[] {
  const [left, , right] = DRIVEWAY;
  const [x, y] = [(left + right) / 2, 18.3];
  const wheels = [-1.25, 1.25].flatMap((dy) => [-0.82, 0.82].map((dx) => block(x + dx, y + dy, 0.24, 0.66, 0.05, 0.65, "tyre")));
  return [
    slab(DRIVEWAY, 0, 0.06, "pavement"), ...steps(DRIVEWAY[1] + 1.8, DRIVEWAY[3] - 1, 1.8).map((at) => slab([left, at, right, at + 0.06], 0.06, 0.07, "joint")),
    // The car of the family. Its front looks at the street.
    ...wheels, block(x, y, 1.75, 4.1, 0.32, 0.85, "carPaint"), block(x, y - 0.25, 1.5, 2.2, 0.85, 1.3, "glass"), block(x, y - 0.25, 1.54, 1.9, 1.3, 1.4, "carPaint"),
    ...[-0.55, 0.55].map((dx) => block(x + dx, y + 2.06, 0.32, 0.06, 0.55, 0.72, "white")),
  ];
}

function back(): GardenBlock[] {
  const [left, top, right, bottom] = PATIO;
  const table = [12.8, -2.4] as const;
  const joints = [...steps(left + 0.85, right - 0.2, 0.85).map((x) => slab([x, top, x + 0.05, bottom], 0.06, 0.07, "joint")), ...steps(top + 0.85, bottom - 0.2, 0.85).map((y) => slab([left, y, right, y + 0.05], 0.06, 0.07, "joint"))];
  const chairs = ([[-1.25, 0], [1.25, 0], [0, -1.15], [0, 1.15]] as const).flatMap(([dx, dy]) => [
    block(table[0] + dx, table[1] + dy, 0.55, 0.55, 0.06, 0.46, "blue"),
    dx === 0 ? block(table[0], table[1] + dy * 1.24, 0.55, 0.1, 0.46, 0.95, "blue") : block(table[0] + dx * 1.22, table[1], 0.1, 0.55, 0.46, 0.95, "blue"),
  ]);
  const beds = [-5.6, -3.9].flatMap((y) => [
    block(4, y, 5.2, 1.15, 0, 0.3, "trunk"), block(4, y, 4.95, 0.9, 0.3, 0.33, "earth"),
    ...steps(1.9, 6.2, 0.6).map((x, i) => block(x, y, 0.36, 0.42, 0.33, 0.5 + (i % 3) * 0.08, y < -5 ? "leafTop" : i % 2 ? "leaf" : "violet")),
  ]);
  const washing = ([[0, 0.8, "blue"], [1.05, 0.55, "white"], [1.85, 0.7, "pink"], [2.8, 0.75, "violet"]] as const).map(([dy, d, tint]) => block(31.8, 2.4 + dy + d / 2, 0.05, d, 0.85, 1.55, tint));
  return [
    slab(PATIO, 0, 0.06, "stone"), ...joints,
    // The back door of the kitchen, all glass.
    block(12.8, -0.12, 2.3, 0.1, 0.1, 0.74, "white"), ...[-0.55, 0.55].map((dx) => block(12.8 + dx, -0.16, 0.98, 0.1, 0.14, 0.7, "glass")),
    block(...table, 0.14, 0.14, 0.06, 2.1, "white"), block(...table, 1.5, 1.4, 0.68, 0.76, "plank"), ...chairs,
    block(...table, 2.3, 2.3, 1.95, 2.05, "white"), block(...table, 1.5, 1.5, 2.05, 2.2, "blue"), block(...table, 0.7, 0.7, 2.2, 2.32, "white"),
    ...beds,
    // The dog house. It is empty, because he hides indoors.
    block(20.2, -3.6, 1.3, 1.4, 0, 0.85, "white"), block(20.2, -2.89, 0.6, 0.04, 0, 0.6, "tyre"),
    ...[0, 1, 2, 3].map((i) => block(20.2, -3.6, 1.6 - i * 0.4, 1.6, 0.85 + i * 0.16, 1.01 + i * 0.16, "door")),
    block(21.5, -2.9, 0.42, 0.42, 0, 0.14, "blue"), block(21.5, -2.9, 0.28, 0.28, 0.14, 0.15, "glass"),
    // The washing on its line.
    ...[2.1, 6.4].map((y) => block(31.8, y, 0.12, 0.12, 0, 1.65, "trunk")), block(31.8, 4.25, 0.03, 4.3, 1.55, 1.58, "white"), ...washing,
  ];
}

const TREES: readonly (readonly [number, number, number])[] = [
  [-3, -4.6, 1.3], [-3.2, 3.5, 1.05], [-3, 10.5, 1.2], [-2.6, 18.6, 1.15], [6.6, 19.6, 0.95], [13.2, 20, 1.05], [22, 19.6, 0.95],
  [24.6, -4.6, 1.2], [28.4, -5.2, 0.95], [32, -4.4, 1.35], [32, 10.6, 1.15], [31.8, 18.7, 1.1], [18, -5.6, 0.85],
];

// Trees beyond the fence and across the street, at places by chance.
function treesOutside(): GardenBlock[] {
  const next = numbers(7);
  const [left, top, right, bottom] = LAND;
  const places: [number, number, number][] = [];
  for (let i = 0; i < 700; i++) {
    const [x, y, size] = [-32 + next() * 94, -28 + next() * 78, 0.95 + next() * 0.55];
    const isOnLand = x > left - 2 && x < right + 2 && y > top - 2 && y < bottom + 2;
    const isOnStreet = y > 20 && y < STREET[3] + 2;
    if (!isOnLand && !isOnStreet && places.every(([a, b]) => Math.hypot(a - x, b - y) > 4.4)) places.push([x, y, size]);
  }
  return places.flatMap((place) => tree(...place));
}

const isNear = (x: number, y: number, [left, top, right, bottom]: Box, gap: number): boolean => x > left - gap && x < right + gap && y > top - gap && y < bottom + gap;

// Loose flowers in the grass, away from everything else on the land.
function looseFlowers(): GardenBlock[] {
  const next = numbers(11);
  const taken: Box[] = [[-0.4, -0.4, HOME_WIDTH + 0.4, HOME_DEPTH + 1.4], PATIO, DRIVEWAY, [16, 14, 20, 21.7], [0.8, -6.6, 7.2, -3], [19, -4.8, 22.2, -2.4]];
  const flowers: GardenBlock[] = [];
  for (let i = 0; i < 150; i++) {
    const [x, y] = [LAND[0] + 1 + next() * (LAND[2] - LAND[0] - 2), LAND[1] + 0.6 + next() * (LAND[3] - LAND[1] - 1.2)];
    if (taken.every((box) => !isNear(x, y, box, 0.3))) flowers.push(...flower(x, y, PETALS[i % 4]!));
  }
  return flowers;
}

export const GARDEN_BLOCKS: readonly GardenBlock[] = [
  ...street(), ...borders(), ...front(), ...driveway(), ...back(), ...TREES.flatMap((place) => tree(...place)), ...treesOutside(), ...looseFlowers(),
];

export const isIndoors = ({ x0, y0, x1, y1 }: GardenBlock): boolean =>
  steps(x0, x1, Math.max(0.05, (x1 - x0) / 4)).some((x) => steps(y0, y1, Math.max(0.05, (y1 - y0) / 4)).some((y) => roomAt([x, y]) !== undefined));
