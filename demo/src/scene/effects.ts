// Things that move around the cars: tyre tracks, dust, confetti, and the ring of a look.
import * as THREE from "three";
import { distance, type Point } from "../home.ts";
import { CLAUDE_COLOUR, INK, PLAYER_COLOUR } from "../look.ts";
import type { Mark } from "../think.ts";
import { softBox } from "./meshes.ts";

const DOT_EVERY_M = 0.27;
const MOST_DOTS = 700;
const HIDDEN = 0.0001;

// A dotted line on the floor along the way of a car.
export class Track {
  readonly mesh: THREE.InstancedMesh;
  private readonly place = new THREE.Object3D();

  constructor(colour: string) {
    const dot = new THREE.CylinderGeometry(0.045, 0.045, 0.012, 14);
    this.mesh = new THREE.InstancedMesh(dot, new THREE.MeshBasicMaterial({ color: colour }), MOST_DOTS);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
  }

  // From far away, the dots are larger.
  draw(way: readonly Point[], size: number): void {
    const every = DOT_EVERY_M * size;
    this.place.scale.set(size, 1, size);
    let count = 0;
    let next = 0;
    for (let i = 1; i < way.length && count < MOST_DOTS; i++) {
      const [a, b] = [way[i - 1]!, way[i]!];
      const gap = distance(a, b);
      for (; next < gap && count < MOST_DOTS; next += every) {
        const part = next / gap;
        this.place.position.set(a[0] + (b[0] - a[0]) * part, 0.036, a[1] + (b[1] - a[1]) * part);
        this.place.updateMatrix();
        this.mesh.setMatrixAt(count++, this.place.matrix);
      }
      next -= gap;
    }
    this.mesh.count = count;
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

type Bit = { age: number; life: number; at: [number, number, number]; speed: [number, number, number]; size: number; turn: number };

class Cloud {
  readonly mesh: THREE.InstancedMesh;
  protected readonly bits: Bit[];
  protected readonly place = new THREE.Object3D();
  private next = 0;

  constructor(shape: THREE.BufferGeometry, material: THREE.Material, count: number) {
    this.mesh = new THREE.InstancedMesh(shape, material, count);
    this.mesh.frustumCulled = false;
    this.bits = Array.from({ length: count }, () => ({ age: 1, life: 1, at: [0, 0, 0], speed: [0, 0, 0], size: 0, turn: 0 }));
    const white = new THREE.Color("#ffffff");
    this.bits.forEach((_, i) => this.mesh.setColorAt(i, white));
  }

  protected add(bit: Pick<Bit, "at" | "speed" | "size" | "life">, colour?: string): void {
    const i = this.next++ % this.bits.length;
    this.bits[i] = { ...bit, age: 0, turn: Math.random() * 6 };
    if (colour === undefined) return;
    this.mesh.setColorAt(i, new THREE.Color(colour));
    if (this.mesh.instanceColor !== null) this.mesh.instanceColor.needsUpdate = true;
  }

  protected put(i: number, size: number): void {
    this.place.scale.setScalar(Math.max(HIDDEN, size));
    this.place.updateMatrix();
    this.mesh.setMatrixAt(i, this.place.matrix);
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

export class Dust extends Cloud {
  private wait = 0;

  constructor() {
    super(new THREE.SphereGeometry(1, 12, 9), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.42, depthWrite: false }), 48);
  }

  // Small puffs from the back wheels of a fast car.
  from(at: Point, heading: number, dt: number): void {
    this.wait += dt;
    if (this.wait < 0.07) return;
    this.wait = 0;
    const [cos, sin] = [Math.cos(heading), Math.sin(heading)];
    const side = Math.random() < 0.5 ? -0.12 : 0.12;
    this.add({
      at: [at[0] - cos * 0.23 - sin * side, 0.035, at[1] - sin * 0.23 + cos * side],
      speed: [-cos * 0.3, 0.2, -sin * 0.3], size: 0.05, life: 0.5,
    });
  }

  step(dt: number): void {
    this.bits.forEach((bit, i) => {
      bit.age += dt / bit.life;
      bit.at = [bit.at[0] + bit.speed[0] * dt, bit.at[1] + bit.speed[1] * dt, bit.at[2] + bit.speed[2] * dt];
      this.place.position.set(...bit.at);
      this.put(i, bit.age < 1 ? bit.size * (0.4 + bit.age) * (1 - bit.age) : 0);
    });
  }
}

export class Confetti extends Cloud {
  constructor() {
    super(softBox(0.045, 0.01, 0.028, 0.001), new THREE.MeshStandardMaterial({ roughness: 0.7 }), 200);
  }

  burst(at: Point): void {
    const colours = [PLAYER_COLOUR, CLAUDE_COLOUR, "#ffffff"];
    for (let i = 0; i < 170; i++) {
      const angle = Math.random() * Math.PI * 2;
      const out = 0.6 + Math.random() * 1.5;
      this.add({
        at: [at[0], 0.4, at[1]],
        speed: [Math.cos(angle) * out, 2.6 + Math.random() * 2.6, Math.sin(angle) * out],
        size: 0.7 + Math.random() * 0.7, life: 2.6 + Math.random() * 1.2,
      }, colours[i % colours.length]);
    }
  }

  step(dt: number): void {
    this.bits.forEach((bit, i) => {
      bit.age += dt / bit.life;
      if (bit.age >= 1) return this.put(i, 0);
      const isOnFloor = bit.at[1] <= 0.02 && bit.speed[1] <= 0;
      bit.speed = isOnFloor ? [0, 0, 0] : [bit.speed[0] * (1 - dt * 0.8), bit.speed[1] - 5.2 * dt, bit.speed[2] * (1 - dt * 0.8)];
      bit.at = [bit.at[0] + bit.speed[0] * dt, Math.max(0.015, bit.at[1] + bit.speed[1] * dt), bit.at[2] + bit.speed[2] * dt];
      this.place.position.set(...bit.at);
      this.place.rotation.set(isOnFloor ? 0 : bit.turn + bit.age * 14, bit.turn + bit.age * 5, isOnFloor ? 0 : bit.age * 9);
      return this.put(i, bit.size * Math.min(1, (1 - bit.age) * 5));
    });
  }
}

const ring = (inner: number, colour: string): THREE.Mesh => {
  const mesh = new THREE.Mesh(
    new THREE.RingGeometry(inner, 1, 72).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: colour, transparent: true, depthWrite: false }),
  );
  mesh.position.y = 0.05;
  mesh.visible = false;
  return mesh;
};

