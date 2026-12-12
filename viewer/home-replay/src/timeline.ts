/**
 * The times of a replay at speed 1. A drive moves at 1.5 m/s and takes at least 0.6 s. A look
 * takes 1.4 s, the start of a find 1.2 s, and the end of a find 1.6 s. A message of the model
 * stays for its words at 4 words per second, from 1.2 s to 6 s. A task, a tool result, or a
 * note of the harness stays for 0.8 s. In a step, the messages before the first tool result
 * come first, then the action, then the rest. An area gets the colour of its room kind when the
 * message with its `name_area` call shows. For a searcher with `keeps_notes` false, the things,
 * the target marker, and the room kinds come only from the current find, but the cells, the
 * walls, and the frontiers stay. An area label shows at the latest point of the area whose cell
 * is already on the map, and it stays after it showed once. The action chip goes on the side of
 * the car that covers the fewest area names and target markers. The map places the area names,
 * the target markers, the car, and the chip first, and a thing name shows only where none of
 * them is. The lidar ring grows at 8 m/s from the point of the scan, and a cell or a wall piece
 * fades in for 0.35 s from the time that the ring reaches it. The view fits the seen cells with
 * 1 m of margin, never shows less than 6 m across, and moves for 1.2 s after each scan that
 * makes the map larger.
 */
import type { Action, Cell, Label, Message, Point, Replay, Thing, Trial, Wall } from "./replay.ts";

export const DRIVE_MPS = 1.5;
export const DRIVE_MIN_S = 0.6;
export const START_S = 1.2;
export const LOOK_S = 1.4;
export const END_S = 1.6;
export const READ_WORDS_PER_S = 4;
export const MESSAGE_MIN_S = 1.2;
export const MESSAGE_MAX_S = 6;
export const RESULT_S = 0.8;
export const RING_MPS = 8;
export const FADE_S = 0.35;
export const CAMERA_EASE_S = 1.2;
export const VIEW_MARGIN_M = 1;
export const MIN_VIEW_M = 6;

export interface Shown {
  readonly message: number;
  readonly at: number;
}

export interface Segment {
  readonly step: number;
  readonly start: number;
  readonly actionStart: number;
  readonly actionEnd: number;
  readonly end: number;
  readonly shown: readonly Shown[];
}

export interface Timed<T> {
  readonly at: number;
  readonly item: T;
}

export interface Learned<T> extends Timed<T> {
  readonly find: number;
}

export interface AreaPoint {
  readonly step: number;
  readonly point: Point;
}

export interface Box {
  readonly minX: number;
  readonly minY: number;
  readonly maxX: number;
  readonly maxY: number;
}

export interface CameraMove {
  readonly at: number;
  readonly from: Box;
  readonly to: Box;
}

export interface FindTimes {
  readonly start: number;
  readonly end: number;
}

export interface Timeline {
  readonly segments: readonly Segment[];
  readonly duration: number;
  readonly along: readonly number[];
  readonly reachedAt: readonly number[];
  readonly leftAt: readonly number[];
  readonly scans: readonly Timed<Point>[];
  readonly cells: readonly Timed<Cell>[];
  readonly walls: readonly Timed<Wall>[];
  readonly things: readonly Learned<Thing>[];
  readonly names: readonly Learned<Label>[];
  readonly areaPoints: ReadonlyMap<string, readonly AreaPoint[]>;
  readonly looks: readonly Timed<Point>[];
  readonly firstView: Box;
  readonly moves: readonly CameraMove[];
  readonly finds: readonly FindTimes[];
}

const ACTION_S: Readonly<Record<Action, (metres: number) => number>> = {
  start: () => START_S,
  drive: (metres) => Math.max(DRIVE_MIN_S, metres / DRIVE_MPS),
  look: () => LOOK_S,
  end: () => END_S,
};

