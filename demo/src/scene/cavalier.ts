// The dog: a Cavalier King Charles Spaniel in blenheim colours, sitting. There is no 3D file. The
// body is a formula that gives, for each point in space, the distance to the nearest fur (a
// "signed distance", negative inside). Soft eggs and limbs melt together into one smooth body, and
// surfaceOf() turns the formula into about 19,000 triangles when the page starts.
import * as THREE from "three";
import { INK } from "../look.ts";
import { paint, shadowPatch, showThrough, withNoOutline } from "./meshes.ts";

type Vec = readonly [number, number, number];
type Distance = (x: number, y: number, z: number) => number;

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
  egg(-0.075, 0.11, 0, 0.115, 0.1, 0.098),
  limb([-0.07, 0.14, 0], 0.092, [0.03, 0.25, 0], 0.07),
  egg(0.055, 0.215, 0, 0.058, 0.09, 0.064),
  limb([0.035, 0.27, 0], 0.062, [0.055, 0.35, 0], 0.052),
  ...bothSides((s) => [
    egg(-0.045, 0.08, s * 0.086, 0.088, 0.075, 0.04),
    egg(0.045, 0.022, s * 0.1, 0.052, 0.023, 0.028),
    limb([0.07, 0.2, s * 0.044], 0.031, [0.095, 0.035, s * 0.047], 0.024),
    egg(0.112, 0.021, s * 0.048, 0.038, 0.021, 0.028),
  ]),
], 0.035);

const head = melted([
  egg(0.07, 0.418, 0, 0.08, 0.074, 0.075),
  egg(0.15, 0.388, 0, 0.042, 0.03, 0.034),
  ...bothSides((s) => [
    egg(0.1, 0.392, s * 0.032, 0.046, 0.042, 0.038),
    egg(0.158, 0.374, s * 0.017, 0.027, 0.024, 0.022),
  ]),
], 0.028);

const ears = melted(bothSides((s) => [
  limb([0.052, 0.452, s * 0.058], 0.02, [0.05, 0.4, s * 0.092], 0.027),
  egg(0.05, 0.352, s * 0.098, 0.046, 0.075, 0.019),
  egg(0.052, 0.292, s * 0.1, 0.04, 0.05, 0.017),
  egg(0.036, 0.272, s * 0.1, 0.022, 0.036, 0.013),
  egg(0.068, 0.27, s * 0.1, 0.022, 0.034, 0.013),
]), 0.03);

const tail = melted([
  limb([0, 0, 0], 0.024, [-0.07, 0.045, 0], 0.022),
  limb([-0.07, 0.045, 0], 0.03, [-0.115, 0.125, 0], 0.024),
  egg(-0.125, 0.12, 0, 0.034, 0.05, 0.02),
], 0.035);

const waves: Distance = (x, y) => 0.0022 * Math.sin(y * 95 + x * 60) * Math.cos(x * 80);

const dog: Distance = (x, y, z) => {
  const wave = waves(x, y, z);
  const bodyAndHead = melt(body(x, y, z) + wave * 0.6, head(x, y, z), 0.03);
  return melt(bodyAndHead, ears(x, y, z) + wave * 1.5, 0.008);
};

const CHESTNUT: Vec = [0.5, 0.155, 0.042];
const CREAM: Vec = [1, 0.955, 0.89];

// Chestnut ears, eye patches, saddle, and hips. The rest is cream, with a blaze between the eyes.
function coat(x: number, y: number, z: number): Vec {
  const side = Math.abs(z);
  const ragged = 0.008 * Math.sin(x * 70 + z * 40) + 0.006 * Math.sin(y * 90);
  if (ears(x, y, z) < Math.min(head(x, y, z), body(x, y, z)) + 0.002) return CHESTNUT;
  if (y > 0.345 && x > -0.03) {
    const isMuzzle = x > 0.128 && y < 0.412;
    const isCrownSpot = y > 0.472 && length(x - 0.055, 0, z) < 0.013;
    if (isMuzzle) return CREAM;
    if (isCrownSpot) return CHESTNUT;
    const blaze = 0.013 + Math.max(0, x - 0.09) * 0.22;
    return side < blaze + ragged * 0.3 || y < 0.372 + ragged * 0.5 ? CREAM : CHESTNUT;
  }
  const isSaddle = x < 0.012 + ragged && y > 0.15 + ragged * 1.6 && x + y * 0.75 < 0.215;
  const isHip = length(x + 0.1, y - 0.105, side - 0.075) < 0.062 + ragged;
  return isSaddle || isHip ? CHESTNUT : CREAM;
}

