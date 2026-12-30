// The dog: a Cavalier King Charles Spaniel in chestnut and cream, sitting. He is made of boxes with
// round edges, like the cars and the furniture, so he looks like a part of the same world. He looks
// along x, y is up, and he is 0.54 m high before the scene makes him a little larger.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { INK } from "../look.ts";
import { paint, shadowPatch, showThrough, withNoOutline } from "./meshes.ts";

type Vec = readonly [number, number, number];

const COLOURS = { chestnut: "#a9512a", dark: "#8a3d20", cream: "#fff3e0", pink: "#e98b8b", black: "#2a1a18", collar: "#3f7fd0", gold: "#f2c14b", white: "#ffffff" } as const;
type Colour = keyof typeof COLOURS;

// The colour, the middle, the size, and how far the box leans: back around z, and out to the side around x.
type Part = [colour: Colour, at: Vec, size: Vec, back?: number | undefined, out?: number];

const BODY: readonly Part[] = [
  ["cream", [-0.07, 0.1, 0], [0.25, 0.2, 0.23]],
  ["cream", [0, 0.2, 0], [0.17, 0.27, 0.18], 0.3],
  ["chestnut", [-0.09, 0.215, 0], [0.13, 0.2, 0.192], 0.42],
  ["collar", [0.035, 0.315, 0], [0.15, 0.035, 0.16], -0.12],
  ["gold", [0.117, 0.29, 0], [0.02, 0.036, 0.036]],
];
const HEAD: readonly Part[] = [
  ["cream", [0.065, 0.425, 0], [0.18, 0.19, 0.2]],
  ["chestnut", [0.012, 0.452, 0], [0.11, 0.152, 0.1]],
  ["cream", [0.165, 0.385, 0], [0.085, 0.085, 0.11]],
  ["black", [0.207, 0.412, 0], [0.026, 0.034, 0.048]],
  ["pink", [0.2, 0.345, 0], [0.03, 0.03, 0.036]],
];
// The parts that he has on both sides. A z of 0 is the middle of the dog.
const ON_EACH_SIDE: readonly Part[] = [
  ["cream", [0.075, 0.1, 0.055], [0.062, 0.2, 0.062]],
  ["cream", [0.095, 0.024, 0.055], [0.1, 0.048, 0.07]],
  ["chestnut", [-0.07, 0.095, 0.105], [0.17, 0.15, 0.06]],
  ["cream", [0.01, 0.024, 0.115], [0.13, 0.048, 0.07]],
  // The coat on the head stops at a cream stripe between the eyes.
  ["chestnut", [0.058, 0.452, 0.065], [0.19, 0.15, 0.088]],
  ["chestnut", [0.045, 0.4, 0.122], [0.115, 0.2, 0.045], 0, -0.1],
  ["dark", [0.045, 0.31, 0.134], [0.1, 0.1, 0.05], 0, -0.1],
  ["black", [0.16, 0.428, 0.064], [0.024, 0.056, 0.044]],
  ["white", [0.171, 0.442, 0.056], [0.008, 0.018, 0.016]],
];
const TAIL: readonly Part[] = [
  ["chestnut", [-0.045, 0.03, 0], [0.11, 0.05, 0.05], -0.5],
  ["cream", [-0.105, 0.085, 0], [0.06, 0.1, 0.06], 0.25],
];

const mirrored = ([colour, [x, y, z], size, back, out = 0]: Part): Part => [colour, [x, y, -z], size, back, -out];

export class DogModel {
  readonly group = new THREE.Group();
  private readonly tail = new THREE.Group();
  private readonly shape: THREE.Material;
  private readonly paints = new Map(Object.values(COLOURS).map((colour) => [colour, paint(colour)]));

  constructor() {
    for (const part of [...BODY, ...HEAD, ...ON_EACH_SIDE, ...ON_EACH_SIDE.map(mirrored)]) this.group.add(this.box(part));
    this.tail.position.set(-0.17, 0.05, 0);
    this.tail.add(...TAIL.map((part) => this.box(part)));
    this.group.add(this.tail);
    this.shape = showThrough(this.group, INK);
    this.group.add(withNoOutline(shadowPatch(0.75, 0.6)));
  }

  private box([colour, at, size, back = 0, out = 0]: Part): THREE.Mesh {
    const mesh = new THREE.Mesh(new RoundedBoxGeometry(...size, 2, Math.min(0.03, Math.min(...size) * 0.4)), this.paints.get(COLOURS[colour]));
    mesh.position.set(...at);
    mesh.rotation.set(out, 0, back);
    mesh.receiveShadow = true;
    return mesh;
  }

  // Whether his shape shows through the furniture in front of him.
  set showsThrough(shows: boolean) {
    this.shape.visible = shows;
  }

  wag(now: number): void {
    this.tail.rotation.y = Math.sin(now * 14) * 0.5;
  }
}
