// One recorded search of the real agent, as packages/evals/src/car_evals/demo_run.py wrote it. This
// file turns it into a list of acts: say something, drive, or look around. The route, the words,
// and the looks are the recorded ones. Only the time is new, because a real search with its model
// calls and a car at 0.3 m/s takes minutes.
import { distance, footprint, FURNITURE, type Box, type Point, WALLS } from "./home.ts";

export type Call = { tool: string; input: Record<string, unknown> };
// got: what the model read just before this step, the first message or the results of its tools.
export type Step = { trail_index: number; got: string; say: string; calls: Call[] };
export type Run = {
  id: string;
  label: string;
  model: string;
  home: string;
  dog: Point;
  outcome: string;
  // Where the car stood when Claude reported the dog. The trail after it is the drive to the dog.
  found_at: number | null;
  model_calls: number;
  cost_usd: number;
  trail: Point[];
  looks: number[];
  steps: Step[];
  scans: { trail_index: number; cells: number[] }[];
};

// Until Claude has searched this home, a simple program drives its car, and the page says so.
export const isStandIn = (run: Run): boolean => !run.model.includes("claude");

export type Act =
  | { kind: "say"; text: string }
  | { kind: "drive"; from: number; to: number }
  | { kind: "look" }
  | { kind: "found" }
  | { kind: "gave up" };

export function actsOf(run: Run): Act[] {
  const acts: Act[] = [];
  const lastStop = run.found_at ?? run.trail.length - 1;
  let at = 0;
  let looks = 0;
  const driveTo = (index: number) => {
    if (index > at) acts.push({ kind: "drive", from: at, to: index });
    at = Math.max(at, index);
  };
  run.steps.forEach((step, i) => {
    driveTo(step.trail_index);
    const text = spoken(step.say);
    if (text !== "") acts.push({ kind: "say", text });
    const nextStep = run.steps[i + 1]?.trail_index ?? lastStop;
    for (const call of step.calls) {
      const look = run.looks[looks];
      if (call.tool !== "look_around" || look === undefined || look > nextStep) continue;
      looks++;
      driveTo(look);
      acts.push({ kind: "look" });
    }
  });
  driveTo(lastStop);
  if (run.found_at === null) return [...acts, { kind: "gave up" }];
  acts.push({ kind: "found" });
  driveTo(run.trail.length - 1);
  return acts;
}

const MOST_LETTERS = 170;

// The words of Claude with the marks for bold text taken out, with Area_3 as
// "Area 3", and with a long message cut after a
// whole sentence. No word is changed.
export function spoken(say: string): string {
  const plain = say.replace(/\*\*|`|^#+ /gm, "").replace(/(\w)_(\d)/g, "$1 $2").replace(/\s+/g, " ").trim();
  if (plain.length <= MOST_LETTERS) return plain;
  let kept = "";
  for (const sentence of plain.match(/[^.!?]+[.!?]+["')]*\s*|[^.!?]+$/g) ?? [plain]) {
    if (kept !== "" && (kept + sentence).trim().length > MOST_LETTERS) break;
    kept += sentence;
  }
  kept = kept.trim();
  return kept.length <= MOST_LETTERS ? kept : `${kept.slice(0, MOST_LETTERS).replace(/\s+\S*$/, "")}…`;
}

const SMOOTH_OVER = 2;
const FROM_WALL_M = 0.2;
const FROM_FURNITURE_M = 0.17;
const OBSTACLES: readonly (readonly [Box, number])[] = [
  ...WALLS.map((wall) => [wall, FROM_WALL_M] as const),
  ...FURNITURE.map((thing) => [footprint(thing), FROM_FURNITURE_M] as const),
];

// The recorded car drives from square to square and can pass close to a wall. The drawn car needs
// a smooth line that stays off the walls, so each point moves a little: see run.test.ts for how far.
export function smoothTrail(trail: readonly Point[]): Point[] {
  return trail.map((_, i) => {
    const reach = Math.min(SMOOTH_OVER, i, trail.length - 1 - i);
    const around = trail.slice(i - reach, i + reach + 1);
    const mean: Point = [
      around.reduce((sum, p) => sum + p[0], 0) / around.length,
      around.reduce((sum, p) => sum + p[1], 0) / around.length,
    ];
    return pushedOff(mean);
  });
}

function pushedOff(start: Point): Point {
  let point = start;
  for (let round = 0; round < 4; round++) {
    let moved = false;
    for (const [[left, top, right, bottom], room] of OBSTACLES) {
      const nearest: Point = [Math.min(right, Math.max(left, point[0])), Math.min(bottom, Math.max(top, point[1]))];
      const gap = distance(nearest, point);
      if (gap === 0 || gap >= room) continue;
      point = [
        nearest[0] + ((point[0] - nearest[0]) / gap) * room,
        nearest[1] + ((point[1] - nearest[1]) / gap) * room,
      ];
      moved = true;
    }
    if (!moved) break;
  }
  return point;
}
