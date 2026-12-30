// The dog: a Cavalier King Charles Spaniel in chestnut and cream, sitting. There is no 3D file. A formula
// gives, for each point in space, the distance to the nearest fur (a "signed distance", negative
// inside). Soft eggs and limbs melt together, and surfaceOf() turns the formula into triangles when the
// page starts. He looks along x, y is up, and he is 0.56 m high before the scene makes him larger.
import * as THREE from "three";
import { INK } from "../look.ts";
import { paint, shadowPatch, showThrough, withNoOutline } from "./meshes.ts";

type Vec = readonly [number, number, number];
type Distance = (x: number, y: number, z: number) => number;

const CREAM = "#fff6e8";
const CHESTNUT = "#c26a35";
const EAR = "#a9552a";
const EAR_TIP = "#8f4522";
const CUBE = 0.009;

const length = (x: number, y: number, z: number): number => Math.sqrt(x * x + y * y + z * z);

const egg = (cx: number, cy: number, cz: number, rx: number, ry: number, rz: number): Distance => (x, y, z) => {
  const [a, b, c] = [(x - cx) / rx, (y - cy) / ry, (z - cz) / rz];
  const size = length(a, b, c);
  const slope = length(a / rx, b / ry, c / rz);
  return slope < 1e-6 ? -Math.min(rx, ry, rz) : (size * (size - 1)) / slope;
};

const limb = (a: Vec, radiusA: number, b: Vec, radiusB: number): Distance => {
  const [dx, dy, dz] = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const squared = dx * dx + dy * dy + dz * dz;
  return (x, y, z) => {
    const along = Math.max(0, Math.min(1, ((x - a[0]) * dx + (y - a[1]) * dy + (z - a[2]) * dz) / squared));
    return length(x - a[0] - dx * along, y - a[1] - dy * along, z - a[2] - dz * along) - (radiusA + (radiusB - radiusA) * along);
  };
};

const melt = (a: number, b: number, softness: number): number => {
  const mix = Math.max(0, softness - Math.abs(a - b)) / softness;
  return Math.min(a, b) - mix * mix * softness * 0.25;
};

const melted = (parts: readonly Distance[], softness: number): Distance => (x, y, z) =>
  parts.reduce((nearest, part) => melt(nearest, part(x, y, z), softness), 1);

const bothSides = (parts: (side: number) => Distance[]): Distance[] => [1, -1].flatMap(parts);

const body = melted([
  egg(-0.09, 0.1, 0, 0.12, 0.1, 0.105),
  limb([-0.075, 0.13, 0], 0.095, [0.025, 0.26, 0], 0.076),
  limb([0.03, 0.28, 0], 0.07, [0.045, 0.36, 0], 0.06),
  // Long fur on the chest
  egg(0.065, 0.235, 0, 0.062, 0.085, 0.076),
  egg(0.092, 0.17, 0, 0.034, 0.06, 0.042),
  ...bothSides((s) => [
    egg(-0.055, 0.088, s * 0.085, 0.092, 0.082, 0.046),
    egg(0.045, 0.026, s * 0.108, 0.052, 0.027, 0.034),
    egg(0.075, 0.19, s * 0.04, 0.045, 0.065, 0.036),
    limb([0.07, 0.2, s * 0.05], 0.04, [0.09, 0.04, s * 0.052], 0.032),
    egg(0.106, 0.026, s * 0.053, 0.042, 0.027, 0.036),
  ]),
], 0.03);

// The head has its own zero point, where it sits on the neck.
const skull = melted([
  egg(0, 0.1, 0, 0.106, 0.098, 0.104),
  egg(0.068, 0.054, 0, 0.056, 0.052, 0.074),
  egg(0.1, 0.05, 0, 0.038, 0.032, 0.04),
  ...bothSides((s) => [egg(0.102, 0.036, s * 0.022, 0.035, 0.03, 0.029)]),
], 0.03);

// Set high, wide, and long, with a wave in the fur at the end.
const ears = melted(bothSides((s) => [
  limb([-0.01, 0.16, s * 0.075], 0.026, [-0.02, 0.125, s * 0.118], 0.036),
  egg(-0.022, 0.065, s * 0.136, 0.072, 0.08, 0.034),
  egg(-0.022, 0, s * 0.146, 0.074, 0.05, 0.034),
  ...[-0.074, -0.024, 0.026].map((x, i) => egg(x, -0.042 - (i === 1 ? 0.012 : 0), s * 0.15, 0.028, 0.034, 0.024)),
]), 0.02);

