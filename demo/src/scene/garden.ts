// Draws the land around the house (src/garden.ts), with its trees and the grass below it.
import * as THREE from "three";
import { GARDEN_BLOCKS, type Tree, TREES } from "../garden.ts";
import { HOME_DEPTH, HOME_WIDTH } from "../home.ts";
import { GARDEN } from "../look.ts";
import { Builder, drawn } from "./builder.ts";
import { flatPlane } from "./meshes.ts";

// The grass is a little below the floor of the house.
const GRASS = -0.13;
const GRASS_M = 256;
const PATCH_M = 32;
const PATCH_PIXELS = 512;

export function gardenModel(): THREE.Group {
  const b = new Builder();
  for (const { x0, y0, x1, y1, z0, z1, tint } of GARDEN_BLOCKS) b.slab(GARDEN[tint], x0, z0, y0, x1 - x0, z1 - z0, y1 - y0);
  TREES.forEach((tree) => addTree(b, tree));
  const garden = b.build();
  const grass = new THREE.Mesh(flatPlane(GRASS_M, GRASS_M), new THREE.MeshLambertMaterial({ map: grassTexture(b) }));
  grass.position.set(HOME_WIDTH / 2, 0, HOME_DEPTH / 2);
  grass.receiveShadow = true;
  garden.add(grass);
  garden.position.y = GRASS;
  return garden;
}

// Balls of leaves, the lighter ones on top: where each one is, its radius, and its colour.
const LEAVES = [
  [0, 1.6, 0, 0.72, "leafLight"], [0.45, 1.35, 0.18, 0.52, "leaf"], [-0.42, 1.35, 0.22, 0.54, "leaf"], [0.07, 1.35, 0.45, 0.54, "leafLight"],
  [-0.09, 1.4, -0.45, 0.5, "leaf"], [0.13, 2.05, 0.05, 0.5, "leafTop"], [-0.23, 1.85, 0.27, 0.4, "leafTop"],
] as const;

function addTree(b: Builder, [x, z, size]: Tree): void {
  b.shape(GARDEN.trunk, new THREE.CylinderGeometry(0.09 * size, 0.15 * size, 1.1 * size, 7).translate(x, 0.55 * size, z));
  for (const [dx, y, dz, radius, tint] of LEAVES) {
    b.shape(GARDEN[tint], new THREE.SphereGeometry(radius * size, 8, 6).translate(x + dx * size, y * size, z + dz * size));
  }
}

// Blades of grass in three greens, and here and there a small flower.
function grassTexture(b: Builder): THREE.Texture {
  const texture = drawn(PATCH_PIXELS, PATCH_PIXELS, (g, w, h) => {
    const dot = (colour: string, wide: number, high: number) => {
      g.fillStyle = colour;
      g.fillRect(Math.floor(b.random(0, w)), Math.floor(b.random(0, h)), wide, high);
    };
    g.fillStyle = GARDEN.grass;
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 9000; i++) dot(i % 2 ? GARDEN.grassDark : GARDEN.grassLight, 1 + (i % 2), 1 + (i % 3));
    for (let i = 0; i < 160; i++) dot(i % 2 ? GARDEN.white : GARDEN.pink, 1, 1);
  });
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.repeat.setScalar(GRASS_M / PATCH_M);
  return texture;
}
