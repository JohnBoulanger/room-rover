// The home: walls painted in the colour of each room, windows, furniture, and small things.
import * as THREE from "three";
import { BITS, type Bit, type Picture, PICTURES, RUGS, WINDOWS } from "../decor.ts";
import { type Box, footprint, FURNITURE, HOME_WIDTH, type Room, roomAt, ROOMS, WALLS } from "../home.ts";
import { ROOM_LOOKS, SHADE, type Tint, TINTS } from "../look.ts";
import { blocksOf } from "../shapes.ts";
import { Batches, cylinder, drawnTexture, flatPlane, sharpBox, softBox } from "./meshes.ts";

export const WALL_HEIGHT = 1.5;
const WALL_HALF = 0.08;
const SKIRTING = 0.12;
const FLOOR_PIXELS_PER_M = 56;
const SOFT_KINDS = new Set(["sofa", "bed", "dogbed", "tub"]);
const LEAVES = [[-0.12, 0.55, 0.06, 0.19], [0.13, 0.6, -0.04, 0.2], [0, 0.52, -0.13, 0.17], [0.02, 0.84, 0.03, 0.19], [-0.05, 1.05, -0.03, 0.14]] as const;

// One painted side of a wall: the wall runs from `from` to `to` along x ("flat") or along y.
type WallSide = { flat: boolean; from: number; to: number; at: number; side: 1 | -1 };

const colourOf = (tint: Tint, room: Room | undefined): string =>
  tint === "pop" ? ROOM_LOOKS[room?.id ?? "hall"].pop : TINTS[tint];

export function addHouse(scene: THREE.Scene): void {
  const batches = new Batches();
  addFurniture(batches);
  const sides = addWalls(batches);
  addWindows(batches);
  PICTURES.forEach((picture) => addPicture(batches, picture));
  BITS.forEach((bit) => addBit(batches, bit));
  for (const { room, box: [x0, y0, x1, y1] } of RUGS) {
    const middle = [(x0 + x1) / 2, (y0 + y1) / 2] as const;
    batches.add(TINTS.white, softBox(x1 - x0, 0.024, y1 - y0, 0.01).translate(middle[0], 0.002, middle[1]));
    batches.add(ROOM_LOOKS[room].rug, softBox(x1 - x0 - 0.3, 0.012, y1 - y0 - 0.3, 0.004).translate(middle[0], 0.02, middle[1]));
  }
  batches.addTo(scene);
  ROOMS.forEach((room, number) => scene.add(floorOf(room, number)));
  addContactShadows(scene, sides);
}

function addFurniture(batches: Batches): void {
  for (const thing of FURNITURE) {
    const room = roomAt([thing.x, thing.y]);
    for (const { x0, x1, y0, y1, z0, z1, tint } of blocksOf(thing)) {
      const [w, d, h] = [x1 - x0, y1 - y0, z1 - z0];
      const isShade = thing.kind === "lamp" && z0 > 1;
      const shape = thing.kind === "bin" || thing.kind === "lamp"
        ? cylinder((w / 2) * (isShade ? 0.7 : 1), w / 2, h)
        : softBox(w, h, d, SOFT_KINDS.has(thing.kind) ? 0.07 : 0.025);
      batches.add(colourOf(tint, room), shape.translate((x0 + x1) / 2, z0, (y0 + y1) / 2));
    }
    if (thing.kind !== "plant") continue;
    for (const [dx, z, dy, radius] of LEAVES) {
      const leaf = new THREE.SphereGeometry(radius * 1.1, 20, 14);
      batches.add(TINTS.leaf, leaf.translate(thing.x + dx * 1.1, z * 1.1, thing.y + dy * 1.1));
    }
  }
}

// A white core with a cap, then the paint and the skirting board of the room on each side.
function addWalls(batches: Batches): WallSide[] {
  const sides: WallSide[] = [];
  for (const [x0, y0, x1, y1] of WALLS) {
    const flat = y0 === y1;
    const [from, to, at] = flat ? [x0, x1, y0] : [y0, y1, x0];
    const slab = (colour: string, start: number, end: number, off: number, half: number, low: number, high: number) =>
      batches.add(colour, flat
        ? sharpBox(start, low, at + off - half, end, high, at + off + half)
        : sharpBox(at + off - half, low, start, at + off + half, high, end));
    slab(TINTS.wall, from - WALL_HALF, to + WALL_HALF, 0, WALL_HALF, 0, WALL_HEIGHT);
    slab(TINTS.wall, from - 0.11, to + 0.11, 0, 0.115, WALL_HEIGHT, WALL_HEIGHT + 0.05);
    const borders = ROOMS.flatMap(({ box }) => (flat ? [box[0], box[2]] : [box[1], box[3]]));
    const cuts = [...new Set([from, ...borders.filter((cut) => cut > from && cut < to), to])].sort((a, b) => a - b);
    cuts.slice(1).forEach((end, i) => {
      const start = cuts[i]!;
      for (const side of [-1, 1] as const) {
        const middle = (start + end) / 2;
        const room = roomAt(flat ? [middle, at + side * 0.3] : [at + side * 0.3, middle]);
        if (room === undefined) continue;
        slab(ROOM_LOOKS[room.id].paint, start, end, side * 0.087, 0.007, SKIRTING, WALL_HEIGHT - 0.001);
        slab(TINTS.wall, start, end, side * 0.092, 0.014, 0, SKIRTING);
        sides.push({ flat, from: start, to: end, at, side });
      }
    });
  }
  for (const { box: [left, top, right, bottom] } of ROOMS) {
    batches.add(TINTS.wall, sharpBox(left - 0.16, -0.12, top - 0.16, right + 0.16, -0.012, bottom + 0.16));
  }
  return sides;
}

