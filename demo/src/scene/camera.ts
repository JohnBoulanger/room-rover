// The four views: the home page, from above behind your car, the whole home, and round the dog.
import * as THREE from "three";
import { HOME_DEPTH, HOME_WIDTH, type Point } from "../home.ts";
import { clamp } from "../motion.ts";
import type { Area } from "../picture.ts";
import { isInFullView } from "../shapes.ts";

type Pose = { from: THREE.Vector3; to: THREE.Vector3; fov: number; shiftX: number; shiftY: number; near: number };

// The home page shows an empty floor far from the house, with the dog between the two cars.
export const STAGE: Point = [14, -40];

const STAGE_FOV = 30;
const HOME_FOV = 24;
const HOME_TILT = 0.96;
const CORNERS = [0, HOME_WIDTH].flatMap((x) =>
  [0, HOME_DEPTH].flatMap((z) => [-0.1, 0.6].map((y) => new THREE.Vector3(x, y, z))),
);
const CHEER_TURN_RADPS = 0.16;
const LONGEST_FLIGHT_M = 5;

// The camera turns for this long. The side is chosen so that nothing hides the dog in that time.
const TURN_S = 3;

export type CheerSide = { angle: number; away: number; up: number };

export function cheerSpot(dog: Point, { angle, away, up }: CheerSide, seconds: number): [number, number, number] {
  const now = angle + Math.min(seconds, TURN_S) * CHEER_TURN_RADPS;
  return [dog[0] + Math.cos(now) * away, dog[1] + Math.sin(now) * away, up];
}

// A little to the left, a little to the right, then further, up to all the way round.
const TURNS = Array.from({ length: 30 }, (_, i) => (i + 2) * 0.1).flatMap((turn) => [turn, -turn]);

// The dog often sits behind furniture, so this looks for a side with nothing in front of him. It
// starts at the winner's car. The last ones are low, for a dog under a desk.
export function cheerSideOf(dog: Point, winner: Point): CheerSide {
  const start = Math.atan2(winner[1] - dog[1], winner[0] - dog[0]);
  const sides = [[1.45, 0.85], [1.1, 1], [0.9, 1.25], [0.7, 1.45], [1.3, 0.42], [1, 0.36]].flatMap(([away, up]) =>
    TURNS.map((turn) => ({ angle: start + turn, away: away!, up: up! })),
  );
  const isOpen = (side: CheerSide) => [0, 1, 2, 3].every((seconds) => isInFullView(cheerSpot(dog, side, seconds), dog));
  return sides.find(isOpen) ?? { angle: start, away: 0.4, up: 1.7 };
}

export class ViewCamera {
  readonly camera = new THREE.PerspectiveCamera(HOME_FOV, 1.6, 0.1, 600);
  private pose: Pose | undefined;
  private width = 1;
  private height = 1;

  resize(width: number, height: number): void {
    this.width = width;
    this.height = height;
  }

  get isTall(): boolean {
    return this.width < this.height;
  }

  private shiftTo(area: Area): { shiftX: number; shiftY: number } {
    return { shiftX: (area.left + area.right) / 2 - this.width / 2, shiftY: (area.top + area.bottom) / 2 - this.height / 2 };
  }

  // The dog and the cars fill the area, in its height or in its width.
  stage(area: Area): void {
    const [x, z] = STAGE;
    const pixelsPerSlope = this.height / 2 / Math.tan((STAGE_FOV * Math.PI) / 360);
    const [wide, high] = [this.isTall ? 1.95 : 3.2, 1.2];
    const away = pixelsPerSlope * Math.max(wide / (area.right - area.left), high / Math.max(80, area.bottom - area.top));
    const from = new THREE.Vector3(x, 0.45 + away * 0.18, z + away);
    this.moveTo({ from, to: new THREE.Vector3(x, 0.45, z), fov: STAGE_FOV, near: 0.5, ...this.shiftTo(area) }, 1);
  }

