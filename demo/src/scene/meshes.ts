// Small helpers to make shapes and colours for Three.js, the 3D drawing library. In the scene,
// x is x of the home, z is y of the home, and y is the height above the floor.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { COLUMNS, ROWS } from "../grid.ts";
import { HOME_DEPTH, HOME_WIDTH } from "../home.ts";
import { UNSEEN } from "../look.ts";

// What a car has seen, one pixel for each square of the floor.
export const seenPixels = new Uint8Array(COLUMNS * ROWS * 4);
const seenTexture = new THREE.DataTexture(seenPixels, COLUMNS, ROWS);
seenTexture.magFilter = THREE.LinearFilter;

// The numbers that all dark parts share. darkness goes from 0, all is lit, to 1.
export const dark = {
  seenMap: { value: seenTexture },
  darkness: { value: 0 },
  darkColour: { value: new THREE.Color(UNSEEN) },
};
export const showSeen = (): void => void (seenTexture.needsUpdate = true);

// Paints a material in one flat dark colour wherever the scanner has not been. The scanner sees the
// near side of a wall, so a place counts as seen when a square next to it is.
export function darkWhereUnseen<T extends THREE.Material>(material: T): T {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, dark);
    shader.vertexShader = shader.vertexShader
      .replace("void main() {", "varying vec2 onFloor;\nvoid main() {")
      .replace("#include <project_vertex>", "#include <project_vertex>\nonFloor = (modelMatrix * vec4(transformed, 1.0)).xz;");
    shader.fragmentShader = shader.fragmentShader
      .replace("void main() {", `varying vec2 onFloor;
uniform sampler2D seenMap;
uniform float darkness;
uniform vec3 darkColour;
float seenAt(float x, float y) { return texture2D(seenMap, (onFloor + vec2(x, y)) / vec2(${HOME_WIDTH.toFixed(2)}, ${HOME_DEPTH.toFixed(2)})).r; }
void main() {`)
      .replace("#include <opaque_fragment>", `float seen = max(seenAt(0., 0.), max(max(seenAt(.25, 0.), seenAt(-.25, 0.)), max(seenAt(0., .25), seenAt(0., -.25))));
outgoingLight = mix(outgoingLight, darkColour, darkness * (1. - smoothstep(.2, .8, seen)));
#include <opaque_fragment>`);
  };
  return material;
}

export const paint = (colour: string, roughness = 0.85, vertexColors = false): THREE.MeshStandardMaterial =>
  new THREE.MeshStandardMaterial({ color: colour, roughness, vertexColors });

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

// Joins shapes of one colour into one mesh, so the whole home is only a few draw calls.
export class Batches {
  private readonly shapes = new Map<string, THREE.BufferGeometry[]>();

  add(colour: string, shape: THREE.BufferGeometry): void {
    const flat = shape.index === null ? shape : shape.toNonIndexed();
    const list = this.shapes.get(colour);
    if (list === undefined) this.shapes.set(colour, [flat]);
    else list.push(flat);
  }

  addTo(parent: THREE.Object3D, finish: (material: THREE.Material) => THREE.Material = darkWhereUnseen): void {
    for (const [colour, shapes] of this.shapes) {
      const mesh = new THREE.Mesh(mergeGeometries(shapes), finish(paint(colour, colour === "#ffffff" ? 0.5 : 0.85)));
      mesh.castShadow = mesh.receiveShadow = true;
      parent.add(mesh);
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
