// The home. The walls in the north and in the west have their full height, with windows and pictures.
// All others are cut low, because the camera looks from the south-east and must see into each room.
import * as THREE from "three";
import { FLOOR_THINGS, type FloorThing, type Rug, RUGS } from "../decor.ts";
import { FURNITURE, type RoomId, ROOMS, WALLS } from "../home.ts";
import { type Paint, PAINT, ROOM_LOOKS } from "../look.ts";
import { Builder, drawn } from "./builder.ts";
import { addFurniture } from "./furniture.ts";
import { darkWhereUnseen } from "./meshes.ts";
import { ART, books, framed, vase } from "./things.ts";

const HIGH_M = 2.65;
const LOW_M = 0.45;
// Half of the thickness of a wall, and the front of the north wall.
const HALF = 0.09;
const FRONT = HALF + 0.015;
const PIXELS_PER_M = 26;

export function houseModel(): { house: THREE.Group; glows: THREE.Group } {
  const b = new Builder();
  addFurniture(b, FURNITURE);
  for (const { id, box: [left, top, right, bottom] } of ROOMS) {
    b.picture(floorTexture(b, id, right - left, bottom - top), "up", left, 0, top, right - left, bottom - top);
    b.box("steelDark", left - 0.13, -0.2, top - 0.13, right - left + 0.26, 0.19, bottom - top + 0.26);
  }
  RUGS.forEach((rug) => addRug(b, rug));
  FLOOR_THINGS.forEach((thing) => addFloorThing(b, thing));
  addWalls(b);
  addNorthWall(b);
  addPeople(b);
  return { house: b.build(darkWhereUnseen), glows: b.glows };
}

// ---------- floors and rugs

function floorTexture(b: Builder, room: RoomId, width: number, depth: number): THREE.Texture {
  const { lay, colours } = ROOM_LOOKS[room].floor;
  return drawn(width * PIXELS_PER_M, depth * PIXELS_PER_M, (g, w, h) => {
    const fill = (colour: string, x: number, y: number, a: number, c: number) => {
      g.fillStyle = colour;
      g.fillRect(x, y, a, c);
    };
    if (lay === "tiles") drawTiles(b, fill, w, h, colours);
    else if (lay === "herringbone") drawHerringbone(b, fill, w, h, colours);
    else drawPlanks(b, fill, w, h, colours);
  });
}

type Fill = (colour: string, x: number, y: number, w: number, h: number) => void;
type DrawFloor = (b: Builder, fill: Fill, w: number, h: number, colours: readonly string[]) => void;

const TILE = 13;
const drawTiles: DrawFloor = (_, fill, w, h, colours) => {
  for (let y = 0; y < h; y += TILE) {
    for (let x = 0; x < w; x += TILE) {
      const isDark = (x + y) / TILE % 2;
      fill(colours[isDark]!, x, y, TILE, TILE);
      fill(isDark ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.4)", x + 1, y + 1, TILE - 3, 1);
      fill("rgba(70,90,100,.16)", x + TILE - 1, y, 1, TILE);
      fill("rgba(70,90,100,.16)", x, y + TILE - 1, TILE, 1);
    }
  }
};

const BLOCK = 16;
const drawHerringbone: DrawFloor = (b, fill, w, h, colours) => {
  for (let y = 0; y < h; y += BLOCK) {
    for (let x = 0; x < w; x += BLOCK) {
      const stands = (x + y) / BLOCK % 2 === 1;
      for (let i = 0; i < BLOCK; i += 5.34) {
        if (stands) fill(b.pick(colours), x + i, y, 5, BLOCK);
        else fill(b.pick(colours), x, y + i, BLOCK, 5);
        if (stands) fill("#ab7c4b", x + i + 5, y, 1, BLOCK);
        else fill("#ab7c4b", x, y + i + 5, BLOCK, 1);
      }
    }
  }
};