// A white frame with two panes, seen from both sides of an outer wall.
function addWindows(batches: Batches): void {
  for (const { x, y, width } of WINDOWS) {
    const flat = x !== 0 && x !== HOME_WIDTH;
    const slab = (tint: Tint, start: number, end: number, low: number, high: number, half: number) =>
      batches.add(TINTS[tint as keyof typeof TINTS], flat
        ? sharpBox(x + start, low, y - half, x + end, high, y + half)
        : sharpBox(x - half, low, y + start, x + half, high, y + end));
    slab("white", -width / 2 - 0.05, width / 2 + 0.05, 0.62, 1.32, 0.112);
    slab("glass", -width / 2, -0.025, 0.68, 1.26, 0.118);
    slab("glass", 0.025, width / 2, 0.68, 1.26, 0.118);
    slab("white", -width / 2 - 0.09, width / 2 + 0.09, 0.58, 0.63, 0.15);
  }
}

function addPicture(batches: Batches, { x, y, faces, width, big, small }: Picture): void {
  const room = roomAt([x + 0.2, y + 0.2]);
  const half = Math.min(0.24, width * 0.42);
  const middle = 0.98;
  const slab = (tint: Tint, start: number, end: number, low: number, high: number, out: number) =>
    batches.add(colourOf(tint, room), faces === "south"
      ? sharpBox(x + start, low, y + WALL_HALF, x + end, high, y + WALL_HALF + out)
      : sharpBox(x + WALL_HALF, low, y + start, x + WALL_HALF + out, high, y + end));
  slab("ink", -width / 2 - 0.025, width / 2 + 0.025, middle - half - 0.025, middle + half + 0.025, 0.025);
  slab("white", -width / 2, width / 2, middle - half, middle + half, 0.032);
  slab(big, -width * 0.38, width * 0.38, middle - half * 0.74, middle + half * 0.1, 0.038);
  slab(small, width * 0.02, width * 0.26, middle + half * 0.22, middle + half * 0.7, 0.038);
}

function addBit(batches: Batches, bit: Bit): void {
  const shape =
    bit.shape === "ball" ? new THREE.SphereGeometry(bit.radius, 20, 14).translate(0, bit.radius, 0)
    : bit.shape === "cylinder" ? cylinder(bit.radius, bit.radius * 0.92, bit.height)
    : softBox(bit.w, bit.h, bit.d, 0.03);
  batches.add(colourOf(bit.tint, roomAt([bit.x, bit.y])), shape.translate(bit.x, bit.z, bit.y));
}

function floorOf({ id, box: [left, top, right, bottom] }: Room, seed: number): THREE.Mesh {
  const look = ROOM_LOOKS[id].floor;
  const [w, d] = [right - left, bottom - top];
  const random = randomFrom(seed + 7);
  const texture = drawnTexture(w * FLOOR_PIXELS_PER_M, d * FLOOR_PIXELS_PER_M, (g) => {
    const { width, height } = g.canvas;
    g.fillStyle = look.base;
    g.fillRect(0, 0, width, height);
    g.fillStyle = look.second;
    if (look.lay === "tile") drawTiles(g, (look.tile ?? 0.5) * FLOOR_PIXELS_PER_M);
    else drawBoards(g, random);
  });
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  const floor = new THREE.Mesh(flatPlane(w, d), new THREE.MeshStandardMaterial({ map: texture, roughness: 0.75 }));
  floor.position.set((left + right) / 2, 0, (top + bottom) / 2);
  floor.receiveShadow = true;
  return floor;
}

function drawTiles(g: CanvasRenderingContext2D, size: number): void {
  for (let row = 0; row * size < g.canvas.height; row++) {
    for (let column = row % 2 === 0 ? 1 : 0; column * size < g.canvas.width; column += 2) {
      g.fillRect(column * size, row * size, size, size);
    }
  }
}

function drawBoards(g: CanvasRenderingContext2D, random: () => number): void {
  const board = 0.24 * FLOOR_PIXELS_PER_M;
  for (let y = 0; y < g.canvas.height; y += board) {
    for (let x = -random() * 2 * FLOOR_PIXELS_PER_M; x < g.canvas.width; ) {
      const length = (1.6 + random() * 1.4) * FLOOR_PIXELS_PER_M;
      g.globalAlpha = random() * 0.5;
      g.fillRect(x, y, length, board);
      g.globalAlpha = 0.5;
      g.fillRect(x, y, 1.2, board);
      g.fillRect(x, y, length, 1.2);
      x += length;
    }
  }
}

// The same "random" numbers on each visit, so the floor always looks the same.
function randomFrom(seed: number): () => number {
  let state = seed;
  return () => (state = (state * 16807) % 2147483647) / 2147483647;
}

// A soft dark patch where furniture and walls meet the floor.
function addContactShadows(scene: THREE.Scene, sides: readonly WallSide[]): void {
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
  scene.add(shadowMesh(patchTexture(), 0.45, patches), shadowMesh(stripTexture(), 0.34, strips));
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
    map, color: SHADE, transparent: true, opacity, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1,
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
