// Small helpers to make shapes and colours for Three.js, the 3D drawing library. In the scene,
// x is x of the home, z is y of the home, and y is the height above the floor.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { COLUMNS, ROWS } from "../grid.ts";
import { HOME_DEPTH, HOME_WIDTH } from "../home.ts";
import { INK, UNSEEN } from "../look.ts";

// What a car has seen, one pixel for each square of the floor.
export const seenPixels = new Uint8Array(COLUMNS * ROWS * 4);
const seenTexture = new THREE.DataTexture(seenPixels, COLUMNS, ROWS);
seenTexture.magFilter = THREE.LinearFilter;

// The numbers that all dark parts share. darkness goes from 0, all is lit, to 1.
export const dark = {
  seenMap: { value: seenTexture },
  darkness: { value: 0 },
  darkColour: { value: new THREE.Color(UNSEEN) },
  // The part of a thing in the dark that still shows.
  hint: { value: 0 },
};
export const showSeen = (): void => void (seenTexture.needsUpdate = true);

// Covers a material with a dark colour wherever the scanner has not been, and can leave a hint of the thing.
// The scanner sees the near side of a wall, so a place counts as seen when a square next to it is.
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
uniform float hint;
float seenAt(float x, float y) { return texture2D(seenMap, (onFloor + vec2(x, y)) / vec2(${HOME_WIDTH.toFixed(2)}, ${HOME_DEPTH.toFixed(2)})).r; }
void main() {`)
      .replace("#include <opaque_fragment>", `float seen = max(seenAt(0., 0.), max(max(seenAt(.25, 0.), seenAt(-.25, 0.)), max(seenAt(0., .25), seenAt(0., -.25))));
outgoingLight = mix(outgoingLight, darkColour + outgoingLight * hint, darkness * (1. - smoothstep(.2, .8, seen)));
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

// A soft dark patch below a thing that moves. The sun draws its shadows only once, for the house.
export function shadowPatch(w: number, d: number): THREE.Mesh {
  const map = drawnTexture(128, 128, (g) => {
    g.filter = "blur(11px)";
    g.fillStyle = "#fff";
    g.beginPath();
    g.roundRect(24, 24, 80, 80, 14);
    g.fill();
  });
  const material = new THREE.MeshBasicMaterial({ map, color: INK, transparent: true, opacity: 0.45, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 });
  const patch = new THREE.Mesh(flatPlane(w, d), material);
  patch.position.y = 0.03;
  patch.renderOrder = 2;
  return patch;
}

// The dark outlines come from a second drawing of the scene. Things on this layer are not in it, so
// light, dust, and marks on the floor get no outline.
export const NO_OUTLINE = 1;
export function withNoOutline<T extends THREE.Object3D>(object: T): T {
  object.traverse((part) => part.layers.set(NO_OUTLINE));
  return object;
}

// Where furniture or a wall is in front of a car or the dog, its shape shows through in one flat colour,
// while the returned material is visible.
export function showThrough(model: THREE.Object3D, colour: string): THREE.Material {
  const flat = new THREE.MeshBasicMaterial({ color: colour, depthFunc: THREE.GreaterDepth, depthWrite: false });
  const parts: THREE.Mesh[] = [];
  model.traverse((part) => void (part instanceof THREE.Mesh && !part.material.transparent && parts.push(part)));
  for (const part of parts) {
    // First the flat shape, and then the thing itself, which covers the part that is in plain view.
    part.renderOrder = 2;
    const behind = withNoOutline(new THREE.Mesh(part.geometry, flat));
    behind.renderOrder = 1;
    part.add(behind);
  }
  return flat;
}
