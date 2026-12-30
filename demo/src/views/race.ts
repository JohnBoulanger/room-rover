// The race on the page: what Claude says, the map, the two distances, and the end card.
import { drawChart } from "../chart.ts";
import { isAtTheDog, lengthOf, shortestWay } from "../grid.ts";
import { foundDog, placeToShow } from "../found.ts";
import { distance, PLAYER_START, type Point, type RoomId, roomAt } from "../home.ts";
import { besidePanel, byId, howToDrive, isWidePage, metres, showScene, wholePage, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import type { Drive } from "../player.ts";
import { Race } from "../race.ts";
import type { Run } from "../run.ts";
import type { ViewCamera } from "../scene/camera.ts";
import type { View } from "./view.ts";

const NEWS_S = 2;
const MET_AT_M = 0.9;
const HINT_M = 3;
// The camera stays with the dog for this long before the end card shows.
const CHEER_S = 3;
const CHEER_HIGH_M = 5;

const lowerFirst = (text: string): string => text.charAt(0).toLowerCase() + text.slice(1);
export const hiddenWhere = (label: string): string => `He was ${lowerFirst(label)}.`;

export const shortestTo = (dog: Race["dog"]): number =>
  lengthOf(shortestWay(PLAYER_START, (point) => isAtTheDog(point, dog)) ?? []);

// Says the name of a room when you drive into it the first time.
export class RoomNews {
  private readonly visited = new Set<RoomId>([roomAt(PLAYER_START)!.id]);
  private words = "";
  private left = 0;

  tell(words: string): void {
    [this.words, this.left] = [words, NEWS_S];
  }

  step(dt: number, at: Race["dog"]): void {
    this.left -= dt;
    const room = roomAt(at);
    if (room === undefined || this.visited.has(room.id)) return;
    this.visited.add(room.id);
    this.tell(room.name);
  }

  write(): void {
    write("news", this.left > 0 ? this.words : "");
  }
}

export class RaceView implements View {
  private readonly race: Race;
  private readonly news = new RoomNews();
  private readonly isStill: boolean;
  private readonly shortest: number;
  private hasToldGivenUp = false;
  private hasBegun = false;
  private frames = 0;
  // Where the dog jumps to when a car finds him.
  private showPlace: Point | undefined;

  constructor(run: Run, isStill: boolean) {
    this.race = new Race(run);
    this.isStill = isStill;
    this.shortest = shortestTo(run.dog);
  }

  isDriving(): boolean {
    return this.race.phase !== "over";
  }

  private get isCheering(): boolean {
    return this.race.phase === "over" && !this.isStill && this.race.clock < CHEER_S;
  }

  step(dt: number, drive: Drive): void {
    const { race, news } = this;
    race.step(dt, drive);
    if (race.phase !== "race") return;
    news.step(dt, race.player.at);
    if (!race.claude.hasGivenUp || this.hasToldGivenUp) return;
    this.hasToldGivenUp = true;
    news.tell("Claude gave up!");
  }

  write(camera: ViewCamera): void {
    const { race } = this;
    const { phase, player, claude } = race;
    showScene(phase !== "over" ? phase : this.isCheering ? "cheer" : "card");
    write("player-driven", metres(player.driven));
    write("claude-driven", metres(claude.driven));
    write("said", claude.said.at(-1) ?? "");
    this.news.write();
    write("how", player.driven < HINT_M ? howToDrive() : "");
    if (phase === "count") write("count", String(Math.max(1, race.count)));
    if (phase === "race") this.point(camera);
    if (phase === "over") this.writeEnd();
    if (this.frames++ % 3 !== 0) return;
    if (phase === "over") drawChart(byId<HTMLCanvasElement>("end-map"), { claude, player, dog: race.dog });
    else drawChart(byId<HTMLCanvasElement>("map"), { claude, player, seen: claude.seen });
  }

  private writeEnd(): void {
    const { winner, run, player, claude } = this.race;
    const result = winner === "you" ? "You beat Claude!" : "Claude got him";
    write("cheer", result);
    write("result", result);
    write("where", hiddenWhere(run.label));
    write("player-end", metres(player.driven));
    write("claude-end", metres(claude.driven));
    // The way over squares of 0.25 m is a little longer than the best line of a car.
    write("shortest", metres(winner === "you" ? Math.min(this.shortest, player.driven) : this.shortest));
  }

  // The name above Claude's car, or an arrow at the edge of the screen. The dog gets a mark when your
  // car sees him, because a sofa can hide him from you.
  private point(camera: ViewCamera): void {
    const { player, claude, dog, showsTheDog } = this.race;
    const mark = byId("dog-pin");
    mark.hidden = !showsTheDog;
    const [dogX, dogY] = camera.onPage(dog, 0.75);
    mark.style.transform = `translate(${dogX}px, ${dogY}px) translate(-50%, -100%)`;
    const pin = byId("pin");
    pin.style.visibility = distance(player.at, claude.at) < MET_AT_M ? "hidden" : "visible";
    const [top, bottom] = isWidePage() ? [70, 120] : [210, 190];
    const { x, y, arrow } = camera.pin(claude.at, 0.75, player.at, top, bottom);
    pin.style.transform = `translate(${x}px, ${y}px) translate(-50%, -100%)`;
    pin.classList.toggle("is-far", arrow !== undefined);
    const svg = pin.querySelector("svg")!;
    svg.style.display = arrow === undefined ? "none" : "";
    svg.style.transform = `rotate(${arrow ?? 0}rad)`;
  }

  party(): Picture["dog"] {
    const dog = this.race.winner === "you" ? this.picture().dog : undefined;
    return dog?.mood === "is happy" ? dog : undefined;
  }

  picture(): Picture {
    const { race } = this;
    const { player, claude, dog, phase, clock, winner } = race;
    const friend = winner === "claude" ? claude.at : player.at;
    if (phase === "over") this.showPlace ??= placeToShow(dog, [player.at, claude.at]);
    const found = this.showPlace && foundDog(dog, this.showPlace, friend, this.isStill ? 100 : clock);
    return {
      style: "home",
      player,
      claude,
      ...(found ? { dog: found } : race.showsTheDog && { dog: { at: dog, towards: friend, mood: "sits" } }),
      shot: this.shot(),
    };
  }

  private shot(): Picture["shot"] {
    const { player, phase } = this.race;
    if (this.isCheering) return { kind: "near", at: this.showPlace!, high: CHEER_HIGH_M, area: wholePage() };
    if (phase === "over") return { kind: "whole home", area: besidePanel() };
    // The race begins with the whole home, and the camera flies down to your car.
    if (!this.hasBegun) {
      this.hasBegun = true;
      return { kind: "whole home", area: wholePage() };
    }
    return { kind: "near", at: player.at, area: wholePage(), isCar: phase === "race" };
  }
}
