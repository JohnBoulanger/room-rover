import { describe, expect, it } from "vitest";
import { renderChat } from "../src/chat.ts";
import { type Frame, frameAt } from "../src/frame.ts";
import { renderMap } from "../src/map.ts";
import { parse, type Replay, ReplayError, type Thing, type Trial } from "../src/replay.ts";
import { buildTimeline, MIN_VIEW_M } from "../src/timeline.ts";
import demo from "./fixtures/demo-row.json?raw";

const replay = parse(demo);
const dogReplay = parse(demo.replaceAll("DeskLamp", "Dog"));

function trialOf(searcher: string, source: Replay = replay): Trial {
  const found = source.trials.find((trial) => trial.searcher === searcher);
  if (found === undefined) throw new Error(`The fixture has no trial of ${searcher}.`);
  return found;
}

const model = trialOf("model agent");
const plain = trialOf("nearest place first");
const forgetful: Trial = { ...model, searcher: "model agent, no notes", keepsNotes: false };
const MAP = { width: 816, height: 440 };
const NAME_CALL = /^name_area\(area="([^"]+)", room_kind="([^"]+)"\)$/;

const thingKey = (thing: Thing) => `${thing.kind}@${thing.position.join(",")}`;

function namedSoFar(trial: Trial, frame: Frame): Map<string, string> {
  const earlier = trial.keepsNotes ? trial.finds.slice(0, frame.find).flatMap((find) => find.messages) : [];
  const kinds = new Map<string, string>();
  for (const message of [...earlier, ...frame.messages.map((shown) => shown.message)]) {
    for (const line of message.lines) {
      const call = line.label === "model calls" ? NAME_CALL.exec(line.text) : null;
      if (call?.[1] !== undefined && call[2] !== undefined) kinds.set(call[1].toLowerCase(), call[2]);
    }
  }
  return kinds;
}

interface Box {
  readonly left: number;
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
}

const overlaps = (a: Box, b: Box) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;

function chipAndAreaNames(svg: string): { chip: Box; names: Box[] } {
  const chip = /<g class="chip" transform="translate\(([-\d.]+) ([-\d.]+)\)"><rect width="([\d.]+)" height="([\d.]+)"/.exec(svg);
  if (chip === null) throw new Error("The map has no chip.");
  const [x, y, width, height] = chip.slice(1).map(Number) as [number, number, number, number];
  const names = [...svg.matchAll(/<text class="(area|area-id|area-dim)" x="([-\d.]+)" y="([-\d.]+)">([^<]*)<\/text>/g)].map((match) => {
    const half = ((match[4] ?? "").length * (match[1] === "area-id" ? 5 : 6)) / 2;
    const [textX, textY] = [Number(match[2]), Number(match[3])];
    return { left: textX - half, top: textY - 10, right: textX + half, bottom: textY + 2 };
  });
  return { chip: { left: x, top: y, right: x + width, bottom: y + height }, names };
}

function textBoxes(svg: string, kind: string, charPx: number, anchor: "middle" | "start"): Box[] {
  const pattern = new RegExp(`<text class="${kind}" x="([-\\d.]+)" y="([-\\d.]+)">([^<]*)</text>`, "g");
  return [...svg.matchAll(pattern)].map((match) => {
    const width = (match[3] ?? "").length * charPx;
    const [x, y] = [Number(match[1]), Number(match[2])];
    const left = anchor === "middle" ? x - width / 2 : x;
    return { left, top: y - 10, right: left + width, bottom: y + 2 };
  });
}

function carBox(svg: string): Box {
  const car = /<circle class="car" cx="([-\d.]+)" cy="([-\d.]+)" r="([\d.]+)"/.exec(svg);
  if (car === null) throw new Error("The map has no car.");
  const [x, y, radius] = car.slice(1).map(Number) as [number, number, number];
  return { left: x - radius, top: y - radius, right: x + radius, bottom: y + radius };
}

function crowded(frame: Frame): Frame {
  const around: Thing[] = [];
  for (let dx = -1.5; dx <= 1.5; dx += 0.25) {
    for (let dy = -0.75; dy <= 0.75; dy += 0.25) {
      around.push({ kind: "Dresser", position: [frame.car[0] + dx, frame.car[1] + dy], furniture: true });
    }
  }
  return { ...frame, things: [...frame.things, ...around] };
}

function frames(trial: Trial, source: Replay = replay, every = 0.1): Frame[] {
  const timeline = buildTimeline(source, trial);
  const count = Math.ceil(timeline.duration / every);
  return Array.from({ length: count + 1 }, (_, index) => frameAt(source, trial, timeline, Math.min(index * every, timeline.duration)));
}

const reached = (frame: Frame) => frame.trail.length - 2;
const looksDone = (frame: Frame) => frame.looks.length;

describe("parse", () => {
  it("reads the golden fixture of the demo row", () => {
    expect(replay.trials.map((trial) => trial.searcher)).toEqual(["nearest place first", "model agent"]);
    expect(model.finds.map((find) => find.targetKind)).toEqual(["DeskLamp", "Toaster", "CreditCard"]);
    expect(model.walls.length).toBeGreaterThan(100);
  });

  it("rejects a replay of format 2", () => {
    const old = JSON.stringify({ ...JSON.parse(demo), replay_format: 2 });
    expect(() => parse(old)).toThrow(ReplayError);
    expect(() => parse(old)).toThrow(/format 2/);
  });

  it("sends a replay of format 1 to the other viewer", () => {
    expect(() => parse(JSON.stringify({ replay_format: 1, trials: [] }))).toThrow(/viewer\/replay\.html/);
  });

  it("names the field that is wrong", () => {
    const broken = JSON.parse(demo);
    broken.trials[1].steps[3].action = "fly";
    expect(() => parse(JSON.stringify(broken))).toThrow(/trials\[1\]\.steps\[3\]\.action/);
  });

  it("rejects a file that is not JSON", () => {
    expect(() => parse("not json")).toThrow(ReplayError);
  });

  it("rejects a file whose parts point at a step, a point, a scan, or a message that it does not have", () => {
    const broken = (change: (file: any) => void) => {
      const file = JSON.parse(demo);
      change(file);
      return () => parse(JSON.stringify(file));
    };
    const cases: [(file: any) => void, RegExp][] = [
      [(file) => (file.trials[1].steps = []), /trials\[1\]\.steps/],
      [(file) => (file.trials[1].steps[3].find = 7), /trials\[1\]\.steps\[3\]\.find/],
      [(file) => (file.trials[1].steps[3].trail_index = 9999), /trials\[1\]\.steps\[3\]\.trail_index/],
      [(file) => (file.trials[1].steps[3].messages = [99]), /trials\[1\]\.steps\[3\]\.messages/],
      [(file) => (file.trials[1].scans[0].trail_index = 9999), /trials\[1\]\.scans\[0\]\.trail_index/],
      [(file) => (file.trials[1].walls[0][4] = 999), /trials\[1\]\.walls\[0\]/],
      [(file) => (file.trials[1].finds[0].labels = [{ area: "area_1", kind: "Kitchen", message: 99 }]), /trials\[1\]\.finds\[0\]\.labels\[0\]\.message/],
    ];
    for (const [change, path] of cases) {
      expect(broken(change)).toThrow(ReplayError);
      expect(broken(change)).toThrow(path);
    }
  });
});

describe("the timeline", () => {
  it("gives each step a positive time, in order, with no gap", () => {
    for (const trial of replay.trials) {
      const timeline = buildTimeline(replay, trial);
      expect(timeline.segments).toHaveLength(trial.steps.length);
      timeline.segments.forEach((segment, index) => {
        expect(segment.start).toBeLessThanOrEqual(segment.actionStart);
        expect(segment.actionEnd).toBeGreaterThan(segment.actionStart);
        expect(segment.end).toBeGreaterThanOrEqual(segment.actionEnd);
        expect(segment.start).toBe(timeline.segments[index - 1]?.end ?? 0);
      });
      expect(timeline.duration).toBe(timeline.segments.at(-1)?.end);
    }
  });

  it("holds a message of the model long enough to read it", () => {
    const timeline = buildTimeline(replay, model);
    const first = timeline.segments[1];
    expect(first?.shown.map((entry) => entry.message)).toEqual([1, 2, 3, 4]);
    expect((first?.actionStart ?? 0) - (first?.start ?? 0)).toBeGreaterThanOrEqual(19 / 4);
  });
});

describe("a frame", () => {
  it("knows nothing at the start of find 1: no cell, wall, thing, area kind, or frontier", () => {
    for (const trial of replay.trials) {
      const frame = frameAt(replay, trial, buildTimeline(replay, trial), 0);
      expect(frame.find).toBe(0);
      expect(frame.cells).toEqual([]);
      expect(frame.walls).toEqual([]);
      expect(frame.things).toEqual([]);
      expect(frame.areas).toEqual([]);
      expect(frame.kinds.size).toBe(0);
      expect(frame.frontiers).toEqual([]);
      expect(frame.stats).toEqual({ mappedM2: 0, drivenM: 0, frontiers: 0, things: 0 });
      expect(renderMap(frame, { width: 800, height: 400 })).toContain("Nothing is on the map yet");
    }
  });

  it("shows a wall or a cell only after the car reached the point of its scan", () => {
    for (const trial of [model, plain]) {
      const firstScan = new Map<string, number>();
      trial.scans.forEach((scan) => scan.cells.forEach((cell) => firstScan.set(`${cell.column},${cell.row}`, scan.trailIndex)));
      const early = frames(trial, replay, 0.25).flatMap((frame) => [
        ...frame.walls.filter(({ item }) => reached(frame) < (trial.scans[item.scan]?.trailIndex ?? Infinity)),
        ...frame.cells.filter(({ item }) => reached(frame) < (firstScan.get(`${item.column},${item.row}`) ?? Infinity)),
      ]);
      expect(early).toEqual([]);
    }
  });

  it("shows a thing only after a look returned it", () => {
    for (const trial of [model, plain]) {
      const looks = trial.steps.filter((step) => step.action === "look");
      for (const frame of frames(trial)) {
        const returned = new Set(looks.slice(0, looksDone(frame)).flatMap((look) => look.seen.map((thing) => `${thing.kind}@${thing.position.join(",")}`)));
        for (const thing of frame.things) expect(returned).toContain(`${thing.kind}@${thing.position.join(",")}`);
      }
    }
  });

  it("gives an area its kind only once the message that named it shows", () => {
    for (const trial of [model, forgetful]) {
      for (const frame of frames(trial)) expect(frame.kinds).toEqual(namedSoFar(trial, frame));
    }
  });

  it("forgets the things of earlier finds when the searcher keeps no notes, but keeps the map", () => {
    const timeline = buildTimeline(replay, forgetful);
    for (const frame of frames(forgetful)) {
      const looked = timeline.segments.filter((segment) => {
        const step = forgetful.steps[segment.step];
        return step?.find === frame.find && step.action === "look" && segment.actionEnd <= frame.time;
      });
      const returned = new Set(looked.flatMap((segment) => forgetful.steps[segment.step]?.seen.map(thingKey) ?? []));
      for (const thing of frame.things) expect(returned).toContain(thingKey(thing));
    }
    const third = (timeline.finds[2]?.start ?? 0) + 0.01;
    const forgot = frameAt(replay, forgetful, timeline, third);
    expect(forgot.things).toEqual([]);
    expect(renderMap(forgot, MAP)).not.toContain('class="target"');
    expect(forgot.cells.length).toBeGreaterThan(1000);
    expect(forgot.walls.length).toBeGreaterThan(100);
    const kept = frameAt(replay, model, buildTimeline(replay, model), third);
    expect(kept.things.filter((thing) => thing.kind === "CreditCard")).toHaveLength(1);
  });

  it("shows a tool result only after the action that it belongs to has played", () => {
    const timeline = buildTimeline(replay, model);
    for (const frame of frames(model)) {
      const played = (action: string) =>
        timeline.segments.filter((segment) => {
          const step = model.steps[segment.step];
          return step?.find === frame.find && step.action === action && segment.actionEnd <= frame.time;
        }).length;
      const results = frame.messages.flatMap((shown) => shown.message.lines).filter((line) => line.label.startsWith("tool returns"));
      expect(results.filter((line) => line.text.startsWith("The car sees")).length).toBeLessThanOrEqual(played("look"));
      expect(results.filter((line) => line.text.includes("The car is at")).length).toBeLessThanOrEqual(played("drive"));
    }
  });

  it("keeps an area label on a revealed cell once it has shown", () => {
    for (const trial of replay.trials) {
      const shown = new Set<string>();
      for (const frame of frames(trial, replay, 0.05)) {
        const ids = frame.areas.map((area) => area.id);
        for (const id of shown) expect(ids).toContain(id);
        ids.forEach((id) => shown.add(id));
        const revealed = new Set(frame.cells.map(({ item }) => `${item.column},${item.row}`));
        for (const area of frame.areas) {
          expect(revealed).toContain(`${Math.floor(area.point[0] / replay.cellSizeM)},${Math.floor(area.point[1] / replay.cellSizeM)}`);
        }
      }
      expect(shown.size).toBeGreaterThan(3);
    }
  });

  it("never zooms in closer than about 6 m across", () => {
    for (const frame of frames(model, replay, 0.5)) {
      expect(frame.camera.maxX - frame.camera.minX).toBeGreaterThanOrEqual(MIN_VIEW_M - 1e-9);
      expect(frame.camera.maxY - frame.camera.minY).toBeGreaterThanOrEqual(MIN_VIEW_M - 1e-9);
    }
  });

  it("shows the outcome of a find only after the find has ended", () => {
    const timeline = buildTimeline(replay, model);
    const second = timeline.finds[1]?.start ?? 0;
    const frame = frameAt(replay, model, timeline, second + 0.01);
    expect(frame.find).toBe(1);
    expect(frame.finds.map((find) => find.outcome)).toEqual(["success", null, null]);
  });

  it("shows the true targets of a missed find only after that find has ended", () => {
    const missed: Trial = { ...model, finds: model.finds.map((find, number) => (number === 0 ? { ...find, outcome: "not_found" } : find)) };
    const source: Replay = { ...replay, trials: [missed] };
    const all = frames(missed, source);
    const before = all.filter((frame) => frame.finds[0]?.outcome === null);
    const after = all.filter((frame) => frame.finds[0]?.outcome !== null);
    expect(before.length).toBeGreaterThan(10);
    expect(before.every((frame) => frame.wasHere.length === 0)).toBe(true);
    expect(after.length).toBeGreaterThan(10);
    expect(after.every((frame) => frame.wasHere.map((thing) => thing.position).join() === missed.finds[0]?.targets.join())).toBe(true);
  });

  it("plays the demo row to the end with the whole map and three finds found", () => {
    for (const trial of replay.trials) {
      const timeline = buildTimeline(replay, trial);
      const end = frameAt(replay, trial, timeline, timeline.duration + 5);
      expect(end.time).toBe(timeline.duration);
      expect(end.step).toBe(trial.steps.length - 1);
      expect(end.car).toEqual(trial.trail.at(-1));
      expect(end.cells).toHaveLength(trial.scans.reduce((count, scan) => count + scan.cells.length, 0));
      expect(end.walls).toHaveLength(trial.walls.length);
      expect(end.cells.every((cell) => cell.alpha === 1)).toBe(true);
      expect(end.finds.map((find) => find.outcome)).toEqual(["success", "success", "success"]);
      expect(end.wasHere).toEqual([]);
    }
  });

  it("marks the frontier that the model chose while the car drives to it", () => {
    const chosen = frames(model).flatMap((frame) => frame.frontiers.filter((frontier) => frontier.chosen !== null));
    expect(new Set(chosen.map((frontier) => frontier.chosen))).toEqual(new Set(["Frontier_2", "Frontier_6"]));
  });
});

describe("the conversation", () => {
  it("says plainly that a searcher with no model has no conversation", () => {
    const frame = frameAt(replay, plain, buildTimeline(replay, plain), 10);
    expect(renderChat(frame, plain.searcher)).toContain("is a program with no model");
  });

  it("shows the words of the model up to the playhead, the newest in the accent colour", () => {
    const timeline = buildTimeline(replay, model);
    const frame = frameAt(replay, model, timeline, (timeline.segments[1]?.start ?? 0) + 0.01);
    const html = renderChat(frame, model.searcher);
    expect(html).toContain('class="bubble current">I do not know this home yet.');
    expect(html).toContain('<span class="call">look_around()</span>');
    expect(html).not.toContain("Area_1 has a fridge");
  });

  it("shows the last words of the harness as a note of the harness, not as words of the model", () => {
    const timeline = buildTimeline(replay, model);
    const frame = frameAt(replay, model, timeline, (timeline.finds[1]?.start ?? 0) - 0.01);
    const html = renderChat(frame, model.searcher);
    expect(html).toContain("The harness ended the search after an end tool.");
    expect(html).not.toMatch(/class="bubble[^"]*">The harness ended/);
    expect(html).toContain('class="bubble current">A second look returned DeskLamp_1.');
  });
});

describe("the map", () => {
  it("puts the action chip where it covers no area name", () => {
    const covered = frames(model, replay, 0.25).filter((frame) => {
      const { chip, names } = chipAndAreaNames(renderMap(frame, MAP));
      return names.some((name) => overlaps(chip, name));
    });
    expect(covered.map((frame) => frame.time)).toEqual([]);
  });
  it("keeps each thing name clear of the action chip, the car, and the target name", () => {
    const shown = [...frames(model, replay, 0.25), ...frames(plain, replay, 0.25)];
    const clashes = [...shown, ...shown.map(crowded)].filter((frame) => {
      const svg = renderMap(frame, MAP);
      const taken = [chipAndAreaNames(svg).chip, carBox(svg), ...textBoxes(svg, "target-name", 5, "start")];
      return textBoxes(svg, "thing-name", 4.4, "middle").some((name) => taken.some((box) => overlaps(name, box)));
    });
    expect(clashes.map((frame) => frame.time)).toEqual([]);
  });
});

describe("the dog", () => {
  const dogModel = trialOf("model agent", dogReplay);
  const shown = frames(dogModel, dogReplay, 0.25).filter((frame) => frame.find === 0);
  const firstSeen = shown.findIndex((frame) => frame.things.some((thing) => thing.kind === "Dog"));

  it("shows the cartoon dog on the map only once a look returned it", () => {
    expect(firstSeen).toBeGreaterThan(0);
    const drawn = shown.map((frame) => renderMap(frame, MAP).includes('<g class="dog"'));
    expect(drawn.slice(0, firstSeen)).not.toContain(true);
    expect(drawn.slice(firstSeen)).not.toContain(false);
  });

  it("draws the dog above the car, so the last frame shows it", () => {
    const svg = renderMap(shown[shown.length - 1] as Frame, MAP);
    expect(svg.indexOf('<g class="dog"')).toBeGreaterThan(svg.indexOf('class="car"'));
  });

  it("calls the dog plainly dog in the conversation, the tabs, and the chip, never Dog_1", () => {
    const texts = shown.map((frame) => renderChat(frame, dogModel.searcher) + frame.chip);
    expect(texts.join("")).not.toMatch(/\bDog(_\d+)?\b/);
    expect(texts.join("")).toContain("dog");
    expect(texts.join("")).toContain("report_found(dog)");
  });
});
