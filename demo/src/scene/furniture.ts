// Draws the furniture. Each piece stands with its back to the north and goes w metres to the right and
// d metres to the front, and houseModel() turns it to its wall. How the cars see past the furniture is
// in src/shapes.ts, with simpler shapes.
import * as THREE from "three";
import { type Furniture, type FurnitureKind, type RoomId, roomAt, type Side } from "../home.ts";
import { PAINT, type Paint, ROOM_LOOKS } from "../look.ts";
import { type Builder, drawn } from "./builder.ts";
import { ART, books, candle, cushion, drops, mug, plant, plate, vase } from "./things.ts";

type Draw = (b: Builder, w: number, d: number, room: RoomId, count: number) => void;

const TURNS: Record<Side, number> = { n: 0, s: Math.PI, w: Math.PI / 2, e: -Math.PI / 2 };

export function addFurniture(b: Builder, things: readonly Furniture[]): void {
  things.forEach(({ kind, x, y, w, d, back }, count) => {
    const isSideways = back === "e" || back === "w";
    const [wide, deep] = isSideways ? [d, w] : [w, d];
    const turn = TURNS[back];
    const [cos, sin] = [Math.cos(turn), Math.sin(turn)];
    // The corner of the piece, from its middle.
    const [left, top] = [x - (cos * wide + sin * deep) / 2, y - (cos * deep - sin * wide) / 2];
    b.at(left, top, turn, () => DRAW[kind](b, wide, deep, roomAt([x, y])!.id, count));
  });
}

function legs(b: Builder, w: number, d: number, h: number, thick = 0.06): void {
  for (const x of [0.03, w - thick - 0.03]) for (const z of [0.03, d - thick - 0.03]) b.box("woodDark", x, 0, z, thick, h, thick);
}

// A wooden top with lines between its boards.
function board(b: Builder, w: number, d: number, y: number, thick = 0.06): void {
  b.soft("woodLight", -0.02, y, -0.02, w + 0.04, thick, d + 0.04, 0.02);
  for (let z = 0.14; z < d; z += 0.14) b.box("wood", 0, y + thick, z, w, 0.002, 0.008);
}

const TABLE_TOP = 0.705;
const COUNTER_TOP = 0.91;

function setTable(b: Builder, w: number, d: number): void {
  b.box("cream", w / 2 - 0.17, TABLE_TOP, 0.1, 0.34, 0.008, d - 0.2);
  for (const z of [0.12, d - 0.17]) b.box("green", w / 2 - 0.17, TABLE_TOP + 0.007, z, 0.34, 0.004, 0.05);
  for (const x of [0.22, w - 0.22]) {
    for (const z of [0.65, 1.95]) {
      plate(b, x, TABLE_TOP, z);
      b.tube("glass", x + (x < w / 2 ? 0.16 : -0.16), TABLE_TOP, z - 0.18, 0.035, 0.025, 0.11, 8);
    }
  }
  vase(b, w / 2, TABLE_TOP, d / 2, "white", "roseLight");
  for (const z of [0.75, 1.85]) candle(b, w / 2, TABLE_TOP, z);
  b.soft("wood", 0.45, TABLE_TOP, 0.2, 0.3, 0.03, 0.2, 0.01);
  b.soft("bread", 0.48, TABLE_TOP + 0.03, 0.24, 0.24, 0.08, 0.11);
}

function chessBoard(b: Builder, w: number, d: number): void {
  const squares = drawn(24, 24, (g) => {
    for (let i = 0; i < 64; i++) {
      g.fillStyle = (i + (i >> 3)) % 2 === 1 ? PAINT.woodDark : PAINT.cream;
      g.fillRect((i % 8) * 3, (i >> 3) * 3, 3, 3);
    }
  });
  b.picture(squares, "up", w / 2 - 0.25, TABLE_TOP + 0.005, d / 2 - 0.25, 0.5, 0.5);
  for (let i = 0; i < 9; i++) b.tube(i % 2 ? "ink" : "white", w / 2 - 0.22 + (i % 4) * 0.125, TABLE_TOP, d / 2 - 0.2 + ((i * 0.05) % 0.4), 0.018, 0.028, 0.09, 8);
  mug(b, w - 0.14, TABLE_TOP, 0.2, "teal");
}

function puzzle(b: Builder): void {
  const pieces = drawn(30, 20, (g, wide, high) => {
    g.fillStyle = PAINT.glass;
    g.fillRect(0, 0, wide, high);
    for (let i = 0; i < 40; i++) {
      g.fillStyle = PAINT[b.pick(["teal", "blue", "rose", "cream", "plum", "peach"] as const)];
      g.fillRect(Math.floor(b.random(0, 28)), Math.floor(b.random(0, 18)), 3, 2);
    }
  });
  b.picture(pieces, "up", 0.25, TABLE_TOP + 0.005, 0.15, 0.65, 0.45);
  mug(b, 1, TABLE_TOP, 0.2, "blue");
}

