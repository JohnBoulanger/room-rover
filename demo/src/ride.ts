// "Ride with Claude": one recorded search, step by step. A step shows what Claude says and what it
// does, and the home lights up as the laser scanner of its car saw it. The raw text is there too:
// what the model read and which tools it picked.
import { CELLS } from "./grid.ts";
import { distance, HOME_DEPTH, type Point } from "./home.ts";
import { clamp } from "./motion.ts";
import { type Call, type Run, smoothTrail, spoken } from "./run.ts";

// at: the point of the trail where the step begins. goal: the place that Claude picked.
// got and picks: the raw text of the step.
type Page = { at: number; says: string; does: string; got: string; picks: string; goal: Point | undefined };

const LONGEST_DRIVE_S = 5;
const DRIVE_MPS = 3.5;
const LOOK_S = 1;
const BESIDE_M = 1;
const READ_S = 1.8;
const READ_S_PER_WORD = 0.16;

// Claude searched the home with y growing up (demo_home.py), so its y turns back to y of the map.
const EDGE = /(Frontier_\d+) \((-?[\d.]+), (-?[\d.]+)\)/g;
const edgesOf = (got: string): Map<string, Point> =>
  new Map([...got.matchAll(EDGE)].map(([, name, x, y]) => [name!, [Number(x), HOME_DEPTH - Number(y)]]));

export function pagesOf(run: Run): Page[] {
  let edges = new Map<string, Point>();
  const pages = run.steps.map((step, i): Page => {
    const now = edgesOf(step.got);
    if (now.size > 0) edges = now;
    const place = step.calls.find((call) => call.tool === "go_to")?.input["place"];
    // A room or a thing has no position in the text, so its mark is where the car stopped.
    const goal = place === undefined ? undefined : (edges.get(String(place)) ?? run.trail[run.steps[i + 1]?.trail_index ?? step.trail_index]);
    return {
      at: step.trail_index,
      says: spoken(step.say),
      does: doesOf(step.calls),
      got: step.got,
      picks: step.calls.map(({ tool, input }) => `${tool}(${Object.values(input).join(", ")})`).join("\n"),
      goal,
    };
  });
  const says = run.found_at === null ? "The search ended without the dog." : "Found him!";
  return [...pages, { at: endOf(run), says, does: numbersOf(run), got: "", picks: "", goal: undefined }];
}

// The recorded car ends on the place of the dog, so the drawn one stops next to him.
function endOf({ trail, found_at, dog }: Run): number {
  const beside = trail.findIndex((point, i) => found_at !== null && i >= found_at && distance(point, dog) <= BESIDE_M);
  return beside < 0 ? trail.length - 1 : beside;
}

function numbersOf(run: Run): string {
  const driven = run.trail.slice(1).reduce((sum, point, i) => sum + distance(run.trail[i]!, point), 0);
  const cost = run.cost_usd > 0 ? ` The model cost ${(run.cost_usd * 100).toFixed(1)} US cents.` : "";
  return `${run.steps.length} steps, ${run.looks.length} looks, and ${driven.toFixed(1)} m of driving.${cost}`;
}

// ShelvingUnit_1 is "shelving unit 1" on the page.
const plain = (name: unknown): string => String(name).replace(/_/g, " ").replace(/(?<=[a-z])(?=[A-Z])/g, " ").toLowerCase();

function wordsOf({ tool, input }: Call): string {
  switch (tool) {
    case "go_to": {
      const place = String(input["place"]);
      return place.startsWith("Frontier") ? "drives to an open edge of the map" : `drives to ${plain(place)}`;
    }
    case "look_around":
      return "looks around";
    case "name_area":
      return `calls ${plain(input["area"])} the ${plain(input["room_kind"])}`;
    case "report_found":
      return "reports the dog";
    case "give_up":
      return "gives up";
    default:
      return plain(tool);
  }
}

export function doesOf(calls: readonly Call[]): string {
  const words = calls.map(wordsOf).join(", then ");
  return words === "" ? "Picks no tool." : `${words[0]!.toUpperCase()}${words.slice(1)}.`;
}

export class Ride {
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
  sinceArrival = 0;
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

  get lookedAt(): readonly Point[] {
    return this.run.looks.filter((look) => look <= this.place).map((look) => this.way[look]!);
  }

  get isAtEnd(): boolean {
    return this.index === this.pages.length - 1;
  }

  get isDriving(): boolean {
    return this.place < this.page.at;
  }

  get isFound(): boolean {
    return this.isAtEnd && !this.isDriving && this.run.found_at !== null;
  }

  // On the way to a step, the page still shows the step before, which is the reason for the drive.
  get shown(): Page {
    return this.pages[this.isDriving ? this.index - 1 : this.index]!;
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
    if (this.isDriving) {
      const from = this.at;
      this.place = isStill ? goal : Math.min(goal, this.place + this.speed * dt);
      if (distance(from, this.at) > 1e-3) this.heading = Math.atan2(this.at[1] - from[1], this.at[0] - from[0]);
      this.scan();
      return;
    }
    this.sinceArrival += dt;
    const hasLooked = this.pages[this.index - 1]?.picks.includes("look_around") === true;
    this.looking = hasLooked && this.sinceArrival < LOOK_S ? this.sinceArrival / LOOK_S : undefined;
    const words = this.page.says.split(" ").length;
    if (this.isPlaying && this.sinceArrival > READ_S + words * READ_S_PER_WORD) this.goOn();
  }

  // Plays on, and stops at the end.
  private goOn(): void {
    if (this.isAtEnd) this.isPlaying = false;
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
