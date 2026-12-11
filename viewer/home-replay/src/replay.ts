export type Point = readonly [x: number, y: number];
export type Action = "start" | "drive" | "look" | "end";
export type Outcome = "success" | "false_find" | "not_found";

export interface Line {
  readonly label: string;
  readonly text: string;
}

export interface Message {
  readonly role: "user" | "assistant" | "harness";
  readonly lines: readonly Line[];
}

export interface Label {
  readonly area: string;
  readonly kind: string;
  readonly message: number;
}

export interface Find {
  readonly targetKind: string;
  readonly outcome: Outcome;
  readonly spl: number;
  readonly pathM: number;
  readonly costUsd: number | null;
  readonly messages: readonly Message[];
  readonly labels: readonly Label[];
  readonly targets: readonly Point[];
}

export interface Thing {
  readonly kind: string;
  readonly position: Point;
  readonly furniture: boolean;
}

export interface Area {
  readonly id: string;
  readonly point: Point;
}

export interface Frontier {
  readonly position: Point;
  readonly widthM: number;
}

export interface Step {
  readonly action: Action;
  readonly trailIndex: number;
  readonly place: string | null;
  readonly goal: Point | null;
  readonly find: number;
  readonly messages: readonly number[];
  readonly frontiers: readonly Frontier[];
  readonly areas: readonly Area[];
  readonly seen: readonly Thing[];
}

export interface Cell {
  readonly column: number;
  readonly row: number;
  readonly area: string;
}

export interface Scan {
  readonly trailIndex: number;
  readonly cells: readonly Cell[];
}

export interface Wall {
  readonly from: Point;
  readonly to: Point;
  readonly scan: number;
}

export interface Trial {
  readonly houseIndex: number;
  readonly searcher: string;
  readonly repeat: number;
  readonly keepsNotes: boolean;
  readonly trail: readonly Point[];
  readonly scans: readonly Scan[];
  readonly walls: readonly Wall[];
  readonly finds: readonly Find[];
  readonly steps: readonly Step[];
}

export interface Replay {
  readonly cellSizeM: number;
  readonly sightRangeM: number;
  readonly scanRangeM: number;
  readonly trials: readonly Trial[];
}

export class ReplayError extends Error {
  override name = "ReplayError";
}

const FORMAT = 3;
const ACTIONS: readonly Action[] = ["start", "drive", "look", "end"];
const OUTCOMES: readonly Outcome[] = ["success", "false_find", "not_found"];

type Fields = Readonly<Record<string, unknown>>;

export function fail(path: string, wanted: string): never {
  throw new ReplayError(`${path} must be ${wanted}.`);
}

export function fields(value: unknown, path: string): Fields {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Fields)
    : fail(path, "an object");
}

export function list<T>(value: unknown, path: string, item: (value: unknown, path: string) => T): T[] {
  return Array.isArray(value) ? value.map((entry, index) => item(entry, `${path}[${index}]`)) : fail(path, "a list");
}

export function number(value: unknown, path: string): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fail(path, "a number");
}

export function text(value: unknown, path: string): string {
  return typeof value === "string" ? value : fail(path, "a text");
}

function yesNo(value: unknown, path: string): boolean {
  return typeof value === "boolean" ? value : fail(path, "true or false");
}

function indexOf(count: number, things: string) {
  return (value: unknown, path: string): number => {
    const found = number(value, path);
    return Number.isInteger(found) && found >= 0 && found < count ? found : fail(path, `the number of one of the ${count} ${things}`);
  };
}

function nullable<T>(read: (value: unknown, path: string) => T) {
  return (value: unknown, path: string): T | null => (value === null ? null : read(value, path));
}

function oneOf<T extends string>(choices: readonly T[]) {
  return (value: unknown, path: string): T =>
    choices.find((choice) => choice === value) ?? fail(path, `one of ${choices.join(", ")}`);
}

function point(value: unknown, path: string): Point {
  const [x, y] = list(value, path, number);
  return x === undefined || y === undefined ? fail(path, "a point [x, y]") : [x, y];
}

function message(value: unknown, path: string): Message {
  const record = fields(value, path);
  return {
    role: oneOf(["user", "assistant", "harness"] as const)(record.role, `${path}.role`),
    lines: list(record.lines, `${path}.lines`, (line, at) => {
      const parts = fields(line, at);
      return { label: text(parts.label, `${at}.label`), text: text(parts.text, `${at}.text`) };
    }),
  };
}

function find(value: unknown, path: string): Find {
  const record = fields(value, path);
  const use = record.model_use === null ? null : fields(record.model_use, `${path}.model_use`);
  const messages = list(record.messages, `${path}.messages`, message);
  return {
    targetKind: text(record.target_kind, `${path}.target_kind`),
    outcome: oneOf(OUTCOMES)(record.outcome, `${path}.outcome`),
    spl: number(record.spl, `${path}.spl`),
    pathM: number(record.path_m, `${path}.path_m`),
    costUsd: use === null ? null : number(use.cost_usd, `${path}.model_use.cost_usd`),
    messages,
    labels: list(record.labels, `${path}.labels`, (entry, at) => {
      const label = fields(entry, at);
      return {
        area: text(label.area, `${at}.area`),
        kind: text(label.kind, `${at}.kind`),
        message: indexOf(messages.length, "messages of the find")(label.message, `${at}.message`),
      };
    }),
    targets: list(record.targets, `${path}.targets`, point),
  };
}