// The doors and drawers of the kitchen counter. The stove takes the fourth of the six parts.
function cupboards(b: Builder, part: number, d: number): void {
  for (const i of [0, 2, 4]) {
    const x = i * part;
    b.box("tealLight", x + 0.03, 0.12, d, part - 0.06, 0.69, 0.018);
    b.box("tealDark", x + 0.09, 0.18, d + 0.018, part - 0.18, 0.57, 0.004);
    b.box("teal", x + 0.11, 0.2, d + 0.02, part - 0.22, 0.53, 0.006);
    b.box("brass", x + part - 0.12, 0.5, d + 0.02, 0.022, 0.16, 0.025);
  }
  for (const i of [1, 5]) {
    for (const y of [0.12, 0.36, 0.6]) {
      b.box("tealLight", i * part + 0.03, y, d, part - 0.06, 0.21, 0.018);
      b.box("brass", (i + 0.5) * part - 0.08, y + 0.12, d + 0.018, 0.16, 0.02, 0.025);
    }
  }
}

function stove(b: Builder, x: number, wide: number, d: number): void {
  b.soft("steel", x + 0.01, 0.1, d - 0.01, wide - 0.02, 0.73, 0.04, 0.01);
  b.soft("ink", x + 0.07, 0.2, d + 0.03, wide - 0.14, 0.34, 0.012, 0.01);
  b.lit("peach", new THREE.BoxGeometry(wide - 0.22, 0.1, 0.004).translate(x + wide / 2, 0.3, d + 0.045));
  b.box("white", x + 0.06, 0.6, d + 0.045, wide - 0.12, 0.025, 0.03);
  for (let i = 0; i < 4; i++) b.ball("ink", x + 0.12 + i * 0.135, 0.74, d + 0.035, 0.026);
  b.box("blueLight", x + 0.2, 0.4, d + 0.06, 0.2, 0.2, 0.015);
  b.soft("ink", x + 0.02, COUNTER_TOP, 0.05, wide - 0.04, 0.02, 0.54, 0.01);
  for (const [dx, z] of [[0.17, 0.19], [0.47, 0.19], [0.17, 0.45], [0.47, 0.45]] as const) b.hoop("steelDark", x + dx, 0.94, z, 0.085);
  // A pot, and two eggs in a pan.
  b.tube("peach", x + 0.17, 0.95, 0.19, 0.12, 0.11, 0.15, 18);
  b.tube("clay", x + 0.17, 1.1, 0.19, 0.125, 0.125, 0.02, 18);
  b.ball("ink", x + 0.17, 1.13, 0.19, 0.02);
  b.tube("ink", x + 0.47, 0.95, 0.45, 0.12, 0.1, 0.04, 18);
  b.box("woodDark", x + 0.45, 0.965, 0.55, 0.04, 0.02, 0.2);
  b.ball("white", x + 0.5, 0.97, 0.43, 0.05);
  b.ball("flame", x + 0.44, 0.985, 0.45, 0.035);
}

function kitchenSink(b: Builder, x: number): void {
  b.box("steel", x, COUNTER_TOP + 0.001, 0.12, 0.62, 0.006, 0.4);
  b.box("steelDark", x + 0.04, COUNTER_TOP + 0.004, 0.16, 0.54, 0.006, 0.32);
  b.box("water", x + 0.06, COUNTER_TOP + 0.008, 0.18, 0.3, 0.004, 0.28);
  b.tube("steelDark", x + 0.31, COUNTER_TOP, 0.08, 0.018, 0.022, 0.26, 8);
  b.box("steelDark", x + 0.295, 1.15, 0.08, 0.03, 0.025, 0.18);
  b.tube("greenLight", x + 0.7, COUNTER_TOP, 0.12, 0.03, 0.035, 0.13, 8);
}

