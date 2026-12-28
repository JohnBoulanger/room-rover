import type { Action, Area, Cell, Message, Outcome, Point, Replay, Step, Thing, Trial, Wall } from "./replay.ts";
import { type Box, cameraAt, FADE_S, RING_MPS, type Timed, type Timeline } from "./timeline.ts";
import { kindWords, lookWords, outcomeWords, plainNames } from "./words.ts";

export const TEXT_TOLERANCE_M = 0.0051;

export interface Faded<T> {
  readonly item: T;
  readonly alpha: number;
}

export interface Ring {
  readonly centre: Point;
  readonly radius: number;
  readonly alpha: number;
}

export interface ShownFrontier {
  readonly position: Point;
  readonly widthM: number;
  readonly chosen: string | null;
}

export interface ShownMessage {
  readonly message: Message;
  readonly current: boolean;
}

export interface FindState {
  readonly kind: string;
  readonly outcome: Outcome | null;
  readonly start: number;
  readonly end: number;
}

export interface Stats {
  readonly mappedM2: number;
  readonly drivenM: number;
  readonly frontiers: number;
  readonly things: number;
}

export interface Frame {
  readonly time: number;
  readonly duration: number;
  readonly cellSizeM: number;
  readonly step: number;
  readonly stepCount: number;
  readonly action: Action;
  readonly find: number;
  readonly target: string;
  readonly hasModel: boolean;
  readonly car: Point;
  readonly trail: readonly Point[];
  readonly cells: readonly Faded<Cell>[];
  readonly walls: readonly Faded<Wall>[];
  readonly ring: Ring | null;
  readonly sight: Ring | null;
  readonly looks: readonly Point[];
  readonly things: readonly Thing[];
  readonly areas: readonly Area[];
  readonly kinds: ReadonlyMap<string, string>;
  readonly frontiers: readonly ShownFrontier[];
  readonly messages: readonly ShownMessage[];
  readonly chip: string;
  readonly stats: Stats;
  readonly finds: readonly FindState[];
  readonly wasHere: readonly Thing[];
  readonly camera: Box;
}

const before = <E extends Timed<unknown>>(timed: readonly E[], time: number) => timed.filter((entry) => entry.at <= time);

function faded<T>(timed: readonly Timed<T>[], time: number): Faded<T>[] {
  return timed
    .filter((entry) => entry.at < time)
    .map((entry) => ({ item: entry.item, alpha: Math.min(1, (time - entry.at) / FADE_S) }));
}

export function segmentAt(timeline: Timeline, time: number): number {
  const index = timeline.segments.findLastIndex((segment) => segment.start <= time);
  return Math.max(0, index);
}

export function carAt(trial: Trial, timeline: Timeline, time: number): { trail: Point[]; car: Point; drivenM: number } {
  const reached = Math.max(0, timeline.reachedAt.findLastIndex((at) => at <= time));
  const here = trial.trail[reached] ?? [0, 0];
  const next = trial.trail[reached + 1];
  const left = timeline.leftAt[reached] ?? Number.POSITIVE_INFINITY;
  const arrive = timeline.reachedAt[reached + 1] ?? left;
  const share = next === undefined || time <= left || arrive <= left ? 0 : Math.min(1, (time - left) / (arrive - left));
  const car: Point = next === undefined ? here : [here[0] + (next[0] - here[0]) * share, here[1] + (next[1] - here[1]) * share];
  const drivenM = (timeline.along[reached] ?? 0) + share * ((timeline.along[reached + 1] ?? 0) - (timeline.along[reached] ?? 0));
  return { trail: [...trial.trail.slice(0, reached + 1), car], car, drivenM };
}

function ringAt(replay: Replay, timeline: Timeline, time: number): Ring | null {
  const scan = timeline.scans.findLast((entry) => entry.at <= time);
  if (scan === undefined) return null;
  const radius = (time - scan.at) * RING_MPS;
  if (radius >= replay.scanRangeM + RING_MPS * FADE_S) return null;
  return {
    centre: scan.item,
    radius: Math.min(radius, replay.scanRangeM),
    alpha: Math.max(0, 1 - radius / (replay.scanRangeM + RING_MPS * FADE_S)),
  };
}

const near = (a: Point, b: Point) =>
  Math.abs(a[0] - b[0]) <= TEXT_TOLERANCE_M && Math.abs(a[1] - b[1]) <= TEXT_TOLERANCE_M;