const head: Distance = (x, y, z) => melt(skull(x, y, z), ears(x, y, z), 0.008);

const tail = melted([
  limb([0, 0, 0], 0.026, [-0.06, 0.04, 0], 0.028),
  limb([-0.06, 0.04, 0], 0.036, [-0.1, 0.12, 0], 0.036),
  egg(-0.115, 0.13, 0, 0.042, 0.05, 0.03),
  egg(-0.09, 0.18, 0, 0.026, 0.045, 0.02),
], 0.03);

// A saddle on the back and a patch on each hip.
const bodyCoat = (x: number, y: number, z: number): string => {
  const isSaddle = y > 0.17 && x + y * 0.62 < 0.13;
  const isHip = length(x + 0.075, y - 0.105, 0) < 0.062 && Math.abs(z) > 0.05;
  return isSaddle || isHip ? CHESTNUT : CREAM;
};

// Chestnut ears and a patch round each eye. The muzzle, the cheeks, and a wide stripe on the forehead are cream.
const headCoat = (x: number, y: number, z: number): string => {
  if (ears(x, y, z) < skull(x, y, z)) return y < -0.02 ? EAR_TIP : EAR;
  const stripe = 0.02 + Math.max(0, y - 0.1) * 0.22;
  const isPatch = Math.abs(z) > stripe && y > 0.058 && x < 0.1;
  return isPatch ? CHESTNUT : CREAM;
};

// Cuts the space into small cubes. Each cube that the surface crosses gets one point, and each
// edge that the surface crosses joins the points of its four cubes ("surface nets").
function surfaceOf(shape: Distance, colour: (x: number, y: number, z: number) => string, low: Vec, high: Vec): THREE.BufferGeometry {
  const [nx, ny, nz] = [0, 1, 2].map((axis) => Math.ceil((high[axis]! - low[axis]!) / CUBE) + 1) as [number, number, number];
  const at = (i: number, j: number, k: number) => (k * ny + j) * nx + i;
  const depth = new Float32Array(nx * ny * nz);
  const pointOf = new Int32Array(nx * ny * nz).fill(-1);
  const [points, normals, colours, triangles]: [number[], number[], number[], number[]] = [[], [], [], []];
  for (let k = 0; k < nz; k++)
    for (let j = 0; j < ny; j++)
      for (let i = 0; i < nx; i++) depth[at(i, j, k)] = shape(low[0] + i * CUBE, low[1] + j * CUBE, low[2] + k * CUBE);

  for (let k = 0; k < nz - 1; k++)
    for (let j = 0; j < ny - 1; j++)
      for (let i = 0; i < nx - 1; i++) {
        // Most cubes are far from the fur.
        if (Math.abs(depth[at(i, j, k)]!) > 4 * CUBE) continue;
        const corners = Array.from({ length: 8 }, (_, c) => depth[at(i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2))]!);
        const inside = corners.filter((d) => d < 0).length;
        if (inside === 0 || inside === 8) continue;
        const middle = crossingPoint(corners);
        const [x, y, z] = [low[0] + (i + middle[0]) * CUBE, low[1] + (j + middle[1]) * CUBE, low[2] + (k + middle[2]) * CUBE];
        pointOf[at(i, j, k)] = points.length / 3;
        points.push(x, y, z);
        normals.push(...slopeOf(shape, x, y, z));
        colours.push(...new THREE.Color(colour(x, y, z)).toArray());
      }

  const join = (a: number, b: number, c: number, d: number, isTurned: boolean) =>
    isTurned ? triangles.push(a, c, b, a, d, c) : triangles.push(a, b, c, a, c, d);
  const p = (i: number, j: number, k: number) => pointOf[at(i, j, k)]!;
  for (let k = 1; k < nz - 1; k++)
    for (let j = 1; j < ny - 1; j++)
      for (let i = 1; i < nx - 1; i++) {
        const isInside = depth[at(i, j, k)]! < 0;
        if (isInside !== depth[at(i + 1, j, k)]! < 0) join(p(i, j - 1, k - 1), p(i, j, k - 1), p(i, j, k), p(i, j - 1, k), !isInside);
        if (isInside !== depth[at(i, j + 1, k)]! < 0) join(p(i - 1, j, k - 1), p(i - 1, j, k), p(i, j, k), p(i, j, k - 1), !isInside);
        if (isInside !== depth[at(i, j, k + 1)]! < 0) join(p(i - 1, j - 1, k), p(i, j - 1, k), p(i, j, k), p(i - 1, j, k), !isInside);
      }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
  geometry.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colours, 3));
  geometry.setIndex(triangles);
  return geometry;
}