function onTheCounter(b: Builder, w: number): void {
  // A toaster with toast, three jars, vegetables on a board, a block of knives, and a mug.
  b.soft("steel", 0.12, COUNTER_TOP, 0.14, 0.32, 0.2, 0.2);
  b.soft("bread", 0.2, 1.08, 0.19, 0.14, 0.08, 0.03, 0.01);
  (["cream", "bread", "glass"] as const).forEach((paint, i) => {
    b.tube(paint, w - 0.98 + i * 0.17, COUNTER_TOP, 0.14, 0.06, 0.06, 0.17 - i * 0.02, 12);
    b.tube("wood", w - 0.98 + i * 0.17, 1.08 - i * 0.02, 0.14, 0.063, 0.063, 0.025, 12);
  });
  b.soft("woodLight", w - 0.5, COUNTER_TOP, 0.2, 0.36, 0.025, 0.26, 0.01);
  drops(b, ["rose", "leafLight", "peach", "leafMid"], w - 0.32, 0.96, 0.33, 0.07);
  b.soft("woodDark", w - 0.2, COUNTER_TOP, 0.04, 0.12, 0.22, 0.13, 0.01);
  for (let i = 0; i < 3; i++) b.box("ink", w - 0.18 + i * 0.035, 1.13, 0.08, 0.018, 0.07, 0.03);
  mug(b, 1.55, COUNTER_TOP, 0.42, "rose");
}

const drawer = (b: Builder, x: number, y: number, z: number, w: number, h: number): void => {
  b.box("woodLight", x, y, z, w, h, 0.014);
  b.tube("brass", x + w / 2, y + h / 2 - 0.02, z + 0.02, 0.022, 0.022, 0.03, 8);
};

