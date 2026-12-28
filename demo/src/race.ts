// The rules of one race, with no drawing: who is where, what Claude says, and who wins.
import { ClaudeCar } from "./claude.ts";
import { isAtTheDog } from "./grid.ts";
import type { Point } from "./home.ts";
import { type Drive, PlayerCar } from "./player.ts";
import type { Run } from "./run.ts";
import { carSees } from "./shapes.ts";

type Phase = "count" | "race" | "over";
type Winner = "you" | "claude";

const COUNT_S = 0.75;

export class Race {
  phase: Phase = "count";
  // Seconds since the phase began.
  clock = 0;
  winner: Winner | undefined;
  readonly player = new PlayerCar();
  readonly claude: ClaudeCar;
  readonly run: Run;
  readonly dog: Point;
  // From above, no wall or sofa hides the dog. So he shows only when your car has a clear line to him.
  showsTheDog = false;

  constructor(run: Run) {
    this.run = run;
    this.claude = new ClaudeCar(run);
    this.dog = run.dog;
  }

  get count(): number {
    return 3 - Math.floor(this.clock / COUNT_S);
  }

  step(dt: number, drive: Drive): void {
    this.clock += dt;
    if (this.phase === "count" && this.count <= 0) this.enter("race");
    if (this.phase !== "race") return;
    this.player.step(dt, drive);
    this.claude.step(dt);
    this.player.keepOff(this.claude.at);
    this.showsTheDog ||= carSees(this.player.at, this.dog);
    if (isAtTheDog(this.player.at, this.dog)) this.finish("you");
    else if (this.claude.hasFound && isAtTheDog(this.claude.at, this.dog)) this.finish("claude");
  }

  private finish(winner: Winner): void {
    this.winner = winner;
    this.showsTheDog = true;
    this.enter("over");
  }

  private enter(phase: Phase): void {
    this.phase = phase;
    this.clock = 0;
  }
}
