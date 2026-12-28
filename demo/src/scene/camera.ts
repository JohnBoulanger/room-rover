// The three views of the race: the home from above, behind your car, and round the dog.
import * as THREE from "three";
import { hasClearLine } from "../grid.ts";
import { HOME_DEPTH, HOME_WIDTH, type Point } from "../home.ts";
import { clamp } from "../motion.ts";
import { canSee } from "../shapes.ts";

// The part of the screen that stays free of text, in pixels.
export type Area = { left: number; top: number; right: number; bottom: number };
type Pose = { from: THREE.Vector3; to: THREE.Vector3; fov: number; shiftX: number; shiftY: number };

const ABOVE_FOV = 24;
const ABOVE_TILT = 0.96;
const CORNERS = [0, HOME_WIDTH].flatMap((x) =>
  [0, HOME_DEPTH].flatMap((z) => [-0.1, 1.5].map((y) => new THREE.Vector3(x, y, z))),
);
const CHASE_BACK_M = 2.5;
const CHASE_UP_M = 1.85;
const CHASE_AHEAD_M = 2;
const PHONE_SHIFT = 0.1;
const CHEER_TURN_RADPS = 0.16;
const LONGEST_FLIGHT_M = 5;

export type CheerSide = { angle: number; away: number; up: number };

function cheerSpot(dog: Point, { angle, away, up }: CheerSide, seconds: number): [number, number, number] {
  const now = angle + seconds * CHEER_TURN_RADPS;
  return [dog[0] + Math.cos(now) * away, dog[1] + Math.sin(now) * away, up];
}

// The dog often sits behind furniture, so this looks for a side with nothing in front of him. It
// starts at the winner's car.
export function cheerSideOf(dog: Point, winner: Point): CheerSide {
  const start = Math.atan2(winner[1] - dog[1], winner[0] - dog[0]);
  const sides = [[1.45, 0.85], [1.1, 1], [0.9, 1.25], [0.7, 1.45]].flatMap(([away, up]) =>
    [0.2, -0.2, 0.6, -0.6, 1.1, -1.1, 1.7, -1.7, 2.4, -2.4, 3.1].map((turn) => ({ angle: start + turn, away: away!, up: up! })),
  );
  const isOpen = (side: CheerSide) => [0, 1.5, 3].every((seconds) => canSee(cheerSpot(dog, side, seconds), dog));
  return sides.find(isOpen) ?? { angle: start, away: 0.4, up: 1.7 };
}

export class ViewCamera {
  readonly camera = new THREE.PerspectiveCamera(ABOVE_FOV, 1.6, 0.1, 600);
  private pose: Pose | undefined;
  private back = CHASE_BACK_M;
  private width = 1;
  private height = 1;

  resize(width: number, height: number): void {
    this.width = width;
    this.height = height;
  }

  isWiderThan(pixels: number): boolean {
    return this.width >= pixels;
  }

  // The whole home, turned so that it also fits a tall screen.
  above(area: Area, ease: number): void {
    const [wide, high] = [area.right - area.left, area.bottom - area.top];
    const turn = wide < high * 0.95 ? 1.3 : 0.45;
    const [cos, sin] = [Math.cos(ABOVE_TILT), Math.sin(ABOVE_TILT)];
    const towards = new THREE.Vector3(Math.sin(turn) * cos, sin, Math.cos(turn) * cos);
    const right = new THREE.Vector3(Math.cos(turn), 0, -Math.sin(turn));
    const up = new THREE.Vector3().crossVectors(towards, right);
    const to = new THREE.Vector3(HOME_WIDTH / 2, 0, HOME_DEPTH / 2);
    // The camera goes back until each corner of the home is inside the free area.
    const pixelsPerSlope = this.height / 2 / Math.tan((ABOVE_FOV * Math.PI) / 360);
    const away = Math.max(...CORNERS.map((corner) => {
      const spot = corner.clone().sub(to);
      const slope = Math.max(Math.abs(spot.dot(right)) / wide, Math.abs(spot.dot(up)) / high) * 2;
      return slope * pixelsPerSlope + spot.dot(towards);
    }));
    const shiftX = (area.left + area.right) / 2 - this.width / 2;
    const shiftY = (area.top + area.bottom) / 2 - this.height / 2;
    this.moveTo({ from: towards.multiplyScalar(away).add(to), to, fov: ABOVE_FOV, shiftX, shiftY }, ease);
  }