export function holdFor(message: Message): number {
  if (message.role !== "assistant") return RESULT_S;
  const words = message.lines
    .filter((line) => line.label === "model")
    .reduce((count, line) => count + line.text.split(/\s+/).filter(Boolean).length, 0);
  return Math.min(MESSAGE_MAX_S, Math.max(MESSAGE_MIN_S, words / READ_WORDS_PER_S));
}

const isResult = (message: Message | undefined) =>
  message?.role === "user" && message.lines.some((line) => line.label.startsWith("tool returns"));

const distance = (a: Point, b: Point) => Math.hypot(a[0] - b[0], a[1] - b[1]);

function cumulative(trail: readonly Point[]): number[] {
  const along = [0];
  for (let index = 1; index < trail.length; index += 1) {
    along.push((along[index - 1] ?? 0) + distance(trail[index - 1] ?? [0, 0], trail[index] ?? [0, 0]));
  }
  return along;
}

function around(centre: Point, size: number): Box {
  return { minX: centre[0] - size / 2, minY: centre[1] - size / 2, maxX: centre[0] + size / 2, maxY: centre[1] + size / 2 };
}

function fit(cells: readonly Cell[], cellSize: number): Box {
  const minX = Math.min(...cells.map((cell) => cell.column)) * cellSize - VIEW_MARGIN_M;
  const minY = Math.min(...cells.map((cell) => cell.row)) * cellSize - VIEW_MARGIN_M;
  const maxX = (Math.max(...cells.map((cell) => cell.column)) + 1) * cellSize + VIEW_MARGIN_M;
  const maxY = (Math.max(...cells.map((cell) => cell.row)) + 1) * cellSize + VIEW_MARGIN_M;
  const width = Math.max(MIN_VIEW_M, maxX - minX);
  const height = Math.max(MIN_VIEW_M, maxY - minY);
  const x = (minX + maxX) / 2;
  const y = (minY + maxY) / 2;
  return { minX: x - width / 2, minY: y - height / 2, maxX: x + width / 2, maxY: y + height / 2 };
}

const ease = (progress: number) => progress * progress * (3 - 2 * progress);

export function cameraAt(timeline: Pick<Timeline, "firstView" | "moves">, time: number): Box {
  const move = timeline.moves.findLast((candidate) => candidate.at <= time);
  if (move === undefined) return timeline.firstView;
  const progress = ease(Math.min(1, (time - move.at) / CAMERA_EASE_S));
  const mix = (from: number, to: number) => from + (to - from) * progress;
  return {
    minX: mix(move.from.minX, move.to.minX),
    minY: mix(move.from.minY, move.to.minY),
    maxX: mix(move.from.maxX, move.to.maxX),
    maxY: mix(move.from.maxY, move.to.maxY),
  };
}