const tailCoat = (x: number): Vec => (x > -0.05 ? CHESTNUT : CREAM);

// Cuts the space into small cubes. Each cube that the surface crosses gets one point, and each
// edge that the surface crosses joins the points of its four cubes ("surface nets").
function surfaceOf(shape: Distance, colour: (x: number, y: number, z: number) => Vec, low: Vec, high: Vec): THREE.BufferGeometry {
  const cube = 0.0088;
  const [nx, ny, nz] = [0, 1, 2].map((axis) => Math.ceil((high[axis]! - low[axis]!) / cube) + 1) as [number, number, number];
  const at = (i: number, j: number, k: number) => (k * ny + j) * nx + i;
  const depth = new Float32Array(nx * ny * nz);
  const pointOf = new Int32Array(nx * ny * nz).fill(-1);
  const [points, normals, colours, triangles]: [number[], number[], number[], number[]] = [[], [], [], []];
  for (let k = 0; k < nz; k++)
    for (let j = 0; j < ny; j++)
      for (let i = 0; i < nx; i++) depth[at(i, j, k)] = shape(low[0] + i * cube, low[1] + j * cube, low[2] + k * cube);

  for (let k = 0; k < nz - 1; k++)
    for (let j = 0; j < ny - 1; j++)
      for (let i = 0; i < nx - 1; i++) {
        const corners = Array.from({ length: 8 }, (_, c) => depth[at(i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2))]!);
        const inside = corners.filter((d) => d < 0).length;
        if (inside === 0 || inside === 8) continue;
        const middle = crossingPoint(corners);
        const [x, y, z] = [low[0] + (i + middle[0]) * cube, low[1] + (j + middle[1]) * cube, low[2] + (k + middle[2]) * cube];
        pointOf[at(i, j, k)] = points.length / 3;
        points.push(x, y, z);
        normals.push(...slopeOf(shape, x, y, z));
        colours.push(...colour(x, y, z));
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

  constructor() {
    const fur = paint("#ffffff", 0.8, true);
    this.part(surfaceOf(dog, coat, [-0.22, -0.015, -0.15], [0.22, 0.52, 0.15]), fur, [0, 0, 0]).receiveShadow = true;
    this.tail = this.part(surfaceOf(tail, tailCoat, [-0.19, -0.04, -0.05], [0.04, 0.2, 0.05]), fur, [-0.165, 0.055, 0]);
    const ball = new THREE.SphereGeometry(1, 20, 16);
    this.part(ball, paint("#241815", 0.35), [0.191, 0.399, 0], [0.011, 0.0095, 0.0145]);
    this.part(ball, paint("#ef7f86", 0.6), [0.172, 0.35, 0], [0.012, 0.012, 0.0105]);
    const eye = paint("#1d110d", 0.15);
    const shine = new THREE.MeshBasicMaterial({ color: "#ffffff" });
    for (const side of [-1, 1]) {
      this.part(ball, eye, [0.131, 0.422, side * 0.041], [0.0165, 0.0175, 0.0165]);
      this.part(ball, shine, [0.1455, 0.429, side * 0.0385], [0.0042, 0.0042, 0.0042]);
    }
    const collar = this.part(new THREE.TorusGeometry(0.062, 0.0085, 10, 32), paint("#3a7bff", 0.5), [0.05, 0.318, 0]);
    collar.rotation.set(Math.PI / 2, 0.28, 0);
    this.part(ball, paint("#ffc61a", 0.3), [0.118, 0.292, 0], [0.005, 0.015, 0.014]);
    showThrough(this.group, INK);
    this.group.add(withNoOutline(shadowPatch(0.75, 0.6)));
  }

  private part(shape: THREE.BufferGeometry, material: THREE.Material, at: Vec, size: Vec = [1, 1, 1]): THREE.Mesh {
    const mesh = new THREE.Mesh(shape, material);
    mesh.position.set(...at);
    mesh.scale.set(...size);
    this.group.add(mesh);
    return mesh;
  }

  wag(now: number): void {
    this.tail.rotation.y = Math.sin(now * 14) * 0.5;
  }
}
