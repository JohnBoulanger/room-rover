// The home: low walls, so that you look into each room from above, furniture, rugs, and small things.
import * as THREE from "three";
import { type Rug, RUGS, SMALL_THINGS } from "../decor.ts";
import { type Box, footprint, FURNITURE, type Point, type RoomId, roomAt, ROOMS, WALLS } from "../home.ts";
import { HOUSE, INK, ROOM_LOOKS, type Tint, TINTS } from "../look.ts";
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

function colourOf(tint: Tint, at: Point): string {
  if (tint !== "pop" && tint !== "popLight") return TINTS[tint];
  return ROOM_LOOKS[roomAt(at)?.id ?? "hall"][tint];
}

export function houseModel(): THREE.Group {
  const house = new THREE.Group();
  const batches = new Batches();
  addFurniture(batches);
  addSmallThings(batches);
  RUGS.forEach((rug) => addRug(batches, rug));
  const sides = addWalls(batches);
  batches.addTo(house);
  for (const { id, box: [left, top, right, bottom] } of ROOMS) {
    const material = paint("#ffffff");
    material.map = floorTexture(id, right - left, bottom - top);
    const floor = new THREE.Mesh(flatPlane(right - left, bottom - top), darkWhereUnseen(material));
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
      batches.add(colourOf(tint, [thing.x, thing.y]), shape.translate((x0 + x1) / 2, z0, (y0 + y1) / 2));
    }
    if (thing.kind !== "plant") continue;
    for (const [dx, z, dy, radius] of LEAVES) {
      const leaf = new THREE.SphereGeometry(radius * 1.1, 20, 14);
      batches.add(TINTS.leaf, leaf.translate(thing.x + dx * 1.1, z * 1.1, thing.y + dy * 1.1));
    }
  }
}

function addSmallThings(batches: Batches): void {
  for (const thing of SMALL_THINGS) {
    const shape =
      thing.form === "ball" ? new THREE.SphereGeometry(thing.radius, 16, 12).translate(0, thing.radius, 0)
      : thing.form === "round" ? cylinder(thing.radius, thing.radius * 0.92, thing.height)
      : softBox(thing.w, thing.height, thing.d, 0.03);
    batches.add(colourOf(thing.tint, [thing.x, thing.y]), shape.translate(thing.x, thing.z, thing.y));
  }
}

// A white edge, then the colour of the rug. Stripes go across its long side.
function addRug(batches: Batches, { room, box: [left, top, right, bottom], look }: Rug): void {
  const slab = (colour: string, x0: number, y0: number, x1: number, y1: number, height: number) =>
    batches.add(colour, sharpBox(x0, 0.002, y0, x1, height, y1));
  slab(HOUSE.wall, left, top, right, bottom, 0.012);
  const [x0, y0, x1, y1] = [left + 0.1, top + 0.1, right - 0.1, bottom - 0.1];
  slab(ROOM_LOOKS[room].rug, x0, y0, x1, y1, 0.018);
  if (look === "plain") {
    slab(HOUSE.wall, x0 + 0.14, y0 + 0.14, x1 - 0.14, y1 - 0.14, 0.022);
    slab(ROOM_LOOKS[room].rug, x0 + 0.2, y0 + 0.2, x1 - 0.2, y1 - 0.2, 0.026);
    return;
  }
  const isWide = x1 - x0 > y1 - y0;
  const [from, to] = isWide ? [x0, x1] : [y0, y1];
  const count = Math.max(5, Math.round((to - from) / 0.48));
  for (let i = 0; i < count; i++) {
    const at = from + ((i + 0.5) * (to - from)) / count;
    if (isWide) slab(HOUSE.wall, at - 0.04, y0, at + 0.04, y1, 0.024);
    else slab(HOUSE.wall, x0, at - 0.04, x1, at + 0.04, 0.024);
  }
}

const FLOOR_PIXELS_PER_M = 32;
const BOARD_M = 0.5;
const TILE_M = 0.6;

// Pale boards or tiles. Each second row of boards starts half a board later.
function floorTexture(room: RoomId, width: number, depth: number): THREE.Texture {
  const { lay, colour, line } = ROOM_LOOKS[room].floor;
  const texture = drawnTexture(width * FLOOR_PIXELS_PER_M, depth * FLOOR_PIXELS_PER_M, (g) => {
    g.scale(FLOOR_PIXELS_PER_M, FLOOR_PIXELS_PER_M);
    g.fillStyle = colour;
    g.fillRect(0, 0, width, depth);
    g.fillStyle = line;
    const step = lay === "boards" ? BOARD_M : TILE_M;
    for (let row = 0; row * step < depth; row++) {
      g.fillRect(0, row * step, width, 0.05);
      const across = lay === "boards" ? 2.4 : TILE_M;
      for (let x = lay === "boards" && row % 2 === 1 ? across / 2 : 0; x < width; x += across) g.fillRect(x, row * step, 0.05, step);
    }
  });
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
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