// The mean of the points where the surface crosses the 12 edges of a cube, in parts of the cube.
function crossingPoint(corners: readonly number[]): Vec {
  let [x, y, z, crossings] = [0, 0, 0, 0];
  for (let a = 0; a < 8; a++) {
    for (const axis of [1, 2, 4]) {
      const b = a | axis;
      if (a === b || corners[a]! < 0 === corners[b]! < 0) continue;
      const along = corners[a]! / (corners[a]! - corners[b]!);
      x += (a & 1) + (axis === 1 ? along : 0);
      y += ((a >> 1) & 1) + (axis === 2 ? along : 0);
      z += (a >> 2) + (axis === 4 ? along : 0);
      crossings++;
    }
  }
  return [x / crossings, y / crossings, z / crossings];
}

function slopeOf(shape: Distance, x: number, y: number, z: number): Vec {
  const step = 0.003;
  const dx = shape(x + step, y, z) - shape(x - step, y, z);
  const dy = shape(x, y + step, z) - shape(x, y - step, z);
  const dz = shape(x, y, z + step) - shape(x, y, z - step);
  const size = length(dx, dy, dz) || 1;
  return [dx / size, dy / size, dz / size];
}

export class DogModel {
  readonly group = new THREE.Group();
  private readonly tail: THREE.Mesh;
  private readonly shape: THREE.Material;

  constructor() {
    const fur = paint("#ffffff", 0.85, true);
    const ball = new THREE.SphereGeometry(1, 16, 12);
    const black = paint("#21130f", 0.3);
    this.part(this.group, surfaceOf(body, bodyCoat, [-0.24, -0.015, -0.16], [0.18, 0.44, 0.16]), fur, [0, 0, 0]);
    this.tail = this.part(this.group, surfaceOf(tail, () => CREAM, [-0.18, -0.04, -0.05], [0.04, 0.24, 0.05]), fur, [-0.19, 0.06, 0]);
    const collar = this.part(this.group, new THREE.TorusGeometry(0.072, 0.011, 8, 28), paint("#2f7fd6", 0.6), [0.045, 0.325, 0]);
    collar.rotation.set(Math.PI / 2, 0.25, 0);
    this.part(this.group, ball, paint("#ffc93a", 0.4), [0.126, 0.297, 0], [0.008, 0.018, 0.017]);

    // He looks up a little, so the camera sees his face.
    const face = new THREE.Group();
    face.position.set(0.05, 0.36, 0);
    face.rotation.z = 0.2;
    this.group.add(face);
    this.part(face, surfaceOf(head, headCoat, [-0.13, -0.12, -0.21], [0.16, 0.22, 0.21]), fur, [0, 0, 0]);
    this.part(face, ball, black, [0.136, 0.066, 0], [0.014, 0.015, 0.022]);
    this.part(face, ball, paint("#ee8288", 0.7), [0.122, 0.01, 0], [0.02, 0.009, 0.016]);
    const shine = new THREE.MeshBasicMaterial({ color: "#ffffff" });
    for (const side of [-1, 1]) {
      this.part(face, ball, black, [0.084, 0.094, side * 0.058], [0.023, 0.028, 0.026]);
      this.part(face, ball, shine, [0.104, 0.107, side * 0.053], [0.005, 0.008, 0.008]);
    }
    this.shape = showThrough(this.group, INK);
    this.group.add(withNoOutline(shadowPatch(0.75, 0.6)));
  }

  private part(to: THREE.Object3D, shape: THREE.BufferGeometry, material: THREE.Material, at: Vec, size: Vec = [1, 1, 1]): THREE.Mesh {
    const mesh = new THREE.Mesh(shape, material);
    mesh.position.set(...at);
    mesh.scale.set(...size);
    mesh.receiveShadow = true;
    to.add(mesh);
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
