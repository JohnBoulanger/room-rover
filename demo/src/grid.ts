// The floor as squares of 0.25 m, the same squares as the path grid of the house world. The race
// uses it to stop the cars at walls and furniture and to know what can be seen past a wall.
import { type Box, distance, footprint, FURNITURE, HOME_DEPTH, HOME_WIDTH, type Point, roomAt, WALLS } from "./home.ts";

export const CELL = 0.25;
export const COLUMNS = HOME_WIDTH / CELL;
export const ROWS = HOME_DEPTH / CELL;
export const CELLS = COLUMNS * ROWS;
export const SIGHT_M = 1.6;

const WALL_HALF = 0.13;
const CAR_TO_WALL = 0.22;
const CAR_TO_FURNITURE = 0.16;
const RAY_STEP = 0.08;

export const centreOf = (cell: number): Point => [
  ((cell % COLUMNS) + 0.5) * CELL,
  (Math.floor(cell / COLUMNS) + 0.5) * CELL,
];

export function cellAt([x, y]: Point): number | undefined {
  const inside = x >= 0 && y >= 0 && x < HOME_WIDTH && y < HOME_DEPTH;
  return inside ? Math.floor(y / CELL) * COLUMNS + Math.floor(x / CELL) : undefined;
}

const near = ([x, y]: Point, [left, top, right, bottom]: Box, margin: number): boolean =>
  x > left - margin && x < right + margin && y > top - margin && y < bottom + margin;

const isWall: boolean[] = [];
const isBlocked: boolean[] = [];
export const isFloor: boolean[] = [];
for (let cell = 0; cell < CELLS; cell++) {
  const point = centreOf(cell);
  const floor = roomAt(point) !== undefined;
  isFloor.push(floor);
  isWall.push(!floor || WALLS.some((wall) => near(point, wall, WALL_HALF)));
  isBlocked.push(
    !floor ||
      WALLS.some((wall) => near(point, wall, CAR_TO_WALL)) ||
      FURNITURE.some((thing) => near(point, footprint(thing), CAR_TO_FURNITURE)),
  );
}

export function isFree(point: Point): boolean {
  const cell = cellAt(point);
  return cell !== undefined && isBlocked[cell] === false;
}

export function isInWall(point: Point): boolean {
  const cell = cellAt(point);
  return cell === undefined || isWall[cell] === true;
}

export function hasClearLine(from: Point, to: Point): boolean {
  const steps = Math.ceil(distance(from, to) / RAY_STEP);
  for (let step = 1; step < steps; step++) {
    const part = step / steps;
    if (isInWall([from[0] + (to[0] - from[0]) * part, from[1] + (to[1] - from[1]) * part])) return false;
  }
  return true;
}

// Both cars win in the same way: near the dog, with no wall between.
export const isAtTheDog = (car: Point, dog: Point): boolean => distance(car, dog) < SIGHT_M && hasClearLine(car, dog);

// The shortest way over free squares, or undefined when there is none (Dijkstra's algorithm).
export function shortestWay(from: Point, isGoal: (point: Point) => boolean): Point[] | undefined {
  const start = cellAt(from);
  if (start === undefined) return undefined;
  const cost = new Float64Array(CELLS).fill(Infinity);
  const previous = new Int32Array(CELLS).fill(-1);
  const open = new Set([start]);
  cost[start] = 0;
  while (open.size > 0) {
    let cell = -1;
    for (const other of open) if (cell < 0 || cost[other]! < cost[cell]!) cell = other;
    open.delete(cell);
    if (isGoal(centreOf(cell))) {
      const way: Point[] = [];
      for (let at = cell; at >= 0; at = previous[at]!) way.unshift(centreOf(at));
      return way;
    }
    for (const [dx, dy] of NEIGHBOURS) {
      const column = (cell % COLUMNS) + dx;
      const next = cell + dy * COLUMNS + dx;
      if (column < 0 || column >= COLUMNS || isBlocked[next] !== false) continue;
      if (dx !== 0 && dy !== 0 && (isBlocked[cell + dx] || isBlocked[cell + dy * COLUMNS])) continue;
      const total = cost[cell]! + Math.hypot(dx, dy) * CELL;
      if (total < cost[next]! - 1e-9) {
        cost[next] = total;
        previous[next] = cell;
        open.add(next);
      }
    }
  }
  return undefined;
}

const NEIGHBOURS: readonly Point[] = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

export const lengthOf = (way: readonly Point[]): number =>
  way.reduce((sum, point, i) => (i === 0 ? 0 : sum + distance(way[i - 1]!, point)), 0);
