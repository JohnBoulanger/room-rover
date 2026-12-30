// Everything that is drawn in 3D. It draws one Picture (src/picture.ts) for each frame, small and with
// dark outlines, and the page shows it in large pixels.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RenderPixelatedPass } from "three/addons/postprocessing/RenderPixelatedPass.js";
import { CELLS, centreOf, COLUMNS, ROWS } from "../grid.ts";
import { HOME_DEPTH, HOME_WIDTH, type Point, roomAt } from "../home.ts";
import { CLAUDE_COLOUR, EDGES, PLAYER_COLOUR, SCAN, SKY, SKY_LIGHT, SUN, UNSEEN } from "../look.ts";
import { easing } from "../motion.ts";
import type { CarNow, Picture } from "../picture.ts";
import { ViewCamera } from "./camera.ts";
import { CarModel } from "./car.ts";
import { DogModel } from "./cavalier.ts";
import { Confetti, DogRing, Dust, GoalMark, LookRing, Stacks, Track, YourRing } from "./effects.ts";
import { gardenModel } from "./garden.ts";
import { houseModel } from "./house.ts";
import { dark, NO_OUTLINE, seenPixels, showSeen, withNoOutline } from "./meshes.ts";
import { ScanModel } from "./scan.ts";

const CAR_SIZE = 0.74;
const DOG_SIZE = 1.2;
// From far away, the cars and the dog are drawn larger.
const FAR_SIZE = 2;
const DUST_FROM_MPS = 1.2;
const LIGHT_UP_RATE = 3;

export class World {
  readonly view = new ViewCamera();
  private readonly canvas: HTMLCanvasElement;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly composer: EffectComposer;
  private readonly scene = new THREE.Scene();
  private readonly house: THREE.Group;
  private readonly glows: THREE.Group;
  private readonly garden = gardenModel();
  private readonly scan = new ScanModel();
  private readonly dog = new DogModel();
  private readonly player = new CarModel(PLAYER_COLOUR);
  private readonly claude = new CarModel(CLAUDE_COLOUR);
  private readonly playerTrack = new Track(PLAYER_COLOUR);
  private readonly claudeTrack = new Track(CLAUDE_COLOUR);
  private readonly yourRing = new YourRing();
  private readonly dust = new Dust();
  private readonly confetti = new Confetti();
  private readonly lookRing = new LookRing();
  private readonly dogRing = new DogRing();
  private readonly goalMark = new GoalMark();
  private readonly stacks = new Stacks();
  private readonly shown = new ShownFloor();
  private now = 0;
  private lastShot: Picture["shot"]["kind"] | undefined;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(1);
    this.composer = new EffectComposer(this.renderer);
    this.composer.addPass(new RenderPixelatedPass(1, this.scene, this.view.camera, EDGES));
    this.composer.addPass(new OutputPass());
    // The pass draws the scene twice: in colour, and then in one material, to find the edges.
    this.scene.onBeforeRender = () => {
      if (this.scene.overrideMaterial === null) this.view.camera.layers.enable(NO_OUTLINE);
      else this.view.camera.layers.disable(NO_OUTLINE);
    };
    ({ house: this.house, glows: this.glows } = houseModel());
    this.addLight();
    this.scene.add(
      this.house, withNoOutline(this.glows), this.garden, this.scan.group, this.player.group, this.claude.group, this.dog.group,
      this.playerTrack.mesh, this.claudeTrack.mesh, this.yourRing.mesh, this.dust.mesh, this.confetti.mesh,
      this.lookRing.mesh, this.dogRing.mesh, this.goalMark.group, this.stacks.group,
    );
  }

  // Late sun from the south-west. The house does not move, so its shadows are drawn only once.
  private addLight(): void {
    const sun = new THREE.DirectionalLight(SUN.colour, SUN.strength);
    const [x, z] = [HOME_WIDTH / 2, HOME_DEPTH / 2];
    sun.position.set(x - 34, 42, z + 46);
    sun.target.position.set(x, 0, z);
    sun.castShadow = true;
    sun.shadow.mapSize.set(4096, 4096);
    sun.shadow.bias = -0.0004;
    sun.shadow.normalBias = 0.02;
    Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 22, bottom: -22, near: 1, far: 140 });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.shadowMap.autoUpdate = false;
    this.renderer.shadowMap.needsUpdate = true;
    this.scene.add(new THREE.HemisphereLight(SKY_LIGHT.above, SKY_LIGHT.below, SKY_LIGHT.strength), sun, sun.target);
    this.scene.background = new THREE.Color(SKY);
  }

  private fit(isFar: boolean): void {
    const { clientWidth, clientHeight } = this.canvas.parentElement!;
    const { view, canvas } = this;
    if (!view.fit(clientWidth, clientHeight, isFar)) return;
    this.renderer.setSize(view.columns, view.rows, false);
    this.composer.setSize(view.columns, view.rows);
    [canvas.style.width, canvas.style.height] = [`${view.size.width}px`, `${view.size.height}px`];
  }

  celebrate(at: Point): void {
    this.confetti.burst(at);
  }

  // After a change of view, the next picture does not fly there from the old one.
  cut(): void {
    this.lastShot = undefined;
  }

  draw(picture: Picture, dt: number, isStill: boolean): void {
    this.now += dt;
    const { style, shot, player, claude } = picture;
    const isScan = style === "scan";
    const isFar = shot.kind === "whole home" && !shot.isFromTown;
    this.fit(isFar);
    this.house.visible = this.garden.visible = !isScan;
    // The lamps are off in the dark, or they would show rooms that Claude has not seen.
    this.glows.visible = style === "home";
    this.scan.group.visible = isScan;
    (this.scene.background as THREE.Color).set(isScan ? SCAN.back : SKY);
    this.darken(picture, dt);
    if (isScan && player) this.scan.draw(picture.hits ?? [], player.at, isStill ? 0 : this.now);

    this.place(this.player, this.playerTrack, player, dt, isFar);
    this.place(this.claude, this.claudeTrack, claude, dt, isFar);
    this.yourRing.draw(player?.at, isFar ? FAR_SIZE : 1);
    this.placeDog(picture, isFar ? FAR_SIZE : 1, isStill);
    this.goalMark.draw(picture.goal, isStill ? 0 : this.now);
    this.stacks.draw(picture.stacks, dt, isStill);
    if (player && !isFar && !isScan && !isStill && this.player.speed > DUST_FROM_MPS) this.dust.from(player.at, player.heading, dt);
    this.dust.step(dt);
    this.confetti.step(dt);
    this.lookRing.draw(claude?.at, claude?.looking);
    this.moveCamera(picture, dt, isStill);
    this.composer.render();
  }

  private place(model: CarModel, track: Track, car: CarNow | undefined, dt: number, isFar: boolean): void {
    model.group.visible = car !== undefined;
    track.draw(car === undefined ? [] : [...car.trail, car.at], isFar ? 2.4 : 1);
    if (car === undefined) return;
    model.group.scale.setScalar(CAR_SIZE * (isFar ? FAR_SIZE : 1));
    model.pose(car.at, car.heading, dt, this.now);
  }

  private placeDog({ dog }: Picture, size: number, isStill: boolean): void {
    this.dog.group.visible = dog !== undefined;
    this.dogRing.draw(dog?.mood === "is happy" ? dog.at : undefined, isStill ? 0 : this.now);
    if (dog === undefined) return;
    const { group } = this.dog;
    this.dog.showsThrough = !dog.isHiding;
    const hop = dog.mood === "is happy" && !isStill ? Math.abs(Math.sin(this.now * 5.9)) * 0.07 : 0;
    group.position.set(dog.at[0], (dog.high ?? 0) + hop, dog.at[1]);
    group.rotation.y = -Math.atan2(dog.towards[1] - dog.at[1], dog.towards[0] - dog.at[0]);
    group.scale.setScalar(DOG_SIZE * size);
    this.dog.wag(isStill ? 0 : this.now);
  }

  private darken({ style, seen }: Picture, dt: number): void {
    dark.darkness.value = style === "home" ? 0 : 1;
    dark.hint.value = style === "scan" ? 0 : 0.17;
    if (style === "home" || seen === undefined) return;
    dark.darkColour.value.set(style === "scan" ? SCAN.back : UNSEEN);
    const lit = style === "scan" ? seen : this.shown.from(seen);
    // New squares light up softly. When the search begins again, the old ones go dark at once.
    const step = Math.max(1, Math.round(255 * easing(dt, LIGHT_UP_RATE)));
    for (let cell = 0; cell < CELLS; cell++) seenPixels[cell * 4] = lit[cell] ? Math.min(255, seenPixels[cell * 4]! + step) : 0;
    showSeen();
  }

  private moveCamera({ shot }: Picture, dt: number, isStill: boolean): void {
    const isAtOnce = isStill || this.lastShot === undefined;
    this.view.moveTo(shot, isAtOnce ? 1 : easing(dt, shot.kind === "near" && shot.isCar ? 7 : 2.5));
    this.lastShot = shot.kind;
    const { x, y } = this.view.settle();
    this.canvas.style.transform = `translate(${x}px, ${y}px)`;
  }
}

