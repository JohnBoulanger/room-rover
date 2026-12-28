// Small helpers to make shapes and colours for Three.js, the 3D drawing library. In the scene,
// x is x of the home, z is y of the home, and y is the height above the floor.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

export const paint = (colour: string, roughness = 0.85): THREE.MeshStandardMaterial =>
  new THREE.MeshStandardMaterial({ color: colour, roughness });

// A box with soft edges that stands on the floor.
export function softBox(w: number, h: number, d: number, radius: number): THREE.BufferGeometry {
  const round = Math.min(radius, w * 0.35, h * 0.35, d * 0.35);
  return new RoundedBoxGeometry(w, h, d, round < 0.02 ? 1 : 2, round).translate(0, h / 2, 0);
}

export function sharpBox(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): THREE.BufferGeometry {
  return new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
}

export function cylinder(top: number, bottom: number, height: number, sides = 24): THREE.BufferGeometry {
  return new THREE.CylinderGeometry(top, bottom, height, sides).translate(0, height / 2, 0);
}

// Joins shapes of one colour into one mesh, so the whole home is only about 60 draw calls.
export class Batches {
  private readonly shapes = new Map<string, THREE.BufferGeometry[]>();

  add(colour: string, shape: THREE.BufferGeometry): void {
    const flat = shape.index === null ? shape : shape.toNonIndexed();
    const list = this.shapes.get(colour);
    if (list === undefined) this.shapes.set(colour, [flat]);
    else list.push(flat);
  }

  addTo(scene: THREE.Object3D): void {
    for (const [colour, shapes] of this.shapes) {
      const mesh = new THREE.Mesh(mergeGeometries(shapes), paint(colour, colour === "#ffffff" ? 0.5 : 0.85));
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      scene.add(mesh);
    }
  }
}

export function drawnTexture(width: number, height: number, draw: (g: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(width);
  canvas.height = Math.round(height);
  draw(canvas.getContext("2d")!);
  return new THREE.CanvasTexture(canvas);
}

export const flatPlane = (w: number, d: number): THREE.PlaneGeometry => {
  const plane = new THREE.PlaneGeometry(w, d);
  plane.rotateX(-Math.PI / 2);
  return plane;
};
