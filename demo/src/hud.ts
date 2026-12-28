// The words and buttons on top of the 3D picture. index.html holds them all, and the phase of the
// race decides which ones show (style.css).
import { drawChart } from "./chart.ts";
import { isAtTheDog, lengthOf, shortestWay } from "./grid.ts";
import { distance, PLAYER_START, roomAt } from "./home.ts";
import type { Race } from "./race.ts";
import { type Hides, hasRunsFor } from "./runs.ts";
import { type Area, type ViewCamera } from "./scene/camera.ts";

export const WIDE_PX = 760;
const NEWS_S = 2;
const MET_AT_M = 0.9;
const HIDE_NAMES: Record<Hides, string> = { usual: "Usual spots", anywhere: "Anywhere" };

const byId = <T extends HTMLElement = HTMLElement>(id: string): T => document.getElementById(id) as T;
const metres = (length: number): string => `${length.toFixed(1)} m`;

export class Hud {
  private readonly game = byId("game");
  private readonly said = byId("said");
  private readonly news = byId("news");
  private readonly pin = byId("claude-pin");
  private readonly map = byId<HTMLCanvasElement>("map");
  private readonly endMap = byId<HTMLCanvasElement>("end-map");
  private readonly text = new Map<string, string>();
  private race: Race | undefined;
  private saidCount = 0;
  private room: string | undefined;
  private visited = new Set<string>();
  private newsLeft = 0;
  private toldGivenUp = false;
  private pictures = 0;

  constructor(onStart: () => void, onHides: (hides: Hides) => void) {
    const picture = byId<HTMLTemplateElement & HTMLElement>("car-picture");
    for (const place of document.querySelectorAll(".player-car, .claude-car")) place.prepend(picture.content.cloneNode(true));
    byId("start").addEventListener("click", onStart);
    byId("again").addEventListener("click", onStart);
    for (const group of document.querySelectorAll(".hides")) {
      group.append("He hides");
      for (const hides of ["usual", "anywhere"] as const) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = HIDE_NAMES[hides];
        button.dataset["hides"] = hides;
        button.disabled = !hasRunsFor(hides);
        button.addEventListener("click", () => onHides(hides));
        group.append(button);
      }
    }
  }

  showHides(chosen: Hides): void {
    for (const button of document.querySelectorAll<HTMLElement>("[data-hides]")) {
      button.setAttribute("aria-pressed", String(button.dataset["hides"] === chosen));
    }
  }

  // The part of the page that the view from above can use.
  area(width: number, height: number): Area {
    const card = document.querySelector(`.card[data-show="${this.game.dataset["phase"] === "ready" ? "ready" : "card"}"]`)!;
    const edge = card.getBoundingClientRect();
    if (width >= WIDE_PX) return { left: Math.max(edge.right + 8, width * 0.35), top: 24, right: width - 14, bottom: height - 50 };
    const top = Math.max(edge.bottom, height * 0.4) + 8;
    return { left: 10, top: Math.min(top, height - 200), right: width - 10, bottom: height - 60 };
  }

  begin(race: Race): void {
    this.race = race;
    this.said.replaceChildren();
    this.saidCount = 0;
    this.visited = new Set([roomAt(PLAYER_START)!.id]);
    this.room = undefined;
    this.newsLeft = 0;
    this.toldGivenUp = false;
    this.write("news", "");
  }

  draw(race: Race, dt: number, showsCard: boolean, view: ViewCamera, height: number): void {
    if (race !== this.race) this.begin(race);
    this.game.dataset["phase"] = race.phase === "over" && showsCard ? "card" : race.phase;
    if (race.phase === "ready") return;
    const { player, claude } = race;
    if (race.phase === "count") this.write("count", String(Math.max(1, race.count)));
    this.write("player-driven", metres(player.driven));
    this.write("claude-driven", metres(claude.driven));
    this.tell(race, dt);
    this.speak(claude.said);
    if (race.phase === "over") this.finish(race);
    if (player.driven > 3) for (const id of ["keys", "touch"]) byId(id).classList.add("is-gone");
    this.point(race, view, height);
    if (this.pictures++ % 3 === 0) drawChart(this.map, race, false);
    if (showsCard) drawChart(this.endMap, race, true);
  }

  private write(id: string, text: string): void {
    if (this.text.get(id) === text) return;
    this.text.set(id, text);
    byId(id).textContent = text;
  }

  // The name of a room when you drive into it the first time, and the news that Claude stopped.
  private tell(race: Race, dt: number): void {
    const room = roomAt(race.player.at);
    this.newsLeft -= dt;
    if (race.claude.hasGivenUp && !this.toldGivenUp) {
      this.toldGivenUp = true;
      this.show("Claude gave up!");
    } else if (room !== undefined && room.id !== this.room && !this.visited.has(room.id)) {
      this.visited.add(room.id);
      this.show(room.name);
    }
    this.room = room?.id;
    if (this.newsLeft <= 0) this.write("news", "");
  }

  private show(news: string): void {
    this.newsLeft = NEWS_S;
    this.write("news", news);
    this.news.classList.remove("is-new");
    void this.news.offsetWidth;
    this.news.classList.add("is-new");
  }

  private speak(said: readonly string[]): void {
    for (; this.saidCount < said.length; this.saidCount++) {
      const bubble = document.createElement("p");
      bubble.textContent = said[this.saidCount]!;
      this.said.append(bubble);
      if (this.said.childElementCount > 2) this.said.firstElementChild!.remove();
    }
  }

  private finish({ winner, run, player, claude, dog }: Race): void {
    const result = winner === "you" ? "You beat Claude!" : "Claude got him";
    this.write("cheer", result);
    if (this.text.get("result") === result && this.text.get("where-run") === run.id) return;
    this.text.set("where-run", run.id);
    this.write("result", result);
    this.write("where", `He was ${run.label.charAt(0).toLowerCase()}${run.label.slice(1)}.`);
    this.write("player-end", metres(player.driven));
    this.write("claude-end", metres(claude.driven));
    // The way over squares of 0.25 m is a little longer than the best line of a car.
    const way = lengthOf(shortestWay(PLAYER_START, (point) => isAtTheDog(point, dog)) ?? []);
    this.write("shortest", metres(winner === "you" ? Math.min(way, player.driven) : way));
  }

  private point({ phase, player, claude }: Race, view: ViewCamera, height: number): void {
    const isNear = distance(player.at, claude.at) < MET_AT_M;
    this.pin.style.visibility = phase === "race" && !isNear ? "visible" : "hidden";
    const isWide = view.isWiderThan(WIDE_PX);
    const { x, y, arrow } = view.pin(claude.at, 0.52, player.at, player.heading, isWide ? 60 : 200, Math.min(isWide ? 110 : 150, height / 3));
    this.pin.style.transform = `translate(${x}px, ${y}px)`;
    const svg = this.pin.querySelector("svg")!;
    svg.style.display = arrow === undefined ? "none" : "block";
    svg.style.transform = `rotate(${arrow ?? 0}rad)`;
  }
}