const PLANK = 6;
const drawPlanks: DrawFloor = (b, fill, w, h, colours) => {
  for (let y = 0; y < h; y += PLANK) {
    for (let x = -b.random(0, 40); x < w; ) {
      const long = Math.floor(b.random(34, 68));
      fill(b.pick(colours), x, y, long, PLANK);
      fill("rgba(255,235,200,.2)", x + 1, y + 1, long - 3, 1);
      // The grain of the wood.
      for (let k = 0; k < 3; k++) fill("rgba(120,75,35,.22)", x + b.random(4, long - 10), y + 2 + k, b.random(4, 12), 1);
      fill("#a87746", x + long - 1, y, 1, PLANK);
      x += long;
    }
    fill("#b07f4e", 0, y + PLANK - 1, w, 1);
  }
};

function addRug(b: Builder, { room, box: [left, top, right, bottom], look }: Rug): void {
  const [base, line, dots] = ROOM_LOOKS[room].rug;
  const [w, d] = [right - left, bottom - top];
  const texture = drawn(w * PIXELS_PER_M, d * PIXELS_PER_M, (g, wide, high) => {
    const fill: Fill = (colour, x, y, a, c) => {
      g.fillStyle = colour;
      g.fillRect(x, y, a, c);
    };
    fill(line, 0, 0, wide, high);
    fill(base, 2, 2, wide - 4, high - 4);
    fill(line, 5, 5, wide - 10, high - 10);
    fill(base, 6, 6, wide - 12, high - 12);
    if (look === "stars") {
      for (let y = 11; y < high - 9; y += 9) {
        for (let x = 11; x < wide - 9; x += 9) {
          fill((x + y) % 2 ? dots : line, x, y - 1, 1, 3);
          fill((x + y) % 2 ? dots : line, x - 1, y, 3, 1);
        }
      }
    } else {
      const middle = Math.floor(high / 2);
      for (let x = 13; x < wide - 10; x += 14) {
        for (let k = -4; k <= 4; k++) fill(dots, x - (4 - Math.abs(k)), middle + k, 2 * (4 - Math.abs(k)) + 1, 1);
        fill(line, x - 1, middle - 1, 3, 3);
      }
    }
    // The weave.
    for (let y = 0; y < high; y += 2) fill("rgba(40,30,30,.07)", 0, y, wide, 1);
  });
  b.picture(texture, "up", left, 0.012, top, w, d);
  // The fringe on the two short sides.
  const isWide = w >= d;
  for (let at = 0; at < (isWide ? d : w) - 0.03; at += 0.07) {
    if (isWide) for (const x of [left - 0.05, right]) b.slab(line, x, 0.004, top + at, 0.05, 0.008, 0.03);
    else for (const z of [top - 0.05, bottom]) b.slab(line, left + at, 0.004, z, 0.03, 0.008, 0.05);
  }
}

function addFloorThing(b: Builder, { kind, at: [x, z], paint }: FloorThing): void {
  if (kind === "ball") return b.ball(paint, x, 0.1, z, 0.1);
  if (kind === "shoes") {
    for (const side of [-0.07, 0.07]) {
      b.soft(paint, x + side - 0.05, 0, z - 0.1, 0.1, 0.08, 0.2, 0.03);
      b.soft("white", x + side - 0.05, 0, z - 0.1, 0.1, 0.02, 0.21, 0.01);
    }
    return;
  }
  b.tube(paint, x, 0, z, 0.13, 0.15, 0.08, 18);
  b.tube(kind === "food" ? "woodDark" : "water", x, 0.075, z, 0.1, 0.1, 0.01);
}

// ---------- walls

// A wall runs from `from` to `to` along x when it is flat, or along z, at the line `line`.
type Wall = { flat: boolean; from: number; to: number; line: number; height: number };

