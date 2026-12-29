// Everything that is drawn in 3D. It draws one Picture (src/picture.ts) for each frame, small, and
// the page shows it in large pixels.
import * as THREE from "three";
import { HOME_DEPTH, HOME_WIDTH, type Point } from "../home.ts";
import { BACK, CLAUDE_COLOUR, PIXEL_ROWS, PLAYER_COLOUR, SCAN, SKY_LIGHT, SUN, UNSEEN } from "../look.ts";
import { easing } from "../motion.ts";
import type { CarNow, Picture } from "../picture.ts";
import { CarModel } from "./car.ts";
import { type CheerSide, cheerSideOf, cheerSpot, STAGE, ViewCamera } from "./camera.ts";
import { DogModel } from "./cavalier.ts";
import { Confetti, DogRing, Dust, GoalMark, LookRing, Track } from "./effects.ts";
import { gardenModel } from "./garden.ts";
import { houseModel } from "./house.ts";
import { dark, flatPlane, seenPixels, showSeen } from "./meshes.ts";
import { ScanModel } from "./scan.ts";

const CAR_SIZE = 0.66;
const DOG_SIZE = 1.16;
const DUST_FROM_MPS = 1.2;
const LIGHT_UP_RATE = 3;

export class World {
  readonly view = new ViewCamera();
  private width = 0;
  private height = 0;
  private pixel = 0;
  private readonly canvas: HTMLCanvasElement;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene = new THREE.Scene();
  private readonly sun = new THREE.DirectionalLight("#ffffff", SUN * Math.PI);
  private readonly stageFloor = new THREE.Mesh(flatPlane(400, 400), new THREE.ShadowMaterial({ opacity: 0.2 }));
  private readonly house = houseModel();
  private readonly garden = gardenModel();
  private readonly scan = new ScanModel();
  private readonly dog = new DogModel();
  private readonly player = new CarModel(PLAYER_COLOUR);
  private readonly claude = new CarModel(CLAUDE_COLOUR);
  private readonly playerTrack = new Track(PLAYER_COLOUR);
  private readonly claudeTrack = new Track(CLAUDE_COLOUR);
  private readonly dust = new Dust();
  private readonly confetti = new Confetti();
  private readonly lookRing = new LookRing();
  private readonly dogRing = new DogRing();
  private readonly goalMark = new GoalMark();
  private now = 0;
  private lastShot: Picture["shot"]["kind"] | undefined;
  private cheerSide: CheerSide | undefined;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.setPixelRatio(1);
    this.scene.background = new THREE.Color(BACK);
    this.addLight();
    this.stageFloor.receiveShadow = true;
    this.scene.add(
      this.house, this.garden, this.scan.group, this.stageFloor, this.player.group, this.claude.group, this.dog.group,
      this.playerTrack.mesh, this.claudeTrack.mesh, this.dust.mesh, this.confetti.mesh,
      this.lookRing.mesh, this.dogRing.mesh, this.goalMark.group,
    );
  }

  private addLight(): void {
    const { sun } = this;
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.bias = -0.0006;
    sun.shadow.normalBias = 0.02;
    sun.shadow.radius = 4;
    Object.assign(sun.shadow.camera, { left: -21, right: 21, top: 18, bottom: -18, near: 1, far: 60 });
    this.scene.add(new THREE.HemisphereLight("#ffffff", "#ffffff", SKY_LIGHT * Math.PI), sun, sun.target);
  }

  // Fits the picture to the page. The whole home is small, so it gets smaller pixels, most of all on a phone.
  private fit(isFar: boolean): void {
    const { clientWidth: width, clientHeight: height } = this.canvas;
    const part = !isFar ? 1 : width < height ? 0.6 : 0.8;
    const pixel = Math.max(2, Math.round((height / PIXEL_ROWS) * part));
    if (width === this.width && height === this.height && pixel === this.pixel) return;
    [this.width, this.height, this.pixel] = [width, height, pixel];
    this.renderer.setSize(Math.ceil(width / pixel), Math.ceil(height / pixel), false);
    this.view.resize(width, height);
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
    const isStage = shot.kind === "stage";
    const isFar = shot.kind === "whole home";
    this.fit(isFar);
    this.house.visible = this.garden.visible = style !== "scan" && !isStage;
    this.scan.group.visible = style === "scan";
    this.stageFloor.visible = isStage;
    (this.scene.background as THREE.Color).set(style === "scan" ? SCAN.back : BACK);
    this.light(isStage ? STAGE : [HOME_WIDTH / 2, HOME_DEPTH / 2]);
    this.darken(picture, dt);
    if (style === "scan" && player) this.scan.draw(picture.hits ?? [], player.at, isStill ? 0 : this.now);

    this.place(this.player, this.playerTrack, player, dt, isFar);
    this.place(this.claude, this.claudeTrack, claude, dt, isFar);
    if (shot.kind !== "cheer") this.cheerSide = undefined;
    else this.cheerSide ??= cheerSideOf(shot.dog, shot.winner);
    this.placeDog(picture, isStage ? 1.4 : isFar ? 2.6 : 1, isStill);
    this.goalMark.draw(picture.goal, isStill ? 0 : this.now);
    const isFast = shot.kind === "follow" && this.player.speed > DUST_FROM_MPS;
    if (player && isFast && !isStill && style !== "scan") this.dust.from(player.at, player.heading, dt);
    this.dust.step(dt);
    this.confetti.step(dt);
    this.lookRing.draw(claude?.at, claude?.looking);
    this.moveCamera(picture, dt, isStill);
    this.renderer.render(this.scene, this.view.camera);
  }

  private place(model: CarModel, track: Track, car: CarNow | undefined, dt: number, isFar: boolean): void {
    model.group.visible = car !== undefined;
    track.draw(car === undefined ? [] : [...car.trail, car.at], isFar ? 2.4 : 1);
    if (car === undefined) return;
    model.group.scale.setScalar(CAR_SIZE * (isFar ? 2 : 1));
    model.pose(car.at, car.heading, dt, this.now);
  }

  private placeDog({ dog }: Picture, size: number, isStill: boolean): void {
    this.dog.group.visible = dog !== undefined;
    this.dogRing.draw(dog?.mood === "is happy" ? dog.at : undefined, this.now);
    if (dog === undefined) return;
    const hop = { sits: 0, walks: 0.07, "is happy": 0.07 }[dog.mood];
    const { group } = this.dog;
    group.position.set(dog.at[0], isStill ? 0 : Math.abs(Math.sin(this.now * (dog.mood === "walks" ? 11 : 5.9))) * hop, dog.at[1]);
    // In the close-up he looks at the camera, or some spots show only the back of his head.
    const [x, y] = this.cheerSide ? cheerSpot(dog.at, this.cheerSide, 1.5) : dog.towards;
    group.rotation.y = -Math.atan2(y - dog.at[1], x - dog.at[0]);
    group.scale.setScalar(DOG_SIZE * size);
    this.dog.wag(isStill ? 0 : this.now);
  }

  private light([x, y]: Point): void {
    this.sun.position.set(x + 6.5, 17, y + 7.5);
    this.sun.target.position.set(x, 0, y);
  }

  private darken({ style, seen }: Picture, dt: number): void {
    dark.darkness.value = style === "home" ? 0 : 1;
    if (style === "home" || seen === undefined) return;
    dark.darkColour.value.set(style === "scan" ? SCAN.back : UNSEEN);
    // New squares light up softly. When the search begins again, the old ones go dark at once.
    const step = Math.max(1, Math.round(255 * easing(dt, LIGHT_UP_RATE)));
    for (let cell = 0; cell < seen.length; cell++) {
      seenPixels[cell * 4] = seen[cell] ? Math.min(255, seenPixels[cell * 4]! + step) : 0;
    }
    showSeen();
  }

  private moveCamera({ shot }: Picture, dt: number, isStill: boolean): void {
    const isNew = this.lastShot === undefined;
    const ease = isStill || isNew ? 1 : easing(dt, shot.kind === "follow" && !shot.isFlyingIn ? 7 : 2.5);
    switch (shot.kind) {
      case "stage":
        this.view.stage(shot.area);
        break;
      case "follow":
        this.view.follow(shot.at, shot.area, ease);
        break;
      case "whole home":
        this.view.wholeHome(shot.area, ease);
        break;
      case "cheer":
        this.view.around(shot.dog, this.cheerSide!, shot.seconds, ease, shot.area);
    }
    this.lastShot = shot.kind;
  }
}
