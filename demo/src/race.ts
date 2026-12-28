// The rules of one race, with no drawing: who is where, what Claude says, and who wins.
import { ClaudeCar } from "./claude.ts";
import { isAtTheDog } from "./grid.ts";
import type { Point } from "./home.ts";
import { type Drive, PlayerCar } from "./player.ts";
import type { Run } from "./run.ts";

export type Phase = "ready" | "count" | "race" | "over";
export type Winner = "you" | "claude";

const COUNT_S = 0.75;

export class Race {
  phase: Phase = "ready";
  // Seconds since the phase began.
  clock = 0;
  winner: Winner | undefined;
  readonly player = new PlayerCar();
  readonly claude: ClaudeCar;
  readonly run: Run;
  readonly dog: Point;

  constructor(run: Run) {
    this.run = run;
    this.claude = new ClaudeCar(run);
    this.dog = run.dog;
  }

  get count(): number {
    return 3 - Math.floor(this.clock / COUNT_S);
  }

  // The dog is there for the whole race, so only walls and furniture hide him. Before the start,
  // the home is seen from above, and that view must not give him away.
  get showsTheDog(): boolean {
    return this.phase === "race" || this.phase === "over";
  }

  start(): void {
    this.enter("count");
  }

  step(dt: number, drive: Drive): void {
    this.clock += dt;
    if (this.phase === "count" && this.count <= 0) this.enter("race");
    if (this.phase !== "race") return;
    this.player.step(dt, drive);
    this.claude.step(dt);
    this.player.keepOff(this.claude.at);
    if (isAtTheDog(this.player.at, this.dog)) this.finish("you");
    else if (this.claude.hasFound && isAtTheDog(this.claude.at, this.dog)) this.finish("claude");
  }

  private finish(winner: Winner): void {
    this.winner = winner;
    this.enter("over");
  }

  private enter(phase: Phase): void {
    this.phase = phase;
    this.clock = 0;
  }
}