function addWalls(b: Builder): void {
  for (const [x0, y0, x1, y1] of WALLS) {
    const flat = y0 === y1;
    const line = flat ? y0 : x0;
    const wall: Wall = { flat, line, from: flat ? x0 : y0, to: flat ? x1 : y1, height: line === 0 ? HIGH_M : LOW_M };
    const { from, to, height } = wall;
    wallSlab(b, wall, PAINT.trim, from - HALF, to + HALF, -HALF + 0.01, HALF - 0.01, 0, height);
    wallSlab(b, wall, PAINT.white, from - HALF - 0.02, to + HALF + 0.02, -HALF - 0.02, HALF + 0.02, height, height + 0.05);
    for (const { id, box: [left, top, right, bottom] } of ROOMS) {
      const [near, far, start, end] = flat ? [top, bottom, left, right] : [left, right, top, bottom];
      const side = near === line ? 1 : far === line ? -1 : 0;
      const [a, c] = [Math.max(from, start), Math.min(to, end)];
      if (side !== 0 && c - a > 0.05) paintSide(b, wall, ROOM_LOOKS[id].wall, side, a, c);
    }
    for (const end of [from, to]) if (height === LOW_M && isDoor(wall, end)) addDoorPost(b, wall, end);
  }
}

// `a` and `c` are the ends along the wall, and `near` and `far` go across it.
function wallSlab(b: Builder, { flat, line }: Wall, colour: string, a: number, c: number, near: number, far: number, low: number, high: number): void {
  if (flat) b.slab(colour, a, low, line + near, c - a, high - low, far - near);
  else b.slab(colour, line + near, low, a, far - near, high - low, c - a);
}

// The paint of a room on its side of the wall, with a skirting board. A high wall also has panels.
function paintSide(b: Builder, wall: Wall, colour: string, side: number, a: number, c: number): void {
  const layer = (paint: string, thick: number, low: number, high: number, from = a, to = c) => {
    const [near, far] = side > 0 ? [HALF - 0.012, HALF + thick] : [-HALF - thick, -HALF + 0.012];
    wallSlab(b, wall, paint, from, to, near, far, low, high);
  };
  layer(colour, 0.002, 0, wall.height);
  layer(PAINT.white, 0.022, 0, 0.11);
  if (wall.height === LOW_M) return;
  layer(PAINT.white, 0.012, 0.11, 0.8);
  layer(PAINT.white, 0.035, 0.8, 0.85);
  layer(PAINT.white, 0.03, HIGH_M - 0.12, HIGH_M - 0.02);
  const count = Math.round((c - a) / 0.55);
  const part = (c - a) / count;
  for (let i = 0; i < count; i++) {
    const [from, to] = [a + (i + 0.12) * part, a + (i + 0.88) * part];
    for (const y of [0.2, 0.7]) layer(PAINT.trim, 0.016, y, y + 0.02, from, to);
    for (const x of [from, to]) layer(PAINT.trim, 0.016, 0.2, 0.72, x, x + 0.02);
  }
}

// Whether a wall ends at an open door, and not at another wall.
function isDoor({ flat, line, from, to }: Wall, end: number): boolean {
  const [x, y] = flat ? [end, line] : [line, end];
  const touching = WALLS.filter(([x0, y0, x1, y1]) => x >= x0 && x <= x1 && y >= y0 && y <= y1);
  return touching.length === 1 && from !== to;
}

function addDoorPost(b: Builder, wall: Wall, end: number): void {
  const start = end === wall.from ? end - HALF - 0.03 : end + HALF - 0.05;
  wallSlab(b, wall, PAINT.wood, start, start + 0.08, -HALF - 0.04, HALF + 0.04, 0, LOW_M + 0.09);
}

// ---------- the high north wall

