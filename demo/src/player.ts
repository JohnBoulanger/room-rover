// Your car. It speeds up and turns with a little weight, and it slides along what it hits.
import { isFree } from "./grid.ts";
import { distance, PLAYER_START, type Point } from "./home.ts";
import { easing } from "./motion.ts";

export const TOP_SPEED_MPS = 3.3;
const REVERSE_MPS = 1.5;
const TURN_RADPS = 2.45;
const BETWEEN_CARS_M = 0.38;
const TRAIL_STEP_M = 0.15;

// Both from -1 to 1: forward and to the right are positive.
export type Drive = { forward: number; right: number };

export class PlayerCar {
  at: Point = PLAYER_START;
  heading = 0;
  speed = 0;
  turning = 0;
  driven = 0;
  readonly trail: Point[] = [PLAYER_START];

  step(dt: number, { forward, right }: Drive): void {
    const wantedTurn = right * TURN_RADPS * (this.speed < -0.1 ? -1 : 1);
    this.turning += (wantedTurn - this.turning) * easing(dt, right === 0 ? 12 : 7);
    this.heading += this.turning * dt;
    const wantedSpeed = forward * (forward < 0 ? REVERSE_MPS : TOP_SPEED_MPS);
    this.speed += (wantedSpeed - this.speed) * easing(dt, forward === 0 ? 5 : 3.2);
    if (Math.abs(this.speed) < 0.03) return;
    const wanted = this.speed * dt;
    const moved = this.move(Math.cos(this.heading) * wanted, Math.sin(this.heading) * wanted);
    if (moved < Math.abs(wanted) * 0.4) this.speed *= 1 - Math.min(1, dt * 9);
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
      if (isFree(next)) {
        this.place(next);
        return;
      }
    }
  }
}
