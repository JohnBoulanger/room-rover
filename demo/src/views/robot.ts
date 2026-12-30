// The robot view on the page: a dark home that your laser scanner draws, and the lights go on when
// you find the dog.
import { foundDog, placeToShow } from "../found.ts";
import type { Point, Spot } from "../home.ts";
import { besidePanel, howToDrive, metres, showScene, wholePage, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import type { Drive } from "../player.ts";
import { RobotSearch } from "../robot.ts";
import { hiddenWhere, RoomNews, shortestTo } from "./race.ts";
import type { View } from "./view.ts";

const CARD_AFTER_S = 2.4;
const HINT_M = 3;

export class RobotView implements View {
  private readonly search: RobotSearch;
  private readonly news = new RoomNews();
  private readonly shortest: number;
  private showPlace: Point | undefined;

  constructor(spot: Spot) {
    this.search = new RobotSearch(spot);
    this.shortest = shortestTo(spot.at);
  }

  isDriving(): boolean {
    return !this.search.isFound;
  }

  step(dt: number, drive: Drive): void {
    this.search.step(dt, drive);
    this.news.step(dt, this.search.player.at);
  }

  private get showsCard(): boolean {
    return this.search.isFound && this.search.clock > CARD_AFTER_S;
  }

  write(): void {
    const { player, mapped, spot } = this.search;
    showScene(this.showsCard ? "robot-card" : "robot");
    const part = `${Math.round(mapped * 100)}%`;
    write("player-driven", metres(player.driven));
    write("mapped", `${part} mapped`);
    this.news.write();
    write("how", player.driven < HINT_M ? `You see only what the laser hits. ${howToDrive()} and find the dog.` : "");
    write("robot-where", hiddenWhere(spot.label));
    write("robot-mapped", `You drove ${metres(player.driven)} and mapped ${part} of the floor. The shortest way is ${metres(Math.min(this.shortest, player.driven))}.`);
  }

  party(): Picture["dog"] {
    const { dog } = this.picture();
    return dog?.mood === "is happy" ? dog : undefined;
  }

  picture(): Picture {
    const { player, seen, hits, spot, isFound, seesTheDog, clock } = this.search;
    if (isFound) this.showPlace ??= placeToShow(spot.at, [player.at]);
    return {
      style: isFound ? "home" : "scan",
      player,
      seen,
      hits,
      ...(this.showPlace ? { dog: foundDog(spot.at, this.showPlace, player.at, clock) } : seesTheDog && { dog: { at: spot.at, towards: player.at, mood: "sits" } }),
      shot: this.showsCard ? { kind: "whole home", area: besidePanel() } : { kind: "near", at: player.at, area: wholePage(), isCar: true },
    };
  }
}
