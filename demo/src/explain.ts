// "How it works": four short scenes in the same house. A rover acts out each one, and signs on the map
// tell the points one after the other. It plays no recorded search, and tests/explain.test.ts checks
// that README.md or the dev log holds each number.
import { CELLS, isFree, shortestWay } from "./grid.ts";
import { distance, type Point } from "./home.ts";
import { scanFrom } from "./lidar.ts";
import type { Stack } from "./picture.ts";
import { smoothTrail } from "./run.ts";

export type Sign = {
  words: string;
  // On the rover, or at a place on the map.
  at: Point | "rover";
  // Its height above the floor in metres, and the second in which it appears.
  z: number;
  after: number;
  look: "claude" | "dark" | "plain";
  // Below the place, when another sign is above it.
  isBelow?: true;
};
type Stop = {
  title: string;
  text: string;
  signs: readonly Sign[];
  // What is in the middle of the picture, and how many metres fit in its height.
  middle: Point;
  high: number;
  // The rover waits, and then drives.
  way?: { from: Point; to: Point; after: number };
  // The part of the house that the rover knows before it drives. All other parts are dark.
  knows?: readonly Point[];
  stacks?: readonly Stack[];
  link: { to: "ride" | "robot" | "code"; words: string };
};

export const STOPS: readonly Stop[] = [
  {
    title: "Ask it to find something",
    text: "Tell Room Rover what you lost, like your dog or your keys. It explores a home it has never seen and maps the rooms until it finds it. It runs in simulation for now, and the real car comes later.",
    signs: [
      { words: "Where is my dog?", at: [2.9, 4.12], z: 1.3, after: 0.5, look: "plain" },
      { words: "I will look for him", at: "rover", z: 0.7, after: 1.8, look: "claude" },
    ],
    middle: [5.4, 6.2],
    high: 8.5,
    way: { from: [5.1, 4.9], to: [10.6, 9], after: 3 },
    link: { to: "code", words: "See the code" },
  },
  {
    title: "Claude decides where to look",
    text: "Claude reads the map and picks the next place to check, like the fridge or the sofa. Regular code plans the route and does the driving, so Claude never controls the wheels.",
    signs: [
      { words: "Claude picks: the fridge", at: [14.88, 0.5], z: 2.1, after: 0.5, look: "claude" },
      { words: "Code plans the way", at: [13.6, 4.6], z: 0.02, after: 1.8, look: "plain", isBelow: true },
      { words: "Not explored yet", at: [24.4, 5.4], z: 0.4, after: 3.2, look: "dark" },
    ],
    middle: [14.2, 5.2],
    high: 10.4,
    way: { from: [11.6, 8.9], to: [14.7, 1.5], after: 2.6 },
    knows: [[11.6, 8.9], [12.7, 6.6], [12.9, 5]],
    link: { to: "ride", words: "Ride along with a search" },
  },
  {
    title: "It remembers your home",
    text: "Claude keeps notes on what it saw, like which room is the kitchen and where the sofa is. When you ask for something else later, it starts from those notes. That made repeat searches 28% more efficient.",
    signs: [
      { words: "Now find my keys", at: "rover", z: 0.7, after: 0.5, look: "plain" },
      { words: "Note: the kitchen", at: [12.2, 3.4], z: 1.2, after: 1.6, look: "claude" },
      { words: "Note: a sofa", at: [3.43, 4.35], z: 1.1, after: 2.4, look: "claude" },
    ],
    middle: [7.6, 5],
    high: 10.4,
    way: { from: [11.6, 8.9], to: [6.6, 4.3], after: 3.6 },
    link: { to: "robot", words: "See what the laser sees" },
  },
  {
    title: "Does the AI actually help?",
    text: "I raced Claude against a simple program that just checks the nearest room first. When neither knew where the furniture was, Claude's searches scored 62% higher for finding things by a short route.",
    signs: [
      { words: "Nearest room first", at: [13.2, 9.7], z: 2.2, after: 0.6, look: "dark" },
      { words: "Claude: 62% higher", at: [14.8, 8.1], z: 3.5, after: 1.8, look: "claude" },
    ],
    middle: [14.4, 7.8],
    high: 8.5,
    // Both stand in one row on the screen, so that their heights compare. 8 boxes are 1.6 times 5 boxes, as 0.446 is 1.62 times 0.275.
    stacks: [{ at: [13.2, 9.7], count: 5, who: "program" }, { at: [14.8, 8.1], count: 8, who: "claude" }],
    link: { to: "code", words: "See the code" },
  },
];

const SPEED_MPS = 1.6;
const SCAN_EVERY_M = 0.4;

// Plays one stop. The page makes a new one for each stop.
export class Scene {
  readonly stop: Stop;
  readonly seen = new Uint8Array(CELLS);
  readonly way: readonly Point[];
  at: Point | undefined;
  heading = 0;
  private clock = 0;
  private index = 0;
  private scannedAt: Point | undefined;

  constructor(stop: Stop) {
    this.stop = stop;
    const { way } = stop;
    this.way = way === undefined ? [] : wayOf(way.from, way.to);
    this.at = this.way[0];
    if (this.way.length > 1) this.face(this.way[1]!);
    for (const place of stop.knows ?? []) this.scan(place);
  }

  get signs(): readonly Sign[] {
    return this.stop.signs.filter(({ after }) => this.clock >= after);
  }

  // The part of the way behind the rover, and the part in front of it.
  get trail(): readonly Point[] {
    return this.way.slice(0, this.index + 1);
  }

  get ahead(): readonly Point[] {
    return this.at === undefined ? [] : [this.at, ...this.way.slice(this.index + 1)];
  }

  // With isStill, the scene is at its end at once.
  step(dt: number, isStill: boolean): void {
    this.clock += isStill ? 1000 : dt;
    const start = this.stop.way?.after ?? Infinity;
    let left = isStill ? Infinity : this.clock > start ? SPEED_MPS * dt : 0;
    while (this.at !== undefined && left > 0 && this.index < this.way.length - 1) {
      const goal = this.way[this.index + 1]!;
      const gap = distance(this.at, goal);
      this.face(goal);
      if (gap > left) {
        const part = left / gap;
        this.at = [this.at[0] + (goal[0] - this.at[0]) * part, this.at[1] + (goal[1] - this.at[1]) * part];
        break;
      }
      left -= gap;
      this.at = goal;
      this.index++;
      if (this.scannedAt === undefined || distance(this.scannedAt, goal) > SCAN_EVERY_M) this.scan(goal);
    }
  }

  private face([x, y]: Point): void {
    if (distance(this.at!, [x, y]) > 0.02) this.heading = Math.atan2(y - this.at![1], x - this.at![0]);
  }

  private scan(at: Point): void {
    this.scannedAt = at;
    for (const cell of scanFrom(at).cells) this.seen[cell] = 1;
  }
}

const NEAR_ENOUGH_M = 0.2;
export function wayOf(from: Point, to: Point): Point[] {
  const way = shortestWay(from, (point) => isFree(point) && distance(point, to) < NEAR_ENOUGH_M) ?? [];
  return smoothTrail(way);
}