function thing(value: unknown, path: string): Thing {
  const record = fields(value, path);
  return {
    kind: text(record.kind, `${path}.kind`),
    position: point(record.position, `${path}.position`),
    furniture: yesNo(record.furniture, `${path}.furniture`),
  };
}

function step(trail: readonly Point[], finds: readonly Find[]) {
  return (value: unknown, path: string): Step => {
    const record = fields(value, path);
    const findNumber = indexOf(finds.length, "finds")(record.find, `${path}.find`);
    const messages = finds[findNumber]?.messages.length ?? 0;
    return {
      action: oneOf(ACTIONS)(record.action, `${path}.action`),
      trailIndex: indexOf(trail.length, "points of the trail")(record.trail_index, `${path}.trail_index`),
      place: nullable(text)(record.place, `${path}.place`),
      goal: nullable(point)(record.goal, `${path}.goal`),
      find: findNumber,
      messages: list(record.messages, `${path}.messages`, indexOf(messages, "messages of the find")),
      frontiers: list(record.frontiers, `${path}.frontiers`, (entry, at) => {
        const [x, y, width] = list(entry, at, number);
        return x === undefined || y === undefined || width === undefined
          ? fail(at, "[x, y, width]")
          : { position: [x, y] as const, widthM: width };
      }),
      areas: list(record.areas, `${path}.areas`, (entry, at) => {
        const area = fields(entry, at);
        return { id: text(area.id, `${at}.id`), point: point(area.point, `${at}.point`) };
      }),
      seen: list(record.seen, `${path}.seen`, thing),
    };
  };
}

function scan(trail: readonly Point[]) {
  return (value: unknown, path: string): Scan => {
    const record = fields(value, path);
    return {
      trailIndex: indexOf(trail.length, "points of the trail")(record.trail_index, `${path}.trail_index`),
      cells: list(record.cells, `${path}.cells`, (entry, at) => {
        const [column, row, area] = Array.isArray(entry) ? entry : fail(at, "[column, row, area]");
        return { column: number(column, `${at}[0]`), row: number(row, `${at}[1]`), area: text(area, `${at}[2]`) };
      }),
    };
  };
}

function wall(scans: readonly Scan[]) {
  return (value: unknown, path: string): Wall => {
    const [x1, y1, x2, y2, shownBy] = list(value, path, number);
    return x1 === undefined || y1 === undefined || x2 === undefined || y2 === undefined || shownBy === undefined
      ? fail(path, "[x1, y1, x2, y2, scan]")
      : { from: [x1, y1], to: [x2, y2], scan: indexOf(scans.length, "scans")(shownBy, `${path}[4]`) };
  };
}

function trial(value: unknown, path: string): Trial {
  const record = fields(value, path);
  const trail = list(record.trail, `${path}.trail`, point);
  const scans = list(record.scans, `${path}.scans`, scan(trail));
  const finds = list(record.finds, `${path}.finds`, find);
  const steps = list(record.steps, `${path}.steps`, step(trail, finds));
  return {
    houseIndex: number(record.house_index, `${path}.house_index`),
    searcher: text(record.searcher, `${path}.searcher`),
    repeat: number(record.repeat, `${path}.repeat`),
    keepsNotes: yesNo(record.keeps_notes, `${path}.keeps_notes`),
    trail,
    scans,
    walls: list(record.walls, `${path}.walls`, wall(scans)),
    finds,
    steps: steps.length > 0 ? steps : fail(`${path}.steps`, "a list with at least one step"),
  };
}

export function parse(json: string): Replay {
  let value: unknown;
  try {
    value = JSON.parse(json);
  } catch {
    throw new ReplayError("This file is not JSON, so it is not a replay file.");
  }
  const record = typeof value === "object" && value !== null ? (value as Fields) : {};
  const format = record.replay_format;
  if (format === 1) {
    throw new ReplayError("This is a replay of a run with a given map (format 1). Open it in viewer/replay.html.");
  }
  if (format !== FORMAT) {
    throw new ReplayError(
      `This replay file has format ${String(format)}. This app reads format ${FORMAT}. ` +
        "Make the file again with: uv run poe replay <house file> <out file> <replay file>",
    );
  }
  return {
    cellSizeM: number(record.cell_size_m, "cell_size_m"),
    sightRangeM: number(record.sight_range_m, "sight_range_m"),
    scanRangeM: number(record.scan_range_m, "scan_range_m"),
    trials: list(record.trials, "trials", trial),
  };
}
