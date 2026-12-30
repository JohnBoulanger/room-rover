// The view of the laser scanner: the floor that it saw, a dot where a ray hit something, and a fan
// of rays that turns with the scanner on the roof of the car.
import * as THREE from "three";
import { type Point, ROOMS } from "../home.ts";
import { reachAt } from "../lidar.ts";
import { SCAN } from "../look.ts";
import { darkWhereUnseen, flatPlane, withNoOutline } from "./meshes.ts";

const MOST_DOTS = 12000;
const DOT_SIZE_M = 0.1;
const DOT_HEIGHT_M = 0.24;
const FAN_RAYS = 26;
const FAN_STEP = 0.035;
const TURNS_RADPS = 5;

export class ScanModel {
  readonly group = new THREE.Group();
  private readonly dots = new THREE.InstancedMesh(
    new THREE.BoxGeometry(DOT_SIZE_M, DOT_HEIGHT_M, DOT_SIZE_M).translate(0, DOT_HEIGHT_M / 2, 0),
    new THREE.MeshBasicMaterial({ color: SCAN.hit }),
    MOST_DOTS,
  );
  private readonly rays = new THREE.LineSegments(
    new THREE.BufferGeometry(),
    new THREE.LineBasicMaterial({ color: SCAN.hit, transparent: true, opacity: 0.35, depthWrite: false }),
  );
  private drawn: readonly Point[] | undefined;

  constructor() {
    const material = darkWhereUnseen(new THREE.MeshBasicMaterial({ color: SCAN.floor }));
    for (const { box: [left, top, right, bottom] } of ROOMS) {
      const floor = new THREE.Mesh(flatPlane(right - left, bottom - top), material);
      floor.position.set((left + right) / 2, 0, (top + bottom) / 2);
      this.group.add(floor);
    }
    this.dots.frustumCulled = this.rays.frustumCulled = false;
    this.group.add(this.dots, this.rays);
    withNoOutline(this.group);
  }

  draw(hits: readonly Point[], at: Point, now: number): void {
    // Hits are only ever added, so the old dots stay where they are.
    if (this.drawn !== hits) this.dots.count = 0;
    this.drawn = hits;
    const place = new THREE.Matrix4();
    const end = Math.min(hits.length, MOST_DOTS);
    if (end > this.dots.count) {
      for (let i = this.dots.count; i < end; i++) this.dots.setMatrixAt(i, place.makeTranslation(hits[i]![0], 0, hits[i]![1]));
      this.dots.count = end;
      this.dots.instanceMatrix.needsUpdate = true;
    }
    const ends = Array.from({ length: FAN_RAYS }, (_, i) => {
      const angle = now * TURNS_RADPS - i * FAN_STEP;
      const reach = reachAt(at, angle);
      return [at[0], 0.3, at[1], at[0] + Math.cos(angle) * reach, 0.2, at[1] + Math.sin(angle) * reach];
    });
    this.rays.geometry.setAttribute("position", new THREE.Float32BufferAttribute(ends.flat(), 3));
  }
}
