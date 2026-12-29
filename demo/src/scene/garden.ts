// Draws the land around the house (src/garden.ts), and the grass below it.
import * as THREE from "three";
import { GARDEN_BLOCKS } from "../garden.ts";
import { HOME_DEPTH, HOME_WIDTH } from "../home.ts";
import { GARDEN } from "../look.ts";
import { Batches, drawnTexture, flatPlane, paint, sharpBox } from "./meshes.ts";

// The grass is a little below the floor of the house.
const GRASS = -0.13;
const GRASS_M = 256;
const PATCH_M = 32;
const PATCH_PIXELS = 256;

export function gardenModel(): THREE.Group {
  const garden = new THREE.Group();
  const batches = new Batches();
  for (const { x0, y0, x1, y1, z0, z1, tint } of GARDEN_BLOCKS) batches.add(GARDEN[tint], sharpBox(x0, z0, y0, x1, z1, y1));
  // Claude's search leaves the rooms that it has not seen dark, but never the garden.
  batches.addTo(garden, (material) => material);
  const material = paint("#ffffff");
  material.map = grassTexture();
  const grass = new THREE.Mesh(flatPlane(GRASS_M, GRASS_M), material);
  grass.position.set(HOME_WIDTH / 2, 0, HOME_DEPTH / 2);
  grass.receiveShadow = true;
  garden.add(grass);
  garden.position.y = GRASS;
  return garden;
}

// Lighter and darker spots, and small tufts. The places come from a fixed row of numbers.
function grassTexture(): THREE.Texture {
  const spot = (i: number, step: number): number => Math.floor((i * step) % 1 * PATCH_PIXELS);
  const texture = drawnTexture(PATCH_PIXELS, PATCH_PIXELS, (g) => {
    g.fillStyle = GARDEN.grass;
    g.fillRect(0, 0, PATCH_PIXELS, PATCH_PIXELS);
    for (let i = 1; i < 150; i++) {
      const [x, y, width] = [spot(i, 0.7548777), spot(i, 0.5698403), 6 + (i * 5) % 14];
      g.fillStyle = i % 2 ? GARDEN.grassDark : GARDEN.grassLight;
      g.fillRect(x, y, width, 4);
      g.fillRect(x + 3, y - 3, width - 5, 10);
    }
    g.fillStyle = GARDEN.tuft;
    for (let i = 1; i < 420; i++) for (const dx of [0, 2]) g.fillRect(spot(i, 0.6180340) + dx, spot(i, 0.4142136), 1, 2);
  });
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.NearestFilter;
  texture.anisotropy = 8;
  texture.repeat.setScalar(GRASS_M / PATCH_M);
  return texture;
}
