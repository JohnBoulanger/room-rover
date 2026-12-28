// "See like the robot": the same search, but you see only what the laser scanner of the car found.
import { CELLS, isAtTheDog } from "./grid.ts";
import { distance, type Point, type Spot } from "./home.ts";
import { partSeen, scanFrom } from "./lidar.ts";
import { type Drive, PlayerCar } from "./player.ts";
import { carSees } from "./shapes.ts";

const SCAN_EVERY_M = 0.1;
// Two hits nearer than this are one dot.
const DOT_M = 0.1;
// The scanner cannot tell a dog from a chair. The camera can, from this distance.
export const CAMERA_M = 3;

export class RobotSearch {
  readonly player = new PlayerCar();
  readonly spot: Spot;
  readonly seen = new Uint8Array(CELLS);
  readonly hits: Point[] = [];
  mapped = 0;
  isFound = false;
  // Seconds since the car found the dog.
  clock = 0;
  // The camera has the dog.
  seesTheDog = false;
  private readonly dots = new Set<string>();
  private scannedAt: Point | undefined;

  constructor(spot: Spot) {
    this.spot = spot;
    this.scan();
  }

  step(dt: number, drive: Drive): void {
    if (this.isFound) {
      this.clock += dt;
      return;
    }
    const { player, spot } = this;
    player.step(dt, drive);
    if (distance(player.at, this.scannedAt!) > SCAN_EVERY_M) this.scan();
    this.seesTheDog ||= distance(player.at, spot.at) < CAMERA_M && carSees(player.at, spot.at);
    this.isFound = isAtTheDog(player.at, spot.at);
  }

  private scan(): void {
    this.scannedAt = this.player.at;
    const { cells, hits } = scanFrom(this.player.at);
    for (const cell of cells) this.seen[cell] = 1;
    for (const hit of hits) {
      const dot = `${Math.round(hit[0] / DOT_M)} ${Math.round(hit[1] / DOT_M)}`;
      if (this.dots.has(dot)) continue;
      this.dots.add(dot);
      this.hits.push(hit);
    }
    this.mapped = partSeen(this.seen);
  }
}
