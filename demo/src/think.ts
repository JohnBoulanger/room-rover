// "Watch Claude think": one recorded search, step by step. A step shows what the model read, what
// it said, and which tool it picked, and the home fills in as the laser scanner of its car saw it.
import { CELLS } from "./grid.ts";
import { distance, HOME_DEPTH, type Point } from "./home.ts";
import { clamp } from "./motion.ts";
import { type Call, type Run, smoothTrail, spoken } from "./run.ts";

// An open edge of the map that Claude could drive to, and whether it picked this one.
export type Mark = { at: Point; isPicked: boolean };
type Page = { at: number; got: string; says: string; does: readonly Call[]; marks: readonly Mark[] };

const LONGEST_DRIVE_S = 2.4;
const DRIVE_MPS = 7;
const LOOK_S = 1;
const READ_S = 2.6;
const READ_S_PER_WORD = 0.16;

// Claude searched the home with y growing up (demo_home.py), so its y turns back to y of the map.
const EDGE = /(Frontier_\d+) \((-?[\d.]+), (-?[\d.]+)\)/g;
const edgesOf = (got: string): Map<string, Point> =>
  new Map([...got.matchAll(EDGE)].map(([, name, x, y]) => [name!, [Number(x), HOME_DEPTH - Number(y)]]));

export function pagesOf(run: Run): Page[] {
  let edges = new Map<string, Point>();
  const pages = run.steps.map((step, i): Page => {
    const now = edgesOf(step.got);
    if (now.size > 0 || step.got.includes("No frontier is open")) edges = now;
    const goal = step.calls.find((call) => call.tool === "go_to")?.input["place"];
    const end = run.steps[i + 1]?.trail_index ?? step.trail_index;
    const marks = [...edges].map(([name, at]) => ({ at, isPicked: name === goal }));
    // A room or a thing has no place in the text, so its mark is where the car stopped.
    if (goal !== undefined && !marks.some((mark) => mark.isPicked)) marks.push({ at: run.trail[end]!, isPicked: true });
    return { at: step.trail_index, got: step.got, says: spoken(step.say), does: step.calls, marks };
  });
  const says = run.found_at === null ? "The search ended without the dog." : "The car drives to the dog. Found!";
  return [...pages, { at: run.trail.length - 1, got: numbersOf(run), says, does: [], marks: [] }];
}

function numbersOf(run: Run): string {
  const driven = run.trail.slice(1).reduce((sum, point, i) => sum + distance(run.trail[i]!, point), 0);
  const cost = run.cost_usd > 0 ? `\nModel cost: ${(run.cost_usd * 100).toFixed(1)} US cents` : "";
  return `Steps: ${run.steps.length}\nLooks: ${run.looks.length}\nDriven: ${driven.toFixed(1)} m${cost}`;
}

const plain = (name: unknown): string => String(name).replace(/_/g, " ");

export function wordsOf({ tool, input }: Call): string {
  switch (tool) {
    case "go_to": {
      const place = String(input["place"]);
      return place.startsWith("Frontier") ? "Drive to an open edge of the map" : `Drive to ${plain(place)}`;
    }
    case "look_around":
      return "Look around";
    case "name_area":
      return `Name ${plain(input["area"])}: ${plain(input["room_kind"])}`;
    case "report_found":
      return "Report the dog";
    case "give_up":
      return "Give up";
    default:
      return plain(tool);
  }
}

export class Think {
  readonly run: Run;
  readonly pages: readonly Page[];
  readonly seen = new Uint8Array(CELLS);
  index = 0;
  isPlaying = true;
  heading = 0;
  // From 0 to 1 while the ring of a look grows, otherwise undefined.
  looking: number | undefined;
  private readonly way: readonly Point[];
  // Where the car is on its way: 3.5 is halfway from point 3 to point 4.
  private place = 0;
  private speed = 0;
  private sinceArrival = 0;
  private scans = 0;

  constructor(run: Run) {
    this.run = run;
    this.pages = pagesOf(run);
    this.way = smoothTrail(run.trail);
    this.scan();
  }

  get page(): Page {
    return this.pages[this.index]!;
  }

  get at(): Point {
    const [a, b] = [this.way[Math.floor(this.place)]!, this.way[Math.ceil(this.place)]!];
    const part = this.place % 1;
    return [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part];
  }

  get trail(): readonly Point[] {
    return this.way.slice(0, Math.floor(this.place) + 1);
  }

  goTo(index: number): void {
    const before = this.index;
    this.index = clamp(index, 0, this.pages.length - 1);
    this.sinceArrival = 0;
    this.looking = undefined;
    // One step on drives there. A jump or a step back is already there.
    if (this.index !== before + 1) this.place = this.page.at;
    const points = this.page.at - this.place;
    const metres = points * 0.25;
    this.speed = points / clamp(metres / DRIVE_MPS, 0.01, LONGEST_DRIVE_S);
    this.scan();
  }

  step(dt: number, isStill: boolean): void {
    const goal = this.page.at;
    if (this.place < goal) {
      const from = this.at;
      this.place = isStill ? goal : Math.min(goal, this.place + this.speed * dt);
      if (distance(from, this.at) > 1e-3) this.heading = Math.atan2(this.at[1] - from[1], this.at[0] - from[0]);
      this.scan();
      return;
    }
    this.sinceArrival += dt;
    const hasLooked = this.pages[this.index - 1]?.does.some((call) => call.tool === "look_around") === true;
    this.looking = hasLooked && this.sinceArrival < LOOK_S ? this.sinceArrival / LOOK_S : undefined;
    const words = this.page.says.split(" ").length;
    if (this.isPlaying && this.sinceArrival > READ_S + words * READ_S_PER_WORD) this.goOn();
  }

  // Plays on, and stops at the end.
  private goOn(): void {
    if (this.index === this.pages.length - 1) this.isPlaying = false;
    else this.goTo(this.index + 1);
  }

  // Marks what the scanner saw up to here. A step back begins again from an empty map.
  private scan(): void {
    const { scans } = this.run;
    if (this.scans > 0 && scans[this.scans - 1]!.trail_index > this.place) {
      this.seen.fill(0);
      this.scans = 0;
    }
    for (; this.scans < scans.length && scans[this.scans]!.trail_index <= this.place; this.scans++) {
      for (const cell of scans[this.scans]!.cells) this.seen[cell] = 1;
    }
  }
}
