// The laser scanner of your car in the robot view. As in packages/sim (mapping_world.py), it sends
// 360 rays, one for each degree, up to 6 m. A ray stops at the first wall or piece of furniture.
import { cellAt, CELLS, centreOf, isFree } from "./grid.ts";
import { type Box, footprint, FURNITURE, type Point, WALLS } from "./home.ts";

const RAYS = 360;
export const RANGE_M = 6;
const WALL_HALF_M = 0.08;
const STEP_M = 0.12;
const THINGS: readonly Box[] = [
  ...WALLS.map(([x0, y0, x1, y1]): Box => [x0 - WALL_HALF_M, y0 - WALL_HALF_M, x1 + WALL_HALF_M, y1 + WALL_HALF_M]),
  ...FURNITURE.map(footprint),
];

// How far a ray goes before it hits the box, or Infinity when it misses.
export function reachOf([x, y]: Point, cos: number, sin: number, [left, top, right, bottom]: Box): number {
  const [a, b] = [(left - x) / cos, (right - x) / cos];
  const [c, d] = [(top - y) / sin, (bottom - y) / sin];
  const enters = Math.max(Math.min(a, b), Math.min(c, d));
  const leaves = Math.min(Math.max(a, b), Math.max(c, d));
  return enters >= 0 && enters <= leaves ? enters : Infinity;
}

export function reachAt(at: Point, angle: number): number {
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  return Math.min(RANGE_M, ...THINGS.map((box) => reachOf(at, cos, sin, box)));
}

type Scan = { cells: Set<number>; hits: Point[] };

export function scanFrom(at: Point): Scan {
  const cells = new Set<number>();
  const hits: Point[] = [];
  for (let ray = 0; ray < RAYS; ray++) {
    // The small turn keeps a ray from running exactly along a wall.
    const angle = ((ray + 0.013) * Math.PI * 2) / RAYS;
    const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
    const reach = reachAt(at, angle);
    for (let away = 0; away < reach; away += STEP_M) {
      const cell = cellAt([at[0] + cos * away, at[1] + sin * away]);
      if (cell !== undefined) cells.add(cell);
    }
    if (reach < RANGE_M) hits.push([at[0] + cos * reach, at[1] + sin * reach]);
  }
  return { cells, hits };
}

const OPEN_CELLS = Array.from({ length: CELLS }, (_, cell) => cell).filter((cell) => isFree(centreOf(cell)));

// The part of the floor that a car can stand on and that the scanner has seen, from 0 to 1.
export const partSeen = (seen: Uint8Array): number =>
  OPEN_CELLS.filter((cell) => seen[cell]).length / OPEN_CELLS.length;