// The circle that grows on the floor while Claude looks around.
export class LookRing {
  readonly mesh = ring(0.93, CLAUDE_COLOUR);

  draw(at: Point | undefined, looking: number | undefined): void {
    this.mesh.visible = looking !== undefined;
    if (at === undefined || looking === undefined) return;
    this.mesh.position.set(at[0], 0.05, at[1]);
    this.mesh.scale.setScalar(0.3 + looking * 1.9);
    (this.mesh.material as THREE.MeshBasicMaterial).opacity = 0.85 * (1 - looking);
  }
}

// The white circle around the dog at the end.
export class DogRing {
  readonly mesh = ring(0.86, "#ffffff");

  draw(at: Point | undefined, now: number): void {
    this.mesh.visible = at !== undefined;
    if (at === undefined) return;
    this.mesh.position.set(at[0], 0.05, at[1]);
    this.mesh.scale.setScalar(0.45 + 0.05 * Math.sin(now * 3.8));
  }
}

// The open edges of the map that Claude could pick, and the one that it picked.
export class EdgeMarks {
  readonly group = new THREE.Group();
  private readonly open = new THREE.InstancedMesh(new THREE.RingGeometry(0.2, 0.36, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: INK }), 60);
  private readonly picked = new THREE.Group();

  constructor() {
    this.open.frustumCulled = false;
    for (const [radius, colour, z] of [[0.72, INK, 0], [0.5, CLAUDE_COLOUR, 0.02]] as const) {
      const disc = new THREE.CircleGeometry(radius, 32).rotateX(-Math.PI / 2).translate(0, z, 0);
      this.picked.add(new THREE.Mesh(disc, new THREE.MeshBasicMaterial({ color: colour })));
    }
    this.group.add(this.open, this.picked);
  }

  draw(marks: readonly Mark[], now: number): void {
    const others = marks.filter((mark) => !mark.isPicked);
    others.forEach(({ at }, i) => this.open.setMatrixAt(i, new THREE.Matrix4().makeTranslation(at[0], 0.62, at[1])));
    this.open.count = others.length;
    this.open.instanceMatrix.needsUpdate = true;
    const goal = marks.find((mark) => mark.isPicked);
    this.picked.visible = goal !== undefined;
    if (goal === undefined) return;
    this.picked.position.set(goal.at[0], 0.63, goal.at[1]);
    this.picked.scale.setScalar(1 + 0.14 * Math.sin(now * 5));
  }
}