export function buildTimeline(replay: Replay, trial: Trial): Timeline {
  const along = cumulative(trial.trail);
  const reachedAt: number[] = trial.trail.map(() => 0);
  const leftAt: number[] = trial.trail.map(() => Number.POSITIVE_INFINITY);
  const segments: Segment[] = [];
  const things: Learned<Thing>[] = [];
  const looks: Timed<Point>[] = [];
  const shownAt = new Map<string, number>();
  const areaPoints = new Map<string, AreaPoint[]>();
  let time = 0;
  let previous = trial.steps[0]?.trailIndex ?? 0;
  trial.steps.forEach((step, index) => {
    const messages = trial.finds[step.find]?.messages ?? [];
    const firstResult = step.messages.findIndex((number) => isResult(messages[number]));
    const lead = firstResult === -1 ? step.messages.length : firstResult;
    const shown: Shown[] = [];
    const show = (number: number) => {
      shown.push({ message: number, at: time });
      shownAt.set(`${step.find}:${number}`, time);
      const message = messages[number];
      time += message === undefined ? 0 : holdFor(message);
    };
    const start = time;
    step.messages.slice(0, lead).forEach(show);
    const actionStart = time;
    const metres = (along[step.trailIndex] ?? 0) - (along[previous] ?? 0);
    time += ACTION_S[step.action](metres);
    const actionEnd = time;
    step.messages.slice(lead).forEach(show);
    for (const area of step.areas) {
      const points = areaPoints.get(area.id) ?? [];
      const last = points.at(-1)?.point;
      if (last?.[0] !== area.point[0] || last[1] !== area.point[1]) points.push({ step: index, point: area.point });
      areaPoints.set(area.id, points);
    }
    segments.push({ step: index, start, actionStart, actionEnd, end: time, shown });
    if (index === 0) reachedAt[step.trailIndex] = actionStart;
    if (step.trailIndex > previous) leftAt[previous] = actionStart;
    for (let point = previous + 1; point <= step.trailIndex; point += 1) {
      const share = metres > 0 ? ((along[point] ?? 0) - (along[previous] ?? 0)) / metres : 1;
      reachedAt[point] = actionStart + share * (actionEnd - actionStart);
      if (point < step.trailIndex) leftAt[point] = reachedAt[point] ?? 0;
    }
    if (step.action === "look") {
      const eye = trial.trail[step.trailIndex] ?? [0, 0];
      looks.push({ at: actionStart, item: eye });
      things.push(...step.seen.map((item) => ({ at: actionEnd, item, find: step.find })));
    }
    previous = step.trailIndex;
  });
  const names = trial.finds
    .flatMap((find, number) =>
      find.labels.flatMap((item) => {
        const at = shownAt.get(`${number}:${item.message}`);
        return at === undefined ? [] : [{ at, item, find: number }];
      }),
    )
    .sort((a, b) => a.at - b.at);
  const scans = trial.scans.map((scan) => ({
    at: reachedAt[scan.trailIndex] ?? 0,
    item: trial.trail[scan.trailIndex] ?? [0, 0],
  }));
  const ring = (scan: number, point: Point) => {
    const shot = scans[scan];
    return shot === undefined ? 0 : shot.at + distance(shot.item, point) / RING_MPS;
  };
  const size = replay.cellSizeM;
  const centre = (cell: Cell): Point => [(cell.column + 0.5) * size, (cell.row + 0.5) * size];
  const cells = trial.scans
    .flatMap((scan, number) => scan.cells.map((cell) => ({ at: ring(number, centre(cell)), item: cell })))
    .sort((a, b) => a.at - b.at);
  const walls = trial.walls
    .map((wall) => {
      const middle: Point = [(wall.from[0] + wall.to[0]) / 2, (wall.from[1] + wall.to[1]) / 2];
      return { at: ring(wall.scan, middle), item: wall };
    })
    .sort((a, b) => a.at - b.at);
  const firstView = around(trial.trail[0] ?? [0, 0], MIN_VIEW_M);
  const moves: CameraMove[] = [];
  const seenSoFar: Cell[] = [];
  trial.scans.forEach((scan, number) => {
    seenSoFar.push(...scan.cells);
    const at = scans[number]?.at ?? 0;
    const to = fit(seenSoFar, size);
    const from = cameraAt({ firstView, moves }, at);
    const last = moves.at(-1)?.to ?? firstView;
    const grows = to.minX < last.minX || to.minY < last.minY || to.maxX > last.maxX || to.maxY > last.maxY;
    if (seenSoFar.length > 0 && (grows || moves.length === 0)) moves.push({ at, from, to });
  });
  const finds = trial.finds.map((_, number) => {
    const own = segments.filter((segment) => trial.steps[segment.step]?.find === number);
    const ending = own.find((segment) => trial.steps[segment.step]?.action === "end") ?? own.at(-1);
    return { start: own[0]?.start ?? 0, end: ending?.actionEnd ?? 0 };
  });
  return {
    segments,
    duration: time,
    along,
    reachedAt,
    leftAt,
    scans,
    cells,
    walls,
    things,
    names,
    areaPoints,
    looks,
    firstView,
    moves,
    finds,
  };
}