  // The whole home, turned so that it also fits a tall area.
  wholeHome(area: Area, ease: number): void {
    const [wide, high] = [area.right - area.left, area.bottom - area.top];
    const turn = wide < high * 0.95 ? 1.3 : 0.45;
    const [cos, sin] = [Math.cos(HOME_TILT), Math.sin(HOME_TILT)];
    const towards = new THREE.Vector3(Math.sin(turn) * cos, sin, Math.cos(turn) * cos);
    const right = new THREE.Vector3(Math.cos(turn), 0, -Math.sin(turn));
    const up = new THREE.Vector3().crossVectors(towards, right);
    const to = new THREE.Vector3(HOME_WIDTH / 2, 0, HOME_DEPTH / 2);
    // The camera goes back until each corner of the home is inside the free area.
    const pixelsPerSlope = this.height / 2 / Math.tan((HOME_FOV * Math.PI) / 360);
    const away = Math.max(...CORNERS.map((corner) => {
      const spot = corner.clone().sub(to);
      const slope = Math.max(Math.abs(spot.dot(right)) / wide, Math.abs(spot.dot(up)) / high) * 2;
      return slope * pixelsPerSlope + spot.dot(towards);
    }));
    // A near limit close to the camera makes far walls flicker.
    this.moveTo({ from: towards.multiplyScalar(away).add(to), to, fov: HOME_FOV, near: away * 0.4, ...this.shiftTo(area) }, ease);
  }

  follow(at: Point, area: Area, ease: number): void {
    const from = new THREE.Vector3(at[0], this.isTall ? 11 : 8.4, at[1] + (this.isTall ? 7.4 : 5.6));
    this.moveTo({ from, to: new THREE.Vector3(at[0], 0, at[1] - 0.2), fov: 38, near: 1, ...this.shiftTo(area) }, ease);
  }

  // Slowly round the dog, from the side of the winner.
  around(at: Point, side: CheerSide, seconds: number, ease: number, area?: Area): void {
    const [x, y, z] = cheerSpot(at, side, seconds);
    const [from, to] = [new THREE.Vector3(x, z, y), new THREE.Vector3(at[0], 0.21, at[1])];
    // Claude can win at the other end of the home. The view then cuts to the dog, because a flight
    // there goes through walls.
    const isFar = (this.pose?.from.distanceTo(from) ?? 0) > LONGEST_FLIGHT_M;
    this.moveTo({ from, to, fov: 40, near: 0.1, shiftX: area ? this.shiftTo(area).shiftX : 0, shiftY: 0 }, isFar ? 1 : ease);
  }

  private moveTo(goal: Pose, ease: number): void {
    const pose = (this.pose ??= goal);
    pose.from.lerp(goal.from, ease);
    pose.to.lerp(goal.to, ease);
    for (const key of ["fov", "shiftX", "shiftY"] as const) pose[key] += (goal[key] - pose[key]) * ease;
    const { camera } = this;
    camera.fov = pose.fov;
    camera.aspect = this.width / this.height;
    camera.near = goal.near;
    camera.setViewOffset(this.width, this.height, -pose.shiftX, -pose.shiftY, this.width, this.height);
    camera.position.copy(pose.from);
    camera.lookAt(pose.to);
    camera.updateMatrixWorld();
  }

  // Where a thing is on the screen. When it is out of view: the edge to look towards, and the way there.
  pin(at: Point, z: number, car: Point, top: number, bottom: number): Pin {
    const { width, height } = this;
    const spot = new THREE.Vector3(at[0], z, at[1]).project(this.camera);
    const [x, y] = [((spot.x + 1) / 2) * width, ((1 - spot.y) / 2) * height];
    const isInView = spot.z < 1 && Math.abs(spot.x) < 0.98 && y > top && y < height - bottom;
    if (isInView) return { x, y, arrow: undefined };
    // The view always looks the same way, so right on the map is right on the screen.
    const angle = Math.atan2(at[1] - car[1], at[0] - car[0]);
    return {
      x: clamp(width / 2 + Math.cos(angle) * width, 70, width - 70),
      y: clamp(height / 2 + Math.sin(angle) * height, top, height - bottom),
      arrow: angle,
    };
  }
}

type Pin = { x: number; y: number; arrow: number | undefined };
