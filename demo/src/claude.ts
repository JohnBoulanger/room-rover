// Claude's car in the race: it plays the acts of a recorded run one after the other.
import { type Act, actsOf, type Run, smoothTrail } from "./run.ts";
import { CELLS } from "./grid.ts";
import { distance, type Point } from "./home.ts";
import { turnBetween, easing } from "./motion.ts";

const SPEED_MPS = 2;
const THINK_S = 0.9;
export const LOOK_S = 1.2;
const PAUSE_S: Record<Act["kind"], number> = { say: THINK_S, drive: 0, look: LOOK_S, found: 0.3, "gave up": 0 };

export class ClaudeCar {
  at: Point;
  heading = 0;
  driven = 0;
  readonly trail: Point[];
  // What Claude said so far, the newest last.
  readonly said: string[] = [];
  // The places where a look did not show the dog.
  readonly lookedAt: Point[] = [];
  // 1 for each square of the floor that the laser of the car saw.
  readonly seen = new Uint8Array(CELLS);
  hasFound = false;
  hasGivenUp = false;
  // From 0 to 1 while the car looks around, otherwise undefined.
  looking: number | undefined;

  private readonly run: Run;
  private readonly acts: Act[];
  private readonly way: Point[];
  private act = 0;
  private waited = 0;
  private index = 0;
  private scan = 0;

  constructor(run: Run) {
    this.run = run;
    this.acts = actsOf(run);
    this.way = smoothTrail(run.trail);
    this.at = this.way[0]!;
    this.trail = [this.at];
    this.scanUpTo(0);
  }

  step(dt: number): void {
    const act = this.acts[this.act];
    this.looking = undefined;
    if (act === undefined) return;
    if (act.kind === "drive") {
      this.drive(dt, act.to);
      if (this.index >= act.to) this.next();
      return;
    }
    if (this.waited === 0) this.begin(act);
    this.waited += dt;
    if (act.kind === "look") this.looking = Math.min(1, this.waited / LOOK_S);
    if (this.waited >= PAUSE_S[act.kind]) this.next();
  }

  private begin(act: Act): void {
    if (act.kind === "say") this.said.push(act.text);
    if (act.kind === "found") this.hasFound = true;
    if (act.kind === "gave up") this.hasGivenUp = true;
    const last = this.lookedAt.at(-1);
    const isNewPlace = last === undefined || distance(last, this.at) > 0.5;
    const isAtTheReport = this.index === this.run.found_at;
    if (act.kind === "look" && isNewPlace && !isAtTheReport) this.lookedAt.push(this.at);
  }

  private next(): void {
    this.act++;
    this.waited = 0;
  }

  private drive(dt: number, to: number): void {
    let left = SPEED_MPS * dt;
    while (left > 0 && this.index < to) {
      const goal = this.way[this.index + 1]!;
      const gap = distance(this.at, goal);
      if (gap < 1e-4) {
        this.arrive();
        continue;
      }
      const turn = turnBetween(this.heading, Math.atan2(goal[1] - this.at[1], goal[0] - this.at[0]));
      this.heading += turn * easing(dt, 9);
      if (Math.abs(turn) > 0.7) left *= 0.35;
      const part = Math.min(1, left / gap);
      this.at = [this.at[0] + (goal[0] - this.at[0]) * part, this.at[1] + (goal[1] - this.at[1]) * part];
      this.driven += gap * part;
      left -= gap * part;
      if (part === 1) this.arrive();
    }
  }

  private arrive(): void {
    this.index++;
    this.trail.push(this.at);
    this.scanUpTo(this.index);
  }

  private scanUpTo(index: number): void {
    for (let scan = this.run.scans[this.scan]; scan !== undefined && scan.trail_index <= index; scan = this.run.scans[this.scan]) {
      for (const cell of scan.cells) this.seen[cell] = 1;
      this.scan++;
    }
  }
}
