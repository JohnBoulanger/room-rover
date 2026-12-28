// The home in calm blues: low walls, so that you look into each room from above, and furniture.
import * as THREE from "three";
import { type Box, footprint, FURNITURE, roomAt, ROOMS, WALLS } from "../home.ts";
import { HOUSE, INK } from "../look.ts";
import { blocksOf } from "../shapes.ts";
import { Batches, cylinder, drawnTexture, flatPlane, sharpBox, softBox, darkWhereUnseen, paint } from "./meshes.ts";

const WALL_HEIGHT = 0.55;
const WALL_HALF = 0.08;
const SKIRTING = 0.12;
const SOFT_KINDS = new Set(["sofa", "bed", "dogbed", "tub"]);
const ROUND_KINDS = new Set(["bin", "lamp", "drums"]);
const LEAVES = [[-0.12, 0.55, 0.06, 0.19], [0.13, 0.6, -0.04, 0.2], [0, 0.52, -0.13, 0.17], [0.02, 0.84, 0.03, 0.19], [-0.05, 1.05, -0.03, 0.14]] as const;

// One painted side of a wall: the wall runs from `from` to `to` along x ("flat") or along y.
type WallSide = { flat: boolean; from: number; to: number; at: number; side: 1 | -1 };

export function houseModel(): THREE.Group {
  const house = new THREE.Group();
  const batches = new Batches();
  addFurniture(batches);
  const sides = addWalls(batches);
  batches.addTo(house);
  for (const { box: [left, top, right, bottom] } of ROOMS) {
    const floor = new THREE.Mesh(flatPlane(right - left, bottom - top), darkWhereUnseen(paint(HOUSE.floor)));
    floor.position.set((left + right) / 2, 0, (top + bottom) / 2);
    floor.receiveShadow = true;
    house.add(floor);
  }
  house.add(...contactShadows(sides));
  return house;
}

function addFurniture(batches: Batches): void {
  for (const thing of FURNITURE) {
    for (const { x0, x1, y0, y1, z0, z1, tint } of blocksOf(thing)) {
      const [w, d, h] = [x1 - x0, y1 - y0, z1 - z0];
      const isShade = thing.kind === "lamp" && z0 > 1;
      const shape = ROUND_KINDS.has(thing.kind)
        ? cylinder((w / 2) * (isShade ? 0.7 : 1), w / 2, h)
        : softBox(w, h, d, SOFT_KINDS.has(thing.kind) ? 0.07 : 0.025);
      batches.add(HOUSE[tint], shape.translate((x0 + x1) / 2, z0, (y0 + y1) / 2));
    }
    if (thing.kind !== "plant") continue;
    for (const [dx, z, dy, radius] of LEAVES) {
      const leaf = new THREE.SphereGeometry(radius * 1.1, 20, 14);
      batches.add(HOUSE.thing, leaf.translate(thing.x + dx * 1.1, z * 1.1, thing.y + dy * 1.1));
    }
  }
}

// A white wall with a cap. The side to a room is a little darker, with a white skirting board.
function addWalls(batches: Batches): WallSide[] {
  const sides: WallSide[] = [];
  for (const [x0, y0, x1, y1] of WALLS) {
    const flat = y0 === y1;
    const [from, to, at] = flat ? [x0, x1, y0] : [y0, y1, x0];
    const slab = (colour: string, start: number, end: number, off: number, half: number, low: number, high: number) =>
      batches.add(colour, flat
        ? sharpBox(start, low, at + off - half, end, high, at + off + half)
        : sharpBox(at + off - half, low, start, at + off + half, high, end));
    slab(HOUSE.wall, from - WALL_HALF, to + WALL_HALF, 0, WALL_HALF, 0, WALL_HEIGHT);
    slab(HOUSE.wall, from - 0.11, to + 0.11, 0, 0.115, WALL_HEIGHT, WALL_HEIGHT + 0.05);
    for (const side of [-1, 1] as const) {
      const middle = (from + to) / 2;
      if (roomAt(flat ? [middle, at + side * 0.3] : [at + side * 0.3, middle]) === undefined) continue;
      slab(HOUSE.paint, from, to, side * 0.087, 0.007, SKIRTING, WALL_HEIGHT - 0.001);
      slab(HOUSE.wall, from, to, side * 0.092, 0.014, 0, SKIRTING);
      sides.push({ flat, from, to, at, side });
    }
  }
  for (const { box: [left, top, right, bottom] } of ROOMS) {
    batches.add(HOUSE.wall, sharpBox(left - 0.16, -0.12, top - 0.16, right + 0.16, -0.012, bottom + 0.16));
  }
  return sides;
}

// A soft dark patch where furniture and walls meet the floor.
function contactShadows(sides: readonly WallSide[]): THREE.Object3D[] {
  const reach = 0.5;
  const patches = FURNITURE.map(footprint).map(([left, top, right, bottom]: Box) => ({
    x: (left + right) / 2, y: (top + bottom) / 2, w: (right - left) * 1.55, d: (bottom - top) * 1.55, turn: 0,
  }));
  const strips = sides.map(({ flat, from, to, at, side }) => {
    const middle = (from + to) / 2;
    const off = at + side * (0.1 + reach / 2);
    const turn = flat ? (side > 0 ? 0 : Math.PI) : side * (Math.PI / 2);
    return { x: flat ? middle : off, y: flat ? off : middle, w: to - from, d: reach, turn };
  });
  return [shadowMesh(patchTexture(), 0.45, patches), shadowMesh(stripTexture(), 0.34, strips)];
}

export const patchTexture = (): THREE.Texture =>
  drawnTexture(128, 128, (g) => {
    g.filter = "blur(11px)";
    g.fillStyle = "#fff";
    g.beginPath();
    g.roundRect(24, 24, 80, 80, 14);
    g.fill();
  });

const stripTexture = (): THREE.Texture =>
  drawnTexture(4, 64, (g) => {
    const fade = g.createLinearGradient(0, 0, 0, 64);
    fade.addColorStop(0, "rgba(255,255,255,1)");
    fade.addColorStop(0.35, "rgba(255,255,255,.42)");
    fade.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = fade;
    g.fillRect(0, 0, 4, 64);
  });

export const shadowMaterial = (map: THREE.Texture, opacity: number): THREE.MeshBasicMaterial =>
  new THREE.MeshBasicMaterial({
    map, color: INK, transparent: true, opacity, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1,
  });

type Patch = { x: number; y: number; w: number; d: number; turn: number };

function shadowMesh(texture: THREE.Texture, opacity: number, patches: readonly Patch[]): THREE.InstancedMesh {
  const mesh = new THREE.InstancedMesh(flatPlane(1, 1), shadowMaterial(texture, opacity), patches.length);
  const place = new THREE.Object3D();
  patches.forEach(({ x, y, w, d, turn }, i) => {
    place.position.set(x, 0.007, y);
    place.scale.set(w, 1, d);
    place.rotation.y = turn;
    place.updateMatrix();
    mesh.setMatrixAt(i, place.matrix);
  });
  mesh.frustumCulled = false;
  mesh.renderOrder = 1;
  return mesh;
}
