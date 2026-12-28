// Everything that is drawn in 3D: the home, the light, the two cars, the dog, and the effects.
import * as THREE from "three";
import { HOME_DEPTH, HOME_WIDTH, type Point } from "../home.ts";
import { CLAUDE_COLOUR, GROUND_LIGHT, PLAYER_COLOUR, SKY, SUNLIGHT } from "../look.ts";
import { easing } from "../motion.ts";
import { TOP_SPEED_MPS } from "../player.ts";
import type { Race } from "../race.ts";
import { type Area, type CheerSide, cheerSideOf, ViewCamera } from "./camera.ts";
import { CarModel } from "./car.ts";
import { DogModel } from "./cavalier.ts";
import { Confetti, DogRing, Dust, LookRing, Track } from "./effects.ts";
import { addHouse } from "./house.ts";
import { drawnTexture, flatPlane } from "./meshes.ts";

// The camera goes round the dog for this long before the end card shows.
export const CHEER_S = 2.8;

export class World {
  readonly view = new ViewCamera();
  readonly dog = new DogModel();
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene = new THREE.Scene();
  private readonly player = new CarModel(PLAYER_COLOUR);
  private readonly claude = new CarModel(CLAUDE_COLOUR);
  private readonly playerTrack = new Track(PLAYER_COLOUR);
  private readonly claudeTrack = new Track(CLAUDE_COLOUR);
  private readonly dust = new Dust();
  private readonly confetti = new Confetti();
  private readonly lookRing = new LookRing();
  private readonly dogRing = new DogRing();
  private readonly canvas: HTMLCanvasElement;
  private now = 0;
  private cheerSide: CheerSide | undefined;
  width = 0;
  height = 0;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
    this.addSkyAndLight();
    addHouse(this.scene);
    this.scene.add(
      this.player.group, this.claude.group, this.dog.group,
      this.playerTrack.mesh, this.claudeTrack.mesh, this.dust.mesh, this.confetti.mesh,
      this.lookRing.mesh, this.dogRing.mesh,
    );
  }

  private addSkyAndLight(): void {
    this.scene.background = drawnTexture(4, 256, (g) => {
      const fade = g.createLinearGradient(0, 0, 0, 256);
      SKY.forEach((colour, i) => fade.addColorStop(i / (SKY.length - 1), colour));
      g.fillStyle = fade;
      g.fillRect(0, 0, 4, 256);
    });
    this.scene.background.colorSpace = THREE.SRGBColorSpace;
    this.scene.add(new THREE.HemisphereLight("#ffffff", GROUND_LIGHT, 0.7 * Math.PI));
    const sun = new THREE.DirectionalLight(SUNLIGHT, 0.55 * Math.PI);
    sun.position.set(HOME_WIDTH / 2 + 6.5, 17, HOME_DEPTH / 2 + 7.5);
    sun.target.position.set(HOME_WIDTH / 2, 0, HOME_DEPTH / 2);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.bias = -0.0006;
    sun.shadow.normalBias = 0.02;
    sun.shadow.radius = 4;
    Object.assign(sun.shadow.camera, { left: -17, right: 17, top: 13, bottom: -13, near: 1, far: 60 });
    this.scene.add(sun, sun.target);
    const ground = new THREE.Mesh(flatPlane(90, 90), new THREE.ShadowMaterial({ opacity: 0.16, color: "#241942" }));
    ground.position.y = -0.125;
    ground.receiveShadow = true;
    this.scene.add(ground);
  }

  // Fits the picture to the page. True when the size changed.
  fit(): boolean {
    const { clientWidth: width, clientHeight: height } = this.canvas;
    if (width === this.width && height === this.height) return false;
    [this.width, this.height] = [width, height];
    this.renderer.setSize(width, height, false);
    this.view.resize(width, height);
    return true;
  }

  celebrate(at: Point): void {
    this.confetti.burst(at);
  }

  draw(race: Race, dt: number, area: Area, isStill: boolean): void {
    this.now += dt;
    const { player, claude, dog } = race;
    this.player.pose(player.at, player.heading, dt, this.now);
    this.claude.pose(claude.at, claude.heading, dt, this.now);
    this.playerTrack.draw([...player.trail, player.at]);
    const isOver = race.phase === "over";
    this.claudeTrack.draw([...claude.trail, claude.at]);
    this.dog.group.visible = race.showsTheDog;
    const friend = race.winner === "claude" ? claude.at : player.at;
    this.dog.group.position.set(dog[0], isOver && !isStill ? Math.abs(Math.sin(this.now * 5.9)) * 0.16 : 0, dog[1]);
    this.dog.group.rotation.y = -Math.atan2(friend[1] - dog[1], friend[0] - dog[0]);
    this.dog.wag(isStill ? 0 : this.now);
    if (race.phase === "race" && !isStill && Math.abs(this.player.speed) > 1.2) this.dust.from(player.at, player.heading, dt);
    this.dust.step(dt);
    this.confetti.step(dt);
    this.lookRing.draw(claude.at, race.phase === "race" ? claude.looking : undefined);
    this.dogRing.draw(isOver ? dog : undefined, this.now);
    this.moveCamera(race, dt, area, isStill);
    this.renderer.render(this.scene, this.view.camera);
  }

  private moveCamera(race: Race, dt: number, area: Area, isStill: boolean): void {
    const { player, dog, phase } = race;
    const isCheering = phase === "over" && race.clock < CHEER_S && !isStill;
    const rate = phase === "over" ? 2.4 : phase === "count" ? 2.6 : 7;
    const ease = isStill || this.now === dt ? 1 : easing(dt, rate);
    if (phase !== "over") this.cheerSide = undefined;
    if (isCheering) {
      this.cheerSide ??= cheerSideOf(dog, race.winner === "claude" ? race.claude.at : player.at);
      this.view.around(dog, this.cheerSide, race.clock, ease);
    } else if (phase === "ready" || phase === "over") this.view.above(area, ease);
    else this.view.chase(player.at, player.heading + player.turning * 0.09, Math.max(0, player.speed) / TOP_SPEED_MPS, ease, isStill);
  }
}