  // Behind the car. A wall behind the car pushes the camera nearer and higher.
  chase(at: Point, heading: number, speedPart: number, ease: number, isStill: boolean): void {
    const [cos, sin] = [Math.cos(heading), Math.sin(heading)];
    const wanted = CHASE_BACK_M + speedPart * 0.3;
    let free = 0;
    while (free < wanted && hasClearLine(at, [at[0] - cos * (free + 0.3), at[1] - sin * (free + 0.3)])) free += 0.1;
    this.back += (free - this.back) * Math.min(1, ease * 1.4);
    const back = Math.max(0.55, this.back);
    this.moveTo({
      from: new THREE.Vector3(at[0] - cos * back, CHASE_UP_M + (wanted - back) * 0.55, at[1] - sin * back),
      to: new THREE.Vector3(at[0] + cos * CHASE_AHEAD_M, 0.3, at[1] + sin * CHASE_AHEAD_M),
      fov: 56 + (isStill ? 0 : speedPart * 7),
      shiftX: 0,
      // On a phone the numbers at the bottom would cover the car.
      shiftY: this.width < this.height ? -this.height * PHONE_SHIFT : 0,
    }, ease);
  }

  // Slowly round the dog, from the side of the winner.
  around(at: Point, side: CheerSide, seconds: number, ease: number): void {
    const [x, y, z] = cheerSpot(at, side, seconds);
    const [from, to] = [new THREE.Vector3(x, z, y), new THREE.Vector3(at[0], 0.21, at[1])];
    // Claude can win at the other end of the home. The view then cuts to the dog, because a flight
    // there goes through walls.
    const isFar = (this.pose?.from.distanceTo(from) ?? 0) > LONGEST_FLIGHT_M;
    this.moveTo({ from, to, fov: 40, shiftX: 0, shiftY: 0 }, isFar ? 1 : ease);
  }

  private moveTo(goal: Pose, ease: number): void {
    const pose = (this.pose ??= goal);
    pose.from.lerp(goal.from, ease);
    pose.to.lerp(goal.to, ease);
    for (const key of ["fov", "shiftX", "shiftY"] as const) pose[key] += (goal[key] - pose[key]) * ease;
    const camera = this.camera;
    camera.fov = pose.fov;
    camera.aspect = this.width / this.height;
    // Far above, a near limit close to the camera makes the walls flicker.
    camera.near = Math.max(0.1, (pose.from.y - 6) * 0.5);
    camera.setViewOffset(this.width, this.height, -pose.shiftX, -pose.shiftY, this.width, this.height);
    camera.position.copy(pose.from);
    camera.lookAt(pose.to);
    camera.updateMatrixWorld();
  }

  // Where a thing is on the screen. When it is out of view: the edge to look towards, and the way there.
  pin(at: Point, z: number, car: Point, heading: number, top: number, bottom: number): Pin {
    const { width, height } = this;
    const spot = new THREE.Vector3(at[0], z, at[1]).project(this.camera);
    const [x, y] = [((spot.x + 1) / 2) * width, ((1 - spot.y) / 2) * height];
    const isInView = spot.z < 1 && Math.abs(spot.x) < 0.98 && y > top && y < height - bottom;
    if (isInView) return { x, y, arrow: undefined };
    const angle = Math.atan2(at[1] - car[1], at[0] - car[0]) - heading;
    const [farX, farY] = [width / 2 + Math.sin(angle) * width, height * 0.52 - Math.cos(angle) * height * 0.5];
    return {
      x: clamp(farX, 70, width - 70),
      y: clamp(farY, top, height - bottom),
      arrow: Math.atan2(farY - height / 2, farX - width / 2),
    };
  }
}

export type Pin = { x: number; y: number; arrow: number | undefined };
