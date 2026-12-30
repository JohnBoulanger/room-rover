// The small things that make the rooms look lived in: books, plates, plants, and pictures.
import * as THREE from "three";
import { PAINT, type Paint } from "../look.ts";
import { type Builder, drawn } from "./builder.ts";

const BOOKS: readonly Paint[] = ["teal", "blue", "rose", "cream", "plum", "green", "peach", "slate", "glass"];
const LEAVES: readonly Paint[] = ["leaf", "leafMid", "leafLight"];
const ART_PIXELS_PER_M = 44;

// A row of books from left to right. Here and there one is missing.
export function books(b: Builder, x: number, y: number, z: number, width: number, depth: number, tallest = 0.28): void {
  for (let at = x; at < x + width - 0.03; ) {
    if (b.random() < 0.1) {
      at += 0.06;
      continue;
    }
    const thick = b.random(0.035, 0.07);
    const tall = tallest * b.random(0.68, 0.98);
    b.box(b.pick(BOOKS), at, y, z, thick - 0.004, tall, depth);
    if (b.random() < 0.4) b.box("cream", at, y + tall * 0.65, z + depth, thick - 0.004, 0.02, 0.004);
    at += thick;
  }
}

export function vase(b: Builder, x: number, y: number, z: number, pot: Paint, flower: Paint): void {
  b.tube(pot, x, y, z, 0.05, 0.07, 0.17, 12);
  for (let i = 0; i < 9; i++) {
    const paint = i % 3 === 2 ? b.pick(LEAVES) : flower;
    b.ball(paint, x + b.random(-0.12, 0.12), y + b.random(0.22, 0.36), z + b.random(-0.12, 0.12), b.random(0.04, 0.065));
  }
}

export function mug(b: Builder, x: number, y: number, z: number, paint: Paint): void {
  b.tube(paint, x, y, z, 0.04, 0.036, 0.09, 10);
  b.tube("hair", x, y + 0.088, z, 0.032, 0.032, 0.004, 8);
}

export function plate(b: Builder, x: number, y: number, z: number): void {
  b.tube("white", x, y, z, 0.14, 0.1, 0.018, 18);
  b.tube("glass", x, y + 0.016, z, 0.09, 0.09, 0.006, 16);
  for (const side of [-0.2, 0.18]) b.box("steelDark", x + side, y, z - 0.07, 0.018, 0.008, 0.15);
}

export function candle(b: Builder, x: number, y: number, z: number): void {
  b.tube("brass", x, y, z, 0.05, 0.05, 0.02, 10);
  b.tube("white", x, y + 0.02, z, 0.018, 0.018, 0.18, 6);
  b.lit("flame", new THREE.SphereGeometry(0.025, 8, 6).translate(x, y + 0.23, z));
  b.glow(x, y + 0.24, z, 0.5, 0.5);
}

export function cushion(b: Builder, paint: Paint, x: number, y: number, z: number, turn: number): void {
  b.at(x, z, turn, () => b.soft(paint, -0.19, y, -0.06, 0.38, 0.34, 0.13, 0.06));
}

export function drops(b: Builder, paints: readonly Paint[], x: number, y: number, z: number, radius: number): void {
  paints.forEach((paint, i) => b.ball(paint, x + Math.cos(i * 2.4) * radius, y, z + Math.sin(i * 2.4) * radius, 0.05));
}