function addNorthWall(b: Builder): void {
  addWindow(b, 1, 1.1, 1.05, 1.15, ["blue", "blueLight"]);
  addWindow(b, 5.4, 1.5, 1.05, 1.15, ["blue", "blueLight"]);
  addWindow(b, 11, 1.15, 1.2, 0.95);
  addWindow(b, 17.9, 1.5, 1.05, 1.15, ["green", "greenLight"]);
  addWindow(b, 23.9, 1.5, 1.05, 1.15, ["rose", "roseLight"]);
  addWindow(b, 27, 1.2, 1.05, 1.15, ["rose", "roseLight"]);
  framed(b, ART.mountains, 2.75, 1.5, FRONT, 0.55, 0.6);
  framed(b, ART.dog, 3.5, 1.7, FRONT, 0.38, 0.38);
  framed(b, ART.shapes, 4.1, 1.5, FRONT, 0.42, 0.6);
  framed(b, ART.sunset, 16.6, 1.35, FRONT, 0.75, 0.6);
  framed(b, ART.mountains, 20.1, 1.35, FRONT, 0.6, 0.7);
  framed(b, ART.shapes, 22.1, 1.95, FRONT, 0.5, 0.4);
  addKitchenWall(b);
}

// A window with hills behind it, and curtains when it has two colours for them.
function addWindow(b: Builder, x: number, w: number, y: number, h: number, curtains?: readonly [Paint, Paint]): void {
  const view = drawn(w * 30, h * 30, (g, wide, high) => {
    const sky = g.createLinearGradient(0, 0, 0, high);
    sky.addColorStop(0, "#9fd0ea");
    sky.addColorStop(0.6, "#ffe3b0");
    sky.addColorStop(1, "#ffd48e");
    g.fillStyle = sky;
    g.fillRect(0, 0, wide, high);
    for (let i = 0; i < wide; i++) {
      g.fillStyle = "#8fae9f";
      g.fillRect(i, Math.floor(high * 0.62 + Math.sin(i * 0.35) * 2 + Math.sin(i * 0.9) * 1.4), 1, high);
      g.fillStyle = "#5f9458";
      g.fillRect(i, Math.floor(high * 0.76 + Math.sin(i * 0.6 + 1) * 2), 1, high);
    }
    g.fillStyle = "rgba(255,255,255,.45)";
    for (let i = 0; i < high; i++) g.fillRect(Math.floor(wide * 0.55 - i * 0.5), i, 3, 1);
  });
  b.picture(view, "south", x, y, FRONT + 0.005, w, h, true);
  for (const at of [x - 0.05, x + w / 2 - 0.025, x + w - 0.01]) b.box("white", at, y - 0.03, FRONT, 0.06, h + 0.06, 0.05);
  for (const at of [y - 0.05, y + h * 0.55, y + h]) b.box("white", x - 0.05, at, FRONT, w + 0.1, 0.05, 0.05);
  b.box("white", x - 0.12, y - 0.09, FRONT, w + 0.24, 0.05, 0.16);
  if (curtains === undefined) return;
  b.box("woodDark", x - 0.35, y + h + 0.14, FRONT + 0.06, w + 0.7, 0.03, 0.03);
  for (let i = 0; i < 4; i++) {
    for (const left of [x - 0.33 + i * 0.09, x + w + 0.24 - i * 0.09]) b.soft(curtains[i % 2]!, left, y - 0.5, FRONT + 0.03, 0.09, h + 0.64, 0.07, 0.03);
  }
}

