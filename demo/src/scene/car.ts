// The rover, about 0.5 m long. Yours and Claude's differ only in colour.
import * as THREE from "three";
import type { Point } from "../home.ts";
import { clamp, easing, turnBetween } from "../motion.ts";
import { patchTexture, shadowMaterial } from "./house.ts";
import { flatPlane, paint, softBox } from "./meshes.ts";

const SCALE = 0.55;
const WHEEL_RADIUS = 0.125;
const DARK = "#26314d";

export class CarModel {
  readonly group = new THREE.Group();
  speed = 0;
  private readonly body = new THREE.Group();
  private readonly dome: THREE.Mesh;
  private readonly wheels: { hub: THREE.Group; wheel: THREE.Group; steers: boolean }[];
  private last: { at: Point; heading: number } | undefined;
  private steer = 0;
  private lean = 0;
  private pitch = 0;

  constructor(colour: string) {
    const dark = paint(DARK, 0.6);
    const white = paint("#ffffff", 0.42);
    const coat = paint(colour, 0.34);
    const box = (w: number, h: number, d: number, radius: number, material: THREE.Material, x: number, y: number, z: number) =>
      this.part(this.body, softBox(w, h, d, radius), material, x, y, z);
    box(0.8, 0.15, 0.4, 0.06, coat, 0, 0.12, 0);
    box(0.62, 0.12, 0.36, 0.05, coat, -0.03, 0.24, 0);
    box(0.34, 0.14, 0.31, 0.05, white, -0.08, 0.34, 0);
    box(0.03, 0.09, 0.25, 0.01, dark, 0.095, 0.365, 0);
    for (const x of [0.4, -0.4]) box(0.07, 0.07, 0.46, 0.025, dark, x, 0.1, 0);
    for (const x of [-0.24, 0.25]) for (const z of [-0.2, 0.2]) box(0.3, 0.05, 0.12, 0.02, coat, x, 0.245, z);
    for (const z of [-0.13, 0.13]) {
      const lamp = this.part(this.body, new THREE.SphereGeometry(0.052, 18, 14), new THREE.MeshBasicMaterial({ color: "#fffbe6" }), 0.385, 0.215, z);
      const brake = box(0.02, 0.045, 0.09, 0.008, new THREE.MeshBasicMaterial({ color: "#ff8f7a" }), -0.405, 0.2, z);
      lamp.castShadow = brake.castShadow = false;
    }
    // The laser scanner on the roof, with a blue light that turns.
    this.part(this.body, new THREE.CylinderGeometry(0.035, 0.045, 0.06, 16), dark, -0.08, 0.5, 0);
    this.dome = this.part(this.body, new THREE.CylinderGeometry(0.1, 0.105, 0.085, 32), dark, -0.08, 0.57, 0);
    this.part(this.dome, new THREE.CylinderGeometry(0.075, 0.1, 0.02, 32), dark, 0, 0.052, 0);
    this.part(this.dome, new THREE.BoxGeometry(0.02, 0.035, 0.085), new THREE.MeshBasicMaterial({ color: "#8ff5ff" }), 0.1, 0, 0).castShadow = false;
    this.part(this.body, new THREE.CylinderGeometry(0.006, 0.006, 0.3, 6), dark, -0.3, 0.5, 0.12);
    this.part(this.body, new THREE.SphereGeometry(0.026, 12, 10), coat, -0.3, 0.66, 0.12);
    this.wheels = [[-0.24, -0.23], [-0.24, 0.23], [0.25, -0.23], [0.25, 0.23]].map(([x, z]) => {
      const hub = new THREE.Group();
      const wheel = new THREE.Group();
      hub.position.set(x!, WHEEL_RADIUS, z!);
      this.part(wheel, new THREE.CylinderGeometry(WHEEL_RADIUS, WHEEL_RADIUS, 0.1, 28), dark, 0, 0, 0).rotation.x = Math.PI / 2;
      this.part(wheel, new THREE.CylinderGeometry(0.066, 0.066, 0.108, 20), white, 0, 0, 0).rotation.x = Math.PI / 2;
      this.part(wheel, new THREE.BoxGeometry(0.1, 0.022, 0.112), dark, 0, 0, 0);
      hub.add(wheel);
      this.group.add(hub);
      return { hub, wheel, steers: x! > 0 };
    });
    const shadow = new THREE.Mesh(flatPlane(1.3, 0.95), shadowMaterial(patchTexture(), 0.45));
    shadow.position.y = 0.03;
    shadow.renderOrder = 2;
    this.group.add(this.body, shadow);
    this.group.scale.setScalar(SCALE);
  }

  private part(parent: THREE.Object3D, shape: THREE.BufferGeometry, material: THREE.Material, x: number, y: number, z: number): THREE.Mesh {
    const mesh = new THREE.Mesh(shape, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  }

  // Puts the car in its place and moves the wheels and the body to fit what it did since the last picture.
  pose(at: Point, heading: number, dt: number, now: number): void {
    const last = this.last ?? { at, heading };
    const [dx, dy] = [at[0] - last.at[0], at[1] - last.at[1]];
    const hasJumped = Math.hypot(dx, dy) > 1 || dt === 0;
    const speed = hasJumped ? 0 : (dx * Math.cos(heading) + dy * Math.sin(heading)) / dt;
    const turning = hasJumped ? 0 : turnBetween(last.heading, heading) / dt;
    const ease = easing(dt, 8);
    const gain = dt === 0 ? 0 : ((speed - this.speed) * ease) / dt;
    this.speed += (speed - this.speed) * ease;
    this.steer += (clamp(turning * 0.22, -0.5, 0.5) - this.steer) * ease;
    this.lean += (clamp(turning * this.speed * 0.02, -0.14, 0.14) - this.lean) * ease;
    this.pitch += (clamp(gain * 0.014, -0.08, 0.08) - this.pitch) * ease;
    this.last = { at, heading };

    this.group.position.set(at[0], 0, at[1]);
    this.group.rotation.y = -heading;
    this.body.rotation.set(this.lean, 0, this.pitch);
    this.body.position.y = Math.abs(this.speed) > 0.3 ? Math.sin(now * 22) * 0.0035 : 0;
    this.dome.rotation.y += dt * 9;
    for (const { hub, wheel, steers } of this.wheels) {
      wheel.rotation.z -= (this.speed * dt) / (WHEEL_RADIUS * SCALE);
      if (steers) hub.rotation.y = -this.steer;
    }
  }
}