function chipText(trial: Trial, step: Step, index: number): string {
  const find = trial.finds[step.find];
  const kind = kindWords(find?.targetKind ?? "");
  const looks = trial.steps.slice(0, index + 1).filter((other) => other.action === "look" && other.find === step.find);
  const texts: Readonly<Record<Action, () => string>> = {
    start: () => (step.find === 0 ? "Lidar scan" : `Find ${step.find + 1} starts`),
    drive: () => (step.place === null ? "Driving" : `Driving to ${plainNames(step.place)}`),
    look: () => lookWords(looks.length),
    end: () => `${kind} ${outcomeWords(find?.outcome ?? "not_found")}`,
  };
  return texts[step.action]();
}

function knownThings(timeline: Timeline, time: number, kept: (find: number) => boolean): Thing[] {
  const known = new Map<string, Thing>();
  for (const { item, find } of before(timeline.things, time)) {
    if (kept(find)) known.set(`${item.kind}@${item.position.join(",")}`, item);
  }
  return [...known.values()];
}

function shownAreas(timeline: Timeline, step: number, revealed: ReadonlySet<string>, size: number): Area[] {
  return [...timeline.areaPoints].flatMap(([id, points]) => {
    const shown = points.findLast(
      (entry) => entry.step <= step && revealed.has(`${Math.floor(entry.point[0] / size)},${Math.floor(entry.point[1] / size)}`),
    );
    return shown === undefined ? [] : [{ id, point: shown.point }];
  });
}

export function frameAt(replay: Replay, trial: Trial, timeline: Timeline, time: number): Frame {
  const now = Math.min(Math.max(time, 0), timeline.duration);
  const index = segmentAt(timeline, now);
  const segment = timeline.segments[index];
  const step = trial.steps[segment?.step ?? 0];
  if (segment === undefined || step === undefined) throw new RangeError("A trial must have at least one step.");
  const findOf = (number: number) => trial.finds[number];
  const find = findOf(step.find);
  const { trail, car, drivenM } = carAt(trial, timeline, now);
  const cells = faded(timeline.cells, now);
  const revealed = new Set(cells.map(({ item }) => `${item.column},${item.row}`));
  const size = replay.cellSizeM;
  const kept = (number: number) => trial.keepsNotes || number === step.find;
  const kinds = new Map(before(timeline.names, now).flatMap(({ item, find }) => (kept(find) ? [[item.area, item.kind] as const] : [])));
  const mapStep = trial.steps[timeline.segments.findLast((other) => other.actionEnd <= now)?.step ?? -1];
  const goal = step.action === "drive" && now < segment.actionEnd ? step.goal : null;
  const frontiers = (mapStep?.frontiers ?? []).map((frontier) => ({
    ...frontier,
    chosen: goal !== null && near(goal, frontier.position) ? step.place : null,
  }));
  const said = timeline.segments.filter((other) => trial.steps[other.step]?.find === step.find);
  const shown = said.flatMap((other) => other.shown).filter((entry) => entry.at <= now);
  const messages = shown.flatMap((entry) => {
    const message = find?.messages[entry.message];
    return message === undefined ? [] : [message];
  });
  const current = messages.findLastIndex((message) => message.lines.some((line) => line.label === "model"));
  const things = knownThings(timeline, now, kept);
  const findStates = trial.finds.map((other, number) => {
    const times = timeline.finds[number] ?? { start: 0, end: 0 };
    return { kind: other.targetKind, outcome: times.end <= now ? other.outcome : null, start: times.start, end: times.end };
  });
  const look = step.action === "look" && now >= segment.actionStart && now <= segment.actionEnd;
  return {
    time: now,
    duration: timeline.duration,
    cellSizeM: size,
    step: index,
    stepCount: trial.steps.length,
    action: step.action,
    find: step.find,
    target: find?.targetKind ?? "",
    hasModel: trial.finds.some((other) => other.messages.length > 0),
    car,
    trail,
    cells,
    walls: faded(timeline.walls, now),
    ring: ringAt(replay, timeline, now),
    sight: look
      ? { centre: car, radius: replay.sightRangeM, alpha: Math.sin((Math.PI * (now - segment.actionStart)) / (segment.actionEnd - segment.actionStart)) }
      : null,
    looks: before(timeline.looks, now).map((entry) => entry.item),
    things,
    areas: shownAreas(timeline, segment.step, revealed, size),
    kinds,
    frontiers,
    messages: messages.map((message, number) => ({ message, current: number === current })),
    chip: chipText(trial, step, segment.step),
    stats: { mappedM2: cells.length * size * size, drivenM, frontiers: frontiers.length, things: things.length },
    finds: findStates,
    wasHere: findStates.flatMap((state, number) =>
      state.outcome === null || state.outcome === "success"
        ? []
        : (findOf(number)?.targets ?? []).map((position) => ({ kind: state.kind, position, furniture: false })),
    ),
    camera: cameraAt(timeline, now),
  };
}