const REACH = 6;
// The squares around a square, up to 1.5 m away.
const AROUND = Array.from({ length: (2 * REACH + 1) ** 2 }, (_, i) => [(i % (2 * REACH + 1)) - REACH, Math.floor(i / (2 * REACH + 1)) - REACH] as const)
  .filter(([dx, dy]) => dx * dx + dy * dy <= REACH * REACH);
const ROOM_OF = Array.from({ length: CELLS }, (_, cell) => roomAt(centreOf(cell))?.id);

// The scanner sees the floor, but not the floor below a sofa. Half dark furniture looks wrong, so the
// floor around a seen square is lit too, as far as it is in the same room.
class ShownFloor {
  private readonly lit = new Uint8Array(CELLS);
  private readonly done = new Uint8Array(CELLS);

  from(seen: Uint8Array): Uint8Array {
    if (this.done.some((done, cell) => done === 1 && seen[cell] === 0)) {
      this.lit.fill(0);
      this.done.fill(0);
    }
    for (let cell = 0; cell < CELLS; cell++) if (seen[cell] === 1 && this.done[cell] === 0) this.light(cell);
    return this.lit;
  }

  private light(cell: number): void {
    this.done[cell] = 1;
    const [column, row] = [cell % COLUMNS, Math.floor(cell / COLUMNS)];
    for (const [dx, dy] of AROUND) {
      const [x, y] = [column + dx, row + dy];
      const next = y * COLUMNS + x;
      if (x >= 0 && y >= 0 && x < COLUMNS && y < ROWS && ROOM_OF[next] === ROOM_OF[cell]) this.lit[next] = 1;
    }
  }
}