const DRAW: Record<FurnitureKind, Draw> = {
  table: (b, w, d, room) => {
    legs(b, w, d, 0.64, 0.08);
    for (const z of [0.08, d - 0.1]) b.box("woodDark", 0.1, 0.54, z, w - 0.2, 0.09, 0.03);
    board(b, w, d, 0.64);
    if (room === "dining") setTable(b, w, d);
    else if (room === "living") chessBoard(b, w, d);
    else puzzle(b);
  },
  coffee: (b, w, d) => {
    legs(b, w, d, 0.34, 0.05);
    b.box("woodLight", 0.06, 0.12, 0.06, w - 0.12, 0.03, d - 0.12);
    board(b, w, d, 0.34, 0.05);
    b.box("blue", 0.1, 0.395, 0.15, 0.3, 0.035, 0.22);
    b.box("cream", 0.12, 0.43, 0.16, 0.26, 0.03, 0.19);
    mug(b, w - 0.18, 0.395, 0.2, "white");
    b.soft("ink", w * 0.55, 0.395, d - 0.24, 0.2, 0.025, 0.06, 0.01);
    b.tube("woodDark", w * 0.5, 0.395, d * 0.6, 0.11, 0.08, 0.05);
    drops(b, ["leafLight", "peach", "leafLight"], w * 0.5, 0.46, d * 0.6, 0.04);
  },
  desk: (b, w, d, room) => {
    b.soft("woodLight", 0, 0.66, 0, w, 0.05, d, 0.015);
    b.box("woodDark", 0.03, 0, 0.05, 0.38, 0.66, d - 0.1);
    for (const y of [0.07, 0.27, 0.47]) drawer(b, 0.06, y, d - 0.05, 0.32, 0.17);
    b.box("woodDark", w - 0.1, 0, 0.05, 0.06, 0.66, d - 0.1);
    for (let i = 0; i < (room === "study" ? 2 : 1); i++) {
      const x = w * 0.42 + i * 0.62;
      b.box("steelDark", x + 0.2, 0.71, 0.12, 0.14, 0.02, 0.1);
      b.box("steelDark", x + 0.25, 0.71, 0.14, 0.03, 0.16, 0.02);
      b.soft("ink", x, 0.84, 0.1, 0.56, 0.35, 0.04, 0.01);
      const code = drawn(30, 18, (g, wide, high) => {
        g.fillStyle = PAINT.ink;
        g.fillRect(0, 0, wide, high);
        for (let y = 2; y < 16; y += 2) {
          g.fillStyle = PAINT[b.pick(["screen", "leafLight", "flame", "glass"] as const)];
          g.fillRect(2 + (y % 3), y, Math.floor(b.random(6, 22)), 1);
        }
      });
      b.picture(code, "south", x + 0.02, 0.86, 0.145, 0.52, 0.31, true);
    }
    b.soft("white", w * 0.5, 0.71, 0.36, 0.4, 0.02, 0.13, 0.01);
    b.soft("ink", w * 0.5 + 0.46, 0.71, 0.38, 0.06, 0.025, 0.09, 0.01);
    mug(b, 0.5, 0.71, 0.35, "teal");
    b.box("white", 0.12, 0.71, 0.3, 0.2, 0.01, 0.26);
    // A desk lamp.
    b.tube("ink", 0.2, 0.71, 0.16, 0.07, 0.08, 0.02, 12);
    b.box("ink", 0.19, 0.71, 0.15, 0.02, 0.34, 0.02);
    b.shape(PAINT.green, new THREE.ConeGeometry(0.1, 0.13, 12).rotateX(0.4).translate(0.2, 1.06, 0.22));
  },
  chair: (b, w, d, room) => {
    for (const x of [0.03, w - 0.075]) {
      b.box("woodDark", x, 0, 0.03, 0.045, 0.9, 0.045);
      b.box("woodDark", x, 0, d - 0.075, 0.045, 0.42, 0.045);
    }
    b.soft("wood", 0.01, 0.4, 0.01, w - 0.02, 0.05, d - 0.02, 0.02);
    b.soft(ROOM_LOOKS[room].pop, 0.04, 0.45, 0.05, w - 0.08, 0.05, d - 0.09, 0.02);
    for (const y of [0.58, 0.7, 0.82]) b.box("wood", 0.05, y, 0.035, w - 0.1, 0.055, 0.03);
  },
  stool: (b, w, d, room) => {
    const [x, z] = [w / 2, d / 2];
    for (const [a, c] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const) {
      const leg = new THREE.CylinderGeometry(0.018, 0.022, 0.62, 6).rotateZ(-a * 0.13).rotateX(c * 0.13);
      b.shape(PAINT.woodDark, leg.translate(x + a * 0.1, 0.31, z + c * 0.1));
    }
    b.hoop("steelDark", x, 0.22, z, 0.13);
    b.tube("woodLight", x, 0.6, z, 0.17, 0.15, 0.05, 18);
    b.tube(ROOM_LOOKS[room].popLight, x, 0.65, z, 0.15, 0.16, 0.035, 18);
  },
  counter: (b, w, d) => {
    const part = w / 6;
    b.box("ink", 0.02, 0, 0.02, w - 0.04, 0.08, d - 0.08);
    b.box("teal", 0, 0.08, 0, w, 0.76, d);
    b.soft("marble", -0.03, 0.84, 0, w + 0.06, 0.07, d + 0.04, 0.015);
    for (let i = 0; i < 26; i++) b.box("stone", b.random(0, w - 0.1), COUNTER_TOP + 0.001, b.random(0, d), 0.05, 0.001, 0.015);
    cupboards(b, part, d);
    stove(b, 3 * part, part, d);
    kitchenSink(b, 1.2 * part);
    onTheCounter(b, w);
  },
  island: (b, w, d) => {
    b.box("ink", 0.05, 0, 0.05, w - 0.1, 0.08, d - 0.1);
    b.box("cream", 0, 0.08, 0, w, 0.76, d);
    const part = w / 4;
    for (let x = 0; x < w - 0.1; x += part) {
      b.box("marble", x + 0.04, 0.13, d, part - 0.08, 0.66, 0.016);
      b.box("trim", x + 0.1, 0.19, d + 0.016, part - 0.2, 0.54, 0.004);
    }
    for (const z of [0.05, 0.05 + d / 2]) b.box("trim", w, 0.13, z, 0.016, 0.66, d / 2 - 0.1);
    b.soft("woodLight", -0.08, 0.84, -0.08, w + 0.16, 0.075, d + 0.16, 0.02);
    for (let z = 0.05; z < d; z += 0.13) b.box("wood", -0.07, 0.915, z, w + 0.14, 0.002, 0.01);
    // A bowl of fruit, a loaf on its board, a recipe on a tablet, flowers, and a glass.
    b.tube("white", 0.42, 0.917, 0.3, 0.21, 0.12, 0.09, 20);
    drops(b, ["rose", "leafLight", "peach", "rose", "leafLight"], 0.42, 1.02, 0.3, 0.1);
    drops(b, ["peach", "leafLight"], 0.42, 1.08, 0.3, 0.03);
    b.soft("woodDark", 1.35, 0.917, 0.2, 0.5, 0.03, 0.32, 0.01);
    b.soft("bread", 1.42, 0.945, 0.27, 0.22, 0.1, 0.14, 0.05);
    for (let i = 0; i < 3; i++) b.soft("cream", 1.67 + i * 0.045, 0.945, 0.28, 0.025, 0.09, 0.12, 0.01);
    b.box("steel", 1.5, 0.948, 0.45, 0.24, 0.008, 0.03);
    b.box("ink", 1.74, 0.948, 0.45, 0.09, 0.015, 0.03);
    b.soft("steel", 0.95, 0.917, 0.52, 0.36, 0.015, 0.24, 0.01);
    const recipe = drawn(24, 14, (g, wide, high) => {
      g.fillStyle = PAINT.white;
      g.fillRect(0, 0, wide, high);
      g.fillStyle = PAINT.teal;
      g.fillRect(2, 2, 9, 2);
      g.fillStyle = PAINT.steelDark;
      for (let y = 6; y < 13; y += 2) g.fillRect(2, y, 18, 1);
    });
    b.picture(recipe, "up", 0.97, 0.935, 0.54, 0.32, 0.2);
    mug(b, 0.82, 0.917, 0.66, "blue");
    vase(b, 2.1, 0.917, 0.62, "blueLight", "white");
    b.tube("glass", 1.95, 0.917, 0.25, 0.045, 0.035, 0.15, 10);
  },
  fridge: (b, w, d) => {
    b.soft("glass", 0, 0.03, 0, w, 1.72, d - 0.04);
    b.soft("enamel", 0.01, 0.05, d - 0.05, w - 0.02, 0.55, 0.05, 0.02);
    b.soft("enamel", 0.01, 0.63, d - 0.05, w - 0.02, 1.1, 0.05, 0.02);
    b.box("steelDark", 0.07, 0.72, d + 0.01, 0.025, 0.6, 0.03);
    b.box("steelDark", 0.07, 0.34, d + 0.01, 0.025, 0.2, 0.03);
    // Magnets, a drawing of the dog, a shopping list, and a basket on top.
    (["rose", "teal", "peach", "blue"] as const).forEach((paint, i) => b.box(paint, 0.2 + i * 0.12, 1.48 - (i % 2) * 0.05, d, 0.04, 0.04, 0.01));
    b.picture(drawn(20, 16, ART.dog), "south", 0.24, 1.06, d + 0.008, 0.28, 0.24);
    b.box("white", 0.55, 0.95, d, 0.16, 0.22, 0.006);
    for (const y of [1, 1.05, 1.1]) b.box("steelDark", 0.57, y, d + 0.006, 0.12, 0.012, 0.003);
    b.soft("woodLight", 0.1, 1.75, 0.15, 0.4, 0.18, 0.35, 0.03);
    b.ball("leafMid", 0.6, 1.86, 0.3, 0.12);
    b.ball("leafLight", 0.66, 1.82, 0.38, 0.09);
  },
  shelf: (b, w, d) => {
    b.box("wood", 0, 0, 0, w, 0.5, d);
    b.box("woodDark", 0.05, 0.05, d - 0.01, w - 0.1, 0.4, 0.015);
    b.box("woodLight", 0.03, 0.25, d - 0.06, w - 0.06, 0.025, 0.08);
    b.soft("woodLight", -0.02, 0.5, -0.01, w + 0.04, 0.035, d + 0.03, 0.01);
    books(b, 0.08, 0.07, d - 0.05, w * 0.5, 0.07, 0.17);
    books(b, 0.08, 0.29, d - 0.05, w * 0.7, 0.07, 0.17);
    b.soft("cardboard", w * 0.62, 0.07, d - 0.05, w * 0.28, 0.15, 0.08, 0.02);
    books(b, 0.06, 0.535, 0.06, w * 0.3, d * 0.55, 0.22);
    vase(b, w * 0.55, 0.535, d / 2, "teal", "roseLight");
    b.soft("cream", w * 0.72, 0.535, 0.08, 0.26, 0.12, 0.2, 0.02);
  },
  bookcase: (b, w, d) => {
    b.box("woodDark", 0, 0, 0, w, 1.42, 0.03);
    for (const x of [0, w / 2 - 0.02, w - 0.04]) b.box("wood", x, 0, 0, 0.04, 1.42, d);
    for (const y of [0.02, 0.36, 0.71, 1.06, 1.4]) b.box("woodLight", 0, y, 0, w, 0.035, d);
    for (const y of [0.055, 0.395, 0.745, 1.095]) books(b, 0.06, y, 0.05, w - 0.12, d - 0.08);
    vase(b, 0.2, 1.435, d / 2, "white", "leafLight");
    b.soft("steelDark", w * 0.5, 1.435, 0.08, 0.3, 0.14, 0.2, 0.02);
    books(b, w * 0.75, 1.435, 0.06, w * 0.18, d * 0.55, 0.2);
  },
  wardrobe: (b, w, d) => {
    b.soft("wood", 0, 0.05, 0, w, 1.75, d - 0.03, 0.02);
    for (const x of [0.03, w / 2 + 0.01]) {
      b.box("woodLight", x, 0.1, d - 0.03, w / 2 - 0.05, 1.65, 0.02);
      b.box("wood", x + 0.08, 0.2, d - 0.01, w / 2 - 0.21, 1.45, 0.006);
    }
    for (const x of [w / 2 - 0.07, w / 2 + 0.05]) b.box("steelDark", x, 0.85, d, 0.02, 0.2, 0.03);
    b.soft("cardboard", 0.2, 1.8, 0.08, 0.6, 0.25, 0.36, 0.03);
    b.soft("blueLight", 1, 1.8, 0.08, 0.5, 0.18, 0.36, 0.03);
  },
  dresser: (b, w, d) => {
    const columns = w > 1.1 ? 3 : 1;
    const part = w / columns;
    legs(b, w, d, 0.12, 0.05);
    b.soft("wood", 0, 0.1, 0, w, 0.62, d, 0.015);
    for (let i = 0; i < columns; i++) for (const y of [0.14, 0.43]) drawer(b, 0.03 + i * part, y, d, part - 0.06, 0.26);
    b.soft("woodLight", -0.02, 0.72, -0.01, w + 0.04, 0.03, d + 0.03, 0.01);
    if (columns === 1) {
      b.tube("cream", w / 2, 0.75, d / 2, 0.05, 0.07, 0.14, 10);
      b.lit("glow", new THREE.CylinderGeometry(0.09, 0.14, 0.17, 14).translate(w / 2, 0.98, d / 2));
      b.glow(w / 2, 0.98, d / 2, 1.1, 0.4);
      return;
    }
    vase(b, 0.22, 0.75, d / 2, "white", "plumLight");
    b.tube("tealDark", w - 0.3, 0.75, d / 2, 0.12, 0.08, 0.04);
    b.tube("cream", w * 0.5, 0.75, d / 2, 0.05, 0.05, 0.12, 10);
    b.box("woodDark", w * 0.62, 0.75, 0.06, 0.2, 0.24, 0.02);
    b.box("white", w * 0.62 + 0.02, 0.77, 0.08, 0.16, 0.2, 0.01);
  },
  bin: (b, w, d) => {
    b.tube("steel", w / 2, 0, d / 2, w / 2, w / 2 - 0.03, 0.52, 18);
    b.tube("ink", w / 2, 0.52, d / 2, w / 2 + 0.01, w / 2 + 0.01, 0.05, 18);
    b.box("ink", w / 2 - 0.06, 0.02, d - 0.02, 0.12, 0.025, 0.07);
  },
  box: (b, w, d, room) => {
    b.soft("cardboard", 0, 0, 0, w, 0.3, d, 0.01);
    b.box("cream", w / 2 - 0.04, 0.3, 0, 0.08, 0.004, d);
    b.box("ink", 0.08, 0.1, d, 0.12, 0.08, 0.003);
    // An amplifier in the music room, and toys in the others.
    if (room === "music") b.soft("ink", 0.05, 0.3, 0.04, w - 0.1, 0.32, d - 0.1, 0.02);
    else for (let i = 0; i < 5; i++) b.ball(b.pick(["teal", "rose", "blueLight"] as const), 0.12 + (i * (w - 0.24)) / 4, 0.32, d / 2 + ((i % 2) - 0.5) * 0.14, 0.06);
  },
  tv: (b, w, d) => {
    b.soft("wood", 0, 0.08, 0, w, 0.32, d, 0.015);
    legs(b, w, d, 0.1, 0.05);
    for (let i = 0; i < 3; i++) b.box(i === 1 ? "ink" : "woodLight", 0.04 + (i * w) / 3, 0.12, d, w / 3 - 0.08, 0.24, 0.012);
    b.box("ink", w / 2 - 0.2, 0.4, 0.12, 0.4, 0.03, 0.18);
    b.soft("ink", w * 0.12, 0.46, 0.14, w * 0.76, 0.78, 0.05, 0.015);
    const match = drawn(64, 34, (g, wide, high) => {
      const fill = (paint: Paint, x: number, y: number, a: number, c: number) => {
        g.fillStyle = PAINT[paint];
        g.fillRect(x, y, a, c);
      };
      fill("water", 0, 0, wide, high);
      fill("leaf", 0, 14, wide, high);
      for (let x = 0; x < wide; x += 10) fill("leafMid", x, 14, 5, high);
      fill("white", 31, 14, 1, 20);
      for (let i = 0; i < 9; i++) fill(i % 2 ? "rose" : "cream", 8 + i * 6, 17 + ((i * 7) % 13), 2, 4);
    });
    b.picture(match, "south", w * 0.12 + 0.03, 0.49, 0.195, w * 0.76 - 0.06, 0.72, true);
    b.glow(w / 2, 0.8, 0.4, 2, 0.12);
    b.soft("ink", 0.03, 0.4, 0.1, 0.14, 0.28, 0.16, 0.02);
    vase(b, w - 0.12, 0.4, d / 2, "teal", "leafLight");
  },
  sofa: (b, w, d, room) => {
    const { pop, popLight } = ROOM_LOOKS[room];
    for (const x of [0.08, w - 0.13]) for (const z of [0.06, d - 0.12]) b.box("woodDark", x, 0, z, 0.05, 0.1, 0.05);
    b.soft(pop, 0, 0.09, 0, w, 0.28, d, 0.05);
    b.soft(pop, 0, 0.3, 0, w, 0.52, 0.24, 0.08);
    for (const x of [0, w - 0.2]) b.soft(pop, x, 0.2, 0.05, 0.2, 0.42, d - 0.05, 0.08);
    const seats = w > 2 ? 3 : 2;
    const seat = (w - 0.42) / seats;
    for (let i = 0; i < seats; i++) {
      b.soft(popLight, 0.21 + i * seat, 0.34, 0.2, seat - 0.015, 0.14, d - 0.22);
      b.soft(popLight, 0.21 + i * seat, 0.46, 0.18, seat - 0.015, 0.34, 0.14, 0.05);
    }
    cushion(b, "cream", 0.42, 0.46, 0.42, 0.3);
    cushion(b, "peach", w - 0.42, 0.46, 0.42, -0.3);
    if (w <= 2) return;
    // A blanket over the back.
    b.soft("cream", w * 0.62, 0.5, -0.02, 0.42, 0.33, 0.29, 0.05);
    for (let i = 0; i < 4; i++) b.box("teal", w * 0.62, 0.56 + i * 0.07, -0.028, 0.42, 0.02, 0.01);
  },
  bed: (b, w, d, room) => {
    const { pop, popLight } = ROOM_LOOKS[room];
    b.soft("woodDark", 0, 0, 0, w, 1, 0.08, 0.03);
    for (let i = 0; i < 4; i++) b.box("wood", 0.08 + (i * w) / 4, 0.4, 0.08, w / 4 - 0.14, 0.5, 0.012);
    b.soft("wood", 0.02, 0.1, 0.06, w - 0.04, 0.2, d - 0.06, 0.02);
    b.soft("white", 0.05, 0.28, 0.09, w - 0.1, 0.2, d - 0.12, 0.06);
    b.soft(pop, 0.02, 0.3, 0.72, w - 0.04, 0.23, d - 0.72, 0.06);
    b.soft(popLight, 0.02, 0.32, 0.66, w - 0.04, 0.23, 0.24, 0.05);
    for (let i = 0; i < 5; i++) for (let k = 0; k < 3; k++) b.box(popLight, 0.15 + (i * (w - 0.3)) / 5 + (k % 2) * 0.12, 0.532, 1.02 + k * 0.3, 0.12, 0.004, 0.12);
    for (const x of [0.15, w / 2 + 0.05]) {
      b.soft("white", x, 0.46, 0.14, w / 2 - 0.2, 0.15, 0.38, 0.06);
      b.soft(popLight, x + 0.12, 0.52, 0.36, w / 2 - 0.44, 0.18, 0.12, 0.05);
    }
    b.soft("cream", 0.02, 0.36, d - 0.5, w - 0.04, 0.2, 0.34);
  },
  dogbed: (b, w, d) => {
    b.soft("blue", 0, 0, 0, w, 0.2, d, 0.09);
    b.soft("cream", 0.13, 0.1, 0.13, w - 0.26, 0.13, d - 0.26, 0.06);
    // A bone.
    b.soft("woodLight", 0.35, 0.22, 0.35, 0.2, 0.035, 0.05, 0.015);
    for (const x of [0.35, 0.55]) b.ball("woodLight", x, 0.24, 0.37, 0.03);
  },
  toilet: (b, w) => {
    b.soft("white", 0.02, 0.3, 0, w - 0.04, 0.42, 0.2);
    b.tube("white", w / 2, 0, 0.38, 0.14, 0.12, 0.3);
    b.tube("white", w / 2, 0.3, 0.4, 0.2, 0.16, 0.1, 18);
    b.tube("enamel", w / 2, 0.4, 0.4, 0.2, 0.2, 0.03, 18);
  },
  sink: (b, w, d) => {
    b.soft("blueLight", 0, 0.08, 0, w, 0.62, d - 0.02, 0.02);
    for (const x of [0.04, w / 2 + 0.02]) b.box("glass", x, 0.13, d - 0.02, w / 2 - 0.07, 0.53, 0.015);
    b.soft("white", -0.02, 0.7, 0, w + 0.04, 0.09, d + 0.02, 0.03);
    b.tube("glass", w / 2, 0.79, d / 2 + 0.02, 0.17, 0.17, 0.005, 18);
    b.box("steelDark", w / 2 - 0.015, 0.79, 0.06, 0.03, 0.17, 0.03);
    b.box("steelDark", w / 2 - 0.015, 0.94, 0.06, 0.03, 0.025, 0.14);
  },
  tub: (b, w, d) => {
    b.soft("white", 0, 0.04, 0, w, 0.52, d, 0.1);
    b.soft("water", 0.12, 0.5, 0.12, w - 0.24, 0.075, d - 0.24, 0.03);
    for (let i = 0; i < 22; i++) b.ball("white", b.random(0.25, 0.25 + w * 0.4), 0.58, b.random(0.2, d - 0.2), b.random(0.05, 0.1));
  },
  washer: (b, w, d) => {
    b.soft("enamel", 0, 0.02, 0, w, 0.86, d, 0.03);
    b.dial("steel", w / 2, 0.42, d, 0.22, 0.02);
    b.dial("slate", w / 2, 0.42, d + 0.02, 0.17, 0.015);
    b.box("steelDark", 0.05, 0.72, d, w - 0.1, 0.1, 0.008);
    b.ball("ink", w - 0.12, 0.77, d + 0.01, 0.03);
    b.soft("cream", 0.08, 0.89, 0.1, 0.45, 0.16, 0.36, 0.03);
    for (let i = 0; i < 4; i++) b.ball(b.pick(["blueLight", "roseLight", "white"] as const), 0.18 + i * 0.08, 1.05, 0.28, 0.09);
  },
  piano: (b, w, d) => {
    b.soft("ebony", 0, 0, 0, w, 1.12, d - 0.25, 0.02);
    b.box("ebonyLight", 0.06, 0.72, d - 0.25, w - 0.12, 0.3, 0.01);
    b.soft("ebony", 0, 0.52, d - 0.27, w, 0.12, 0.27, 0.02);
    b.box("white", 0.06, 0.64, d - 0.22, w - 0.12, 0.02, 0.2);
    for (let i = 0; i < 22; i++) if (i % 7 !== 2 && i % 7 !== 6) b.box("ink", 0.09 + (i * (w - 0.18)) / 22, 0.66, d - 0.22, 0.03, 0.015, 0.12);
    for (const x of [0.04, w - 0.12]) b.box("ebony", x, 0, d - 0.1, 0.08, 0.52, 0.08);
    b.box("white", w / 2 - 0.2, 0.76, d - 0.24, 0.4, 0.26, 0.02);
    b.soft("cream", 0.1, 1.12, 0.08, 0.2, 0.2, 0.2);
  },
  drums: (b, w, d) => {
    const drum = (x: number, y: number, z: number, radius: number, h: number) => {
      b.tube("plum", x, y, z, radius, radius, h, 20);
      b.tube("steel", x, y, z, radius + 0.012, radius + 0.012, 0.03, 20);
      b.tube("white", x, y + h, z, radius, radius, 0.015, 20);
    };
    b.dial("plum", w / 2, 0.33, d / 2 - 0.06, 0.32, 0.42);
    b.dial("white", w / 2, 0.33, d / 2 - 0.065, 0.3, 0.43);
    for (const x of [-0.22, 0.22]) drum(w / 2 + x, 0.68, d / 2 + 0.05, 0.16, 0.17);
    drum(0.3, 0, d / 2 - 0.1, 0.22, 0.5);
    drum(w - 0.3, 0.38, d / 2 - 0.15, 0.17, 0.14);
    for (const x of [0.15, w - 0.15]) {
      b.tube("steelDark", x, 0, d / 2 + 0.25, 0.015, 0.015, 1, 6);
      b.tube("brass", x, 1, d / 2 + 0.25, 0.24, 0.25, 0.02, 20);
    }
    b.tube("ink", w / 2, 0, 0.18, 0.16, 0.16, 0.45);
  },
  plant: (b, w, d, _room, count) => plant(b, w / 2, d / 2, count, b.pick(["clay", "cream", "blueLight", "teal"] as const)),
  lamp: (b, w, d) => {
    const [x, z] = [w / 2, d / 2];
    b.tube("ink", x, 0, z, 0.15, 0.16, 0.035, 16);
    b.tube("ink", x, 0, z, 0.015, 0.015, 1.25, 6);
    b.lit("glow", new THREE.CylinderGeometry(0.13, 0.2, 0.27, 18).translate(x, 1.36, z));
    b.glow(x, 1.35, z, 2.2, 0.45);
    b.pool(x, 0.03, z, 3.2, 0.4);
  },
};
