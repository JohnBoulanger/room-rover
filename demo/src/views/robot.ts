// The robot view on the page: a dark home that your laser scanner draws, and the lights go on when
// you find the dog.
import type { Spot } from "../home.ts";
import { besidePanel, howToDrive, metres, showScene, wholePage, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import type { Drive } from "../player.ts";
import { RobotSearch } from "../robot.ts";
import { hiddenWhere, RoomNews, shortestTo } from "./race.ts";
import type { View } from "./view.ts";

const CARD_AFTER_S = 1.6;
const HINT_M = 3;

export class RobotView implements View {
  private readonly search: RobotSearch;
  private readonly news = new RoomNews();
  private readonly shortest: number;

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
    return this.search.isFound ? this.picture().dog : undefined;
  }

  picture(): Picture {
    const { player, seen, hits, spot, isFound, seesTheDog } = this.search;
    return {
      style: isFound ? "home" : "scan",
      player,
      seen,
      hits,
      ...((isFound || seesTheDog) && { dog: { at: spot.at, towards: player.at, mood: isFound ? "is happy" : "sits" } }),
      shot: this.showsCard ? { kind: "whole home", area: besidePanel() } : { kind: "follow", at: player.at, area: wholePage() },
    };
  }
}
