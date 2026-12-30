// Builds things out of simple shapes of one colour. Shapes of the same colour join into one mesh, so
// the whole house is about a hundred draws. x goes right, y goes up, and z comes towards the viewer.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { PAINT, type Paint } from "../look.ts";
import { drawnTexture } from "./meshes.ts";

type Draw = (g: CanvasRenderingContext2D, width: number, height: number) => void;
type Facing = "up" | "south" | "east";
type Batch = { colour: string; isLit: boolean; shapes: THREE.BufferGeometry[] };

export class Builder {
  // Lamps shine through a soft round spot of light. These are see-through, so they are kept apart.
  readonly glows = new THREE.Group();
  private readonly pictures: THREE.Mesh[] = [];
  private readonly batches = new Map<string, Batch>();
  private readonly glowTexture = roundGlow();
  private place = new THREE.Matrix4();
  private seed = 11;

  // The same numbers in the same order at each start, so the house never changes.
  random(from = 0, to = 1): number {
    this.seed = (this.seed * 16807) % 2147483647;
    return from + (this.seed / 2147483647) * (to - from);
  }

  pick<T>(list: readonly T[]): T {
    return list[Math.floor(this.random() * list.length)]!;
  }

  // All that `build` makes stands at this place, turned by `turn` radians.
  at(x: number, z: number, turn: number, build: () => void): void {
    const before = this.place;
    this.place = before.clone().multiply(new THREE.Matrix4().makeRotationY(turn).setPosition(x, 0, z));
    build();
    this.place = before;
  }

  shape(colour: string, shape: THREE.BufferGeometry, isLit = false): void {
    const key = `${colour} ${isLit}`;
    if (!this.batches.has(key)) this.batches.set(key, { colour, isLit, shapes: [] });
    const plain = shape.index ? shape.toNonIndexed() : shape;
    plain.deleteAttribute("uv");
    this.batches.get(key)!.shapes.push(plain.applyMatrix4(this.place));
  }

  // A box from its low corner, in any colour. The walls use it, because each room has its own colour.
  slab(colour: string, x: number, y: number, z: number, w: number, h: number, d: number): void {
    this.shape(colour, new THREE.BoxGeometry(w, h, d).translate(x + w / 2, y + h / 2, z + d / 2));
  }

  box(paint: Paint, x: number, y: number, z: number, w: number, h: number, d: number): void {
    this.slab(PAINT[paint], x, y, z, w, h, d);
  }

  // A box with round edges.
  soft(paint: Paint, x: number, y: number, z: number, w: number, h: number, d: number, radius = 0.04): void {
    const round = Math.min(radius, w * 0.4, h * 0.4, d * 0.4);
    this.shape(PAINT[paint], new RoundedBoxGeometry(w, h, d, 1, round).translate(x + w / 2, y + h / 2, z + d / 2));
  }

  tube(paint: Paint, x: number, y: number, z: number, top: number, bottom: number, h: number, sides = 14): void {
    this.shape(PAINT[paint], new THREE.CylinderGeometry(top, bottom, h, sides).translate(x, y + h / 2, z));
  }

  // A disc that stands up and looks south, such as a clock or the door of a washer.
  dial(paint: Paint, x: number, y: number, z: number, radius: number, thick: number): void {
    this.shape(PAINT[paint], new THREE.CylinderGeometry(radius, radius, thick, 22).rotateX(Math.PI / 2).translate(x, y, z + thick / 2));
  }

  hoop(paint: Paint, x: number, y: number, z: number, radius: number): void {
    this.shape(PAINT[paint], new THREE.TorusGeometry(radius, 0.012, 5, 18).rotateX(Math.PI / 2).translate(x, y, z));
  }

  ball(paint: Paint, x: number, y: number, z: number, radius: number): void {
    const [across, down] = radius < 0.1 ? [8, 6] : [12, 9];
    this.shape(PAINT[paint], new THREE.SphereGeometry(radius, across, down).translate(x, y, z));
  }

  // A thing that gives its own light: it has no shadow side.
  lit(paint: Paint, shape: THREE.BufferGeometry): void {
    this.shape(PAINT[paint], shape, true);
  }

  // A flat picture. x, y, and z are its low left corner. One that looks up has its top in the north.
  picture(texture: THREE.Texture, facing: Facing, x: number, y: number, z: number, w: number, h: number, isLit = false): void {
    const plane = new THREE.PlaneGeometry(w, h);
    if (facing === "up") plane.rotateX(-Math.PI / 2).translate(x + w / 2, y, z + h / 2);
    else if (facing === "south") plane.translate(x + w / 2, y + h / 2, z);
    else plane.rotateY(Math.PI / 2).translate(x, y + h / 2, z + w / 2);
    const material = isLit ? new THREE.MeshBasicMaterial({ map: texture }) : new THREE.MeshLambertMaterial({ map: texture });
    const mesh = new THREE.Mesh(plane.applyMatrix4(this.place), material);
    mesh.receiveShadow = !isLit;
    this.pictures.push(mesh);
  }

  glow(x: number, y: number, z: number, size: number, opacity: number): void {
    const look = { map: this.glowTexture, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending };
    this.addGlow(new THREE.Sprite(new THREE.SpriteMaterial(look)), x, y, z, size);
  }

  // The light of a lamp on the floor or on a table.
  pool(x: number, y: number, z: number, size: number, opacity: number): void {
    const look = { map: this.glowTexture, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending };
    this.addGlow(new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial(look)), x, y, z, size);
  }

  private addGlow(light: THREE.Object3D, x: number, y: number, z: number, size: number): void {
    light.position.set(x, y, z).applyMatrix4(this.place);
    light.scale.setScalar(size);
    this.glows.add(light);
  }

  // Joins all shapes and pictures into one group. `finish` can change each material.
  build(finish: (material: THREE.Material) => THREE.Material = (material) => material): THREE.Group {
    const group = new THREE.Group();
    for (const { colour, isLit, shapes } of this.batches.values()) {
      const material = isLit ? new THREE.MeshBasicMaterial({ color: colour }) : new THREE.MeshLambertMaterial({ color: colour });
      const mesh = new THREE.Mesh(mergeGeometries(shapes), finish(material));
      mesh.castShadow = mesh.receiveShadow = !isLit;
      group.add(mesh);
    }
    for (const picture of this.pictures) {
      picture.material = finish(picture.material as THREE.Material);
      group.add(picture);
    }
    return group;
  }
}

// A picture that is drawn with a few lines of code, with hard pixels.
export function drawn(width: number, height: number, draw: Draw): THREE.Texture {
  const [w, h] = [Math.round(width), Math.round(height)];
  const texture = drawnTexture(w, h, (g) => draw(g, w, h));
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = texture.minFilter = THREE.NearestFilter;
  texture.generateMipmaps = false;
  return texture;
}

const roundGlow = (): THREE.Texture =>
  drawnTexture(64, 64, (g) => {
    const light = g.createRadialGradient(32, 32, 2, 32, 32, 32);
    light.addColorStop(0, "rgba(255,222,150,1)");
    light.addColorStop(0.4, "rgba(255,205,120,.35)");
    light.addColorStop(1, "rgba(255,200,110,0)");
    g.fillStyle = light;
    g.fillRect(0, 0, 64, 64);
  });
