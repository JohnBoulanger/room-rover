// The camera and the square pixels. The camera always looks from the south-east at the same angle, with
// no perspective, as in the town on my website, so far things are as large as near ones. The picture is drawn small and
// then enlarged. The camera moves from pixel to pixel, so that nothing shimmers while you drive.
import * as THREE from "three";
import { HOME_DEPTH, HOME_WIDTH, type Point } from "../home.ts";
import { PIXEL_ROWS } from "../look.ts";
import { clamp } from "../motion.ts";
import type { Area, Picture } from "../picture.ts";
import { DEGREES_UP, TOWARDS_CAMERA, towardsCamera, TOWN_DEGREES_UP } from "../view-angle.ts";

// The metres that fit in the height of the screen, and the least that fit in its width.
const NEAR_HIGH_M = 5.8;
const NEAR_WIDE_M = 4.6;
const SIN_UP = TOWARDS_CAMERA[1] / Math.hypot(...TOWARDS_CAMERA);
// The house from corner to corner, as it looks from the camera, with a small edge.
const HOME_WIDE_M = (HOME_WIDTH + HOME_DEPTH) / Math.SQRT2 + 1;
const HOME_HIGH_M = ((HOME_WIDTH + HOME_DEPTH) / Math.SQRT2) * SIN_UP + 2.4;
// The whole house is small, so it gets smaller pixels.
const FAR_ROWS = 1.6;
// Pixels outside each edge, for the part of a pixel that the picture is moved by.
const SPARE = 1;
// How many times TOWARDS_CAMERA the camera stands away, so that the whole street is in front of it.
const AWAY = 60;

type Aim = { right: number; up: number; high: number; degreesUp: number };
type Pin = { x: number; y: number; arrow: number | undefined };

export class ViewCamera {
  readonly camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 260);
  private readonly right = new THREE.Vector3(1, 0, -1).normalize();
  private readonly up = new THREE.Vector3();
  // The place in the middle of the page, along the two directions of the screen, in metres.
  private aim: Aim | undefined;
  private width = 1;
  private height = 1;
  private pixel = 1;
  columns = 1;
  rows = 1;

  constructor() {
    this.tilt(DEGREES_UP);
  }

  private tilt(degreesUp: number): void {
    this.camera.position.set(...towardsCamera(degreesUp));
    this.camera.lookAt(0, 0, 0);
    this.up.set(0, 1, 0).applyQuaternion(this.camera.quaternion);
  }

  // Finds the size of a square pixel, as a whole number of screen pixels. Returns whether it changed.
  fit(width: number, height: number, isFar: boolean): boolean {
    const ratio = window.devicePixelRatio || 1;
    const pixel = Math.max(1, Math.round((height * ratio) / (PIXEL_ROWS * (isFar ? FAR_ROWS : 1)))) / ratio;
    if (width === this.width && height === this.height && pixel === this.pixel) return false;
    [this.width, this.height, this.pixel] = [width, height, pixel];
    this.columns = Math.ceil(width / pixel) + 2 * SPARE;
    this.rows = Math.ceil(height / pixel) + 2 * SPARE;
    return true;
  }

  // Moves towards the shot. With ease 1 it is there at once.
  moveTo(shot: Picture["shot"], ease: number): void {
    const { area } = shot;
    const degreesUp = shot.kind === "whole home" && shot.isFromTown ? TOWN_DEGREES_UP : DEGREES_UP;
    this.tilt(this.aim ? this.aim.degreesUp + (degreesUp - this.aim.degreesUp) * ease : degreesUp);
    const [wide, high] = [area.right - area.left, area.bottom - area.top];
    let goal: Omit<Aim, "degreesUp">;
    if (shot.kind === "whole home") {
      const metresPerPixel = Math.max(HOME_WIDE_M / wide, HOME_HIGH_M / high);
      goal = this.aimAt([HOME_WIDTH / 2, HOME_DEPTH / 2], area, metresPerPixel * this.height);
    } else if (shot.high === undefined) {
      goal = this.aimAt(shot.at, area, Math.max(NEAR_HIGH_M, (NEAR_WIDE_M / this.width) * this.height));
    } else {
      goal = this.aimAt(shot.at, area, Math.max(shot.high / high, shot.high / wide) * this.height);
    }
    const aim = (this.aim ??= { ...goal, degreesUp });
    for (const [key, to] of Object.entries({ ...goal, degreesUp }) as [keyof Aim, number][]) aim[key] += (to - aim[key]) * ease;
  }

  // Puts a place on the floor in the middle of the free area of the page.
  private aimAt([x, y]: Point, { left, right, top, bottom }: Area, high: number): Omit<Aim, "degreesUp"> {
    const spot = new THREE.Vector3(x, 0.4, y);
    const metresPerPixel = high / this.height;
    return {
      right: spot.dot(this.right) - ((left + right) / 2 - this.width / 2) * metresPerPixel,
      up: spot.dot(this.up) + ((top + bottom) / 2 - this.height / 2) * metresPerPixel,
      high,
    };
  }

  // Stands on a whole pixel and returns how far the page must move the picture to make up for it.
  settle(): { x: number; y: number } {
    const { aim, camera, columns, rows, pixel } = this;
    const unit = (aim!.high / this.height) * pixel;
    const [column, row] = [Math.round(aim!.right / unit), Math.round(aim!.up / unit)];
    camera.position.set(...towardsCamera(aim!.degreesUp)).multiplyScalar(AWAY)
      .addScaledVector(this.right, column * unit)
      .addScaledVector(this.up, row * unit);
    [camera.left, camera.right] = [(-columns / 2) * unit, (columns / 2) * unit];
    [camera.top, camera.bottom] = [(rows / 2) * unit, (-rows / 2) * unit];
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    return {
      x: (this.width - columns * pixel) / 2 + column * pixel - (aim!.right / unit) * pixel,
      y: (this.height - rows * pixel) / 2 - row * pixel + (aim!.up / unit) * pixel,
    };
  }

  // The size of the picture on the page.
  get size(): { width: number; height: number } {
    return { width: this.columns * this.pixel, height: this.rows * this.pixel };
  }

  // Where a place is on the page, z metres above the floor.
  onPage([x, y]: Point, z: number): Point {
    const spot = new THREE.Vector3(x, z, y);
    const { right, up, high } = this.aim ?? { right: 0, up: 0, high: 1 };
    const pixelsPerM = this.height / high;
    return [this.width / 2 + (spot.dot(this.right) - right) * pixelsPerM, this.height / 2 - (spot.dot(this.up) - up) * pixelsPerM];
  }

  // The same, but a place out of view gets the edge of the page and the way to it, in radians.
  pin(at: Point, z: number, car: Point, top: number, bottom: number): Pin {
    const [x, y] = this.onPage(at, z);
    const { width, height } = this;
    if (x > 40 && x < width - 40 && y > top && y < height - bottom) return { x, y, arrow: undefined };
    const [carX, carY] = this.onPage(car, z);
    const arrow = Math.atan2(y - carY, x - carX);
    return {
      x: clamp(width / 2 + Math.cos(arrow) * width, 70, width - 70),
      y: clamp(height / 2 + Math.sin(arrow) * height, top, height - bottom),
      arrow,
    };
  }
}
