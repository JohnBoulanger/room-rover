// Your car. It turns to the way that you push it, it speeds up with a little weight, and it slides
// along what it hits.
import { isFree } from "./grid.ts";
import { distance, PLAYER_START, type Point } from "./home.ts";
import { clamp, easing, turnBetween } from "./motion.ts";

export const TOP_SPEED_MPS = 3.3;
const TURN_RADPS = 9;
const BETWEEN_CARS_M = 0.38;
const TRAIL_STEP_M = 0.15;
const NUDGE_M = 0.45;

// The way to go, in radians on the map, and the part of the top speed. Undefined stops the car.
export type Drive = { heading: number; part: number } | undefined;

export const towards = ([x, y]: Point, part: number): Drive =>
  x === 0 && y === 0 ? undefined : { heading: Math.atan2(y, x), part };

export class PlayerCar {
  at: Point = PLAYER_START;
  heading = 0;
  speed = 0;
  driven = 0;
  readonly trail: Point[] = [PLAYER_START];

  step(dt: number, drive: Drive): void {
    const turn = drive === undefined ? 0 : turnBetween(this.heading, drive.heading);
    this.heading += clamp(turn * easing(dt, 14), -TURN_RADPS * dt, TURN_RADPS * dt);
    const wantedSpeed = drive === undefined ? 0 : TOP_SPEED_MPS * drive.part * Math.max(0, Math.cos(turn));
    this.speed += (wantedSpeed - this.speed) * easing(dt, wantedSpeed < this.speed ? 9 : 4.5);
    const wanted = this.speed * dt;
    if (wanted < 1e-4) return;
    const [cos, sin] = [Math.cos(this.heading), Math.sin(this.heading)];
    if (this.move(cos * wanted, sin * wanted) > wanted * 0.4) return;
    // Caught on the edge of a door: slide to the side that is open.
    const side = [1, -1].find((way) =>
      isFree([this.at[0] + cos * 0.3 - sin * way * NUDGE_M, this.at[1] + sin * 0.3 + cos * way * NUDGE_M]),
    );
    if (side !== undefined && this.move(-sin * side * wanted * 0.7, cos * side * wanted * 0.7) > 0) return;
    this.speed *= 1 - Math.min(1, dt * 9);
  }

  // Goes the whole way, or only along the wall when the wall is in the way.
  private move(dx: number, dy: number): number {
    const [x, y] = this.at;
    const tries: Point[] = [[x + dx, y + dy], [x + dx, y], [x, y + dy]];
    const next = tries.find((point) => isFree(point) && distance(point, this.at) > 1e-4);
    if (next === undefined) return 0;
    const moved = distance(this.at, next);
    this.place(next);
    this.driven += moved;
    return moved;
  }

  private place(point: Point): void {
    this.at = point;
    if (distance(this.trail.at(-1)!, point) > TRAIL_STEP_M) this.trail.push(point);
  }

  // The cars are solid: yours is pushed aside when the two touch.
  keepOff(other: Point): void {
    const gap = distance(other, this.at);
    if (gap >= BETWEEN_CARS_M) return;
    const away = gap > 0.01 ? Math.atan2(this.at[1] - other[1], this.at[0] - other[0]) : this.heading;
    for (const turn of [0, 0.5, -0.5, 1, -1, 1.5, -1.5]) {
      const angle = away + turn;
      const next: Point = [other[0] + Math.cos(angle) * BETWEEN_CARS_M, other[1] + Math.sin(angle) * BETWEEN_CARS_M];
      if (isFree(next)) return this.place(next);
    }
  }
}