function addKitchenWall(b: Builder): void {
  const tiles = drawn(150, 16, (g, wide, high) => {
    g.fillStyle = PAINT.white;
    g.fillRect(0, 0, wide, high);
    for (let y = 0; y < high; y += 4) {
      for (let x = y % 8 ? -4 : 0; x < wide; x += 8) {
        g.fillStyle = b.pick(["#e8f1ec", "#d8e8e2", "#c4ddd5", "#f3f6ee"]);
        g.fillRect(x, y, 7, 3);
      }
    }
  });
  b.picture(tiles, "south", 10.15, 0.92, FRONT + 0.004, 4, 0.5);
  for (const [x, w, doors] of [[10.2, 0.7, 2], [13.15, 1, 2]] as const) {
    b.soft("teal", x, 1.5, FRONT, w, 0.72, 0.34, 0.015);
    for (let i = 0; i < doors; i++) {
      const [left, wide] = [x + (i * w) / doors, w / doors];
      b.box("tealLight", left + 0.02, 1.53, FRONT + 0.34, wide - 0.04, 0.66, 0.014);
      b.box("teal", left + 0.07, 1.59, FRONT + 0.354, wide - 0.14, 0.54, 0.004);
      b.box("brass", left + (i % 2 ? 0.05 : wide - 0.07), 1.57, FRONT + 0.355, 0.02, 0.12, 0.02);
    }
    b.box("cream", x - 0.02, 2.22, FRONT, w + 0.04, 0.05, 0.38);
  }
  // The hood over the stove, with its light.
  b.soft("steel", 12.18, 1.62, FRONT, 0.7, 0.14, 0.46, 0.02);
  b.soft("steel", 12.33, 1.76, FRONT, 0.38, 0.85, 0.3, 0.02);
  b.lit("glow", new THREE.BoxGeometry(0.42, 0.02, 0.2).translate(12.51, 1.61, FRONT + 0.2));
  b.glow(12.55, 1.4, 0.35, 1.1, 0.35);
  // Two shelves and a clock.
  b.box("woodLight", 9.35, 1.6, FRONT, 0.6, 0.04, 0.2);
  (["white", "blueLight", "roseLight"] as const).forEach((paint, i) => b.tube(paint, 9.45 + i * 0.18, 1.64, FRONT + 0.1, 0.055, 0.05, 0.12, 10));
  b.box("woodLight", 14.45, 1.95, FRONT, 1.2, 0.04, 0.24);
  books(b, 14.5, 1.99, FRONT + 0.03, 0.6, 0.13, 0.24);
  vase(b, 15.4, 1.99, FRONT + 0.12, "white", "leafLight");
  b.dial("woodDark", 9.75, 2.2, FRONT, 0.19, 0.05);
  b.dial("white", 9.75, 2.2, FRONT + 0.01, 0.16, 0.05);
  b.box("ink", 9.74, 2.2, FRONT + 0.06, 0.02, 0.12, 0.006);
  b.box("ink", 9.75, 2.19, FRONT + 0.06, 0.08, 0.02, 0.006);
  // Two lamps over the kitchen island.
  for (const x of [11.4, 12.25]) {
    b.tube("ink", x, 2.13, 3.4, 0.008, 0.008, 0.9, 5);
    b.tube("teal", x, 1.96, 3.4, 0.05, 0.19, 0.18, 18);
    b.lit("glow", new THREE.CylinderGeometry(0.12, 0.12, 0.04, 14).translate(x, 1.95, 3.4));
    b.glow(x, 1.93, 3.4, 1.2, 0.5);
  }
  b.pool(12.2, 0.93, 3.4, 3.4, 0.22);
  b.pool(18.575, 0.72, 3.6, 4, 0.22);
}

// Somebody reads on the large sofa, and a cat sleeps on the small one.
export const READER = [2.9, 4.12] as const;

function addPeople(b: Builder): void {
  b.at(READER[0], READER[1], Math.PI, () => {
    b.soft("teal", -0.17, 0.48, -0.1, 0.34, 0.42, 0.24, 0.08);
    b.ball("skin", 0, 1.02, 0.02, 0.13);
    b.ball("hair", 0, 1.07, -0.02, 0.135);
    for (const x of [-0.16, 0.03]) b.soft("ink", x, 0.46, 0.12, 0.13, 0.13, 0.42);
    b.soft("cream", -0.13, 0.72, 0.24, 0.26, 0.18, 0.04, 0.01);
  });
  b.at(1.3, 2.25, 0.9, () => {
    b.soft("fur", -0.1, 0.48, -0.17, 0.2, 0.15, 0.36, 0.07);
    b.ball("fur", 0, 0.65, 0.18, 0.085);
    for (const x of [-0.05, 0.05]) b.shape(PAINT.fur, new THREE.ConeGeometry(0.03, 0.06, 4).translate(x, 0.74, 0.18));
    b.shape(PAINT.fur, new THREE.TorusGeometry(0.1, 0.025, 6, 12, 3.4).rotateX(Math.PI / 2).translate(0.1, 0.52, -0.12));
  });
}
