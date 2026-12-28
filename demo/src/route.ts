// Drives your car to a place by itself, for the button "Next room" of the house tour.
import { cellAt, hasFreeWay, lengthOf, nearestFree, shortestWay } from "./grid.ts";
import { distance, type Point } from "./home.ts";
import { clamp } from "./motion.ts";
import { type Drive, type PlayerCar, towards } from "./player.ts";

const LOOK_AHEAD_M = 1.2;
const THERE_M = 0.16;

export class Route {
  private readonly points: Point[];

  constructor(from: Point, to: Point) {
    const end = nearestFree(to);
    const goal = end && cellAt(end);
    const way = goal === undefined ? undefined : shortestWay(from, (point) => cellAt(point) === goal);
    this.points = way?.slice(1) ?? [];
  }

  get isDone(): boolean {
    return this.points.length === 0;
  }

  // Heads for the farthest near point that the car can reach in a straight line.
  drive({ at }: PlayerCar): Drive {
    const { points } = this;
    const far = points.findIndex((point) => distance(point, at) > LOOK_AHEAD_M);
    const near = points.slice(0, far < 0 ? points.length : far + 1);
    const next = near.findLastIndex((point) => hasFreeWay(at, point));
    if (next > 0) points.splice(0, next);
    if (points.length === 1 && distance(points[0]!, at) < THERE_M) points.pop();
    const goal = points[0];
    if (goal === undefined) return undefined;
    const left = distance(at, goal) + lengthOf(points);
    return towards([goal[0] - at[0], goal[1] - at[1]], clamp(left / 0.7, 0.25, 1));
  }
}