// Three kinds of plants: wide leaves, a small tree, and grass.
export function plant(b: Builder, x: number, z: number, kind: number, pot: Paint): void {
  b.tube(pot, x, 0, z, 0.17, 0.12, 0.3);
  b.tube(pot, x, 0.26, z, 0.19, 0.19, 0.06);
  b.tube("earth", x, 0.3, z, 0.16, 0.16, 0.03);
  const leaf = (i: number, shape: THREE.BufferGeometry) => b.shape(PAINT[LEAVES[i % 3]!], shape);
  if (kind % 3 === 0) {
    for (let i = 0; i < 13; i++) {
      const long = b.random(0.42, 0.72);
      const wide = new THREE.SphereGeometry(1, 8, 6).scale(0.075, 0.02, long / 2).translate(0, 0, long / 2);
      leaf(i, wide.rotateX(b.random(-1.3, -0.55)).rotateY(i * 2.4).translate(x, 0.36 + i * 0.03, z));
    }
  } else if (kind % 3 === 1) {
    b.tube("woodDark", x, 0.3, z, 0.02, 0.03, 0.55, 6);
    for (let i = 0; i < 15; i++) {
      b.ball(LEAVES[i % 3]!, x + b.random(-0.21, 0.21), b.random(0.68, 1.23), z + b.random(-0.21, 0.21), b.random(0.09, 0.17));
    }
  } else {
    for (let i = 0; i < 9; i++) {
      const tall = b.random(0.45, 0.9);
      const blade = new THREE.ConeGeometry(0.05, tall, 5).rotateZ(b.random(-0.25, 0.25)).rotateX(b.random(-0.25, 0.25));
      leaf(i, blade.translate(x + b.random(-0.08, 0.08), 0.32 + tall / 2, z + b.random(-0.08, 0.08)));
    }
  }
}

type Art = (g: CanvasRenderingContext2D, w: number, h: number) => void;
const fill = (g: CanvasRenderingContext2D, paint: Paint, x: number, y: number, w: number, h: number): void => {
  g.fillStyle = PAINT[paint];
  g.fillRect(x, y, w, h);
};
const circle = (g: CanvasRenderingContext2D, paint: Paint, x: number, y: number, radius: number): void => {
  g.fillStyle = PAINT[paint];
  g.beginPath();
  g.arc(x, y, radius, 0, 7);
  g.fill();
};

export const ART: Record<"mountains" | "dog" | "shapes" | "sunset", Art> = {
  mountains: (g, w, h) => {
    fill(g, "glass", 0, 0, w, h);
    for (let x = 0; x < w; x++) fill(g, "steelDark", x, h * 0.35 + Math.abs(((x * 1.3) % 18) - 9) * 1.1, 1, h);
    fill(g, "green", 0, h * 0.68, w, h);
    for (let x = 0; x < w; x += 4) fill(g, "leaf", x, h * 0.6 + (x % 3), 3, h * 0.2);
  },
  dog: (g, w, h) => {
    fill(g, "cream", 0, 0, w, h);
    fill(g, "woodDark", w * 0.2, h * 0.2, w * 0.6, h * 0.5);
    fill(g, "white", w * 0.38, h * 0.2, w * 0.24, h * 0.65);
    for (const [x, y, wide] of [[0.33, 0.42, 2], [0.61, 0.42, 2], [0.46, 0.6, 3]] as const) fill(g, "hair", w * x, h * y, wide, 2);
  },
  shapes: (g, w, h) => {
    fill(g, "cream", 0, 0, w, h);
    circle(g, "teal", w * 0.4, h * 0.45, h * 0.28);
    fill(g, "peach", w * 0.45, h * 0.4, w * 0.35, h * 0.4);
    fill(g, "slate", w * 0.15, h * 0.75, w * 0.7, 2);
  },
  sunset: (g, w, h) => {
    fill(g, "slate", 0, 0, w, h);
    circle(g, "peach", w * 0.5, h * 0.6, h * 0.25);
    fill(g, "plum", 0, h * 0.6, w, h);
    for (let y = h * 0.65; y < h; y += 3) fill(g, "rose", w * 0.3, y, w * 0.4, 1);
  },
};

// A picture in a wooden frame, on a wall that looks south.
export function framed(b: Builder, art: Art, x: number, y: number, z: number, w: number, h: number): void {
  b.box("woodDark", x - 0.035, y - 0.035, z, w + 0.07, h + 0.07, 0.035);
  b.picture(drawn(w * ART_PIXELS_PER_M, h * ART_PIXELS_PER_M, art), "south", x, y, z + 0.04, w, h);
}
