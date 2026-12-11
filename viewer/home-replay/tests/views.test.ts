import { describe, expect, it } from "vitest";
import { carAt } from "../src/frame.ts";
import { parse, ReplayError, type Trial } from "../src/replay.ts";
import { buildTimeline } from "../src/timeline.ts";
import { parseViews, shotAt, viewsOfTrial } from "../src/views.ts";
import demo from "./fixtures/demo-row.json?raw";
import demoViews from "./fixtures/demo-views.json?raw";

const replay = parse(demo);
const views = parseViews(demoViews);
const STEP_S = 0.05;

function times(duration: number): number[] {
  return Array.from({ length: Math.floor(duration / STEP_S) + 1 }, (_, index) => index * STEP_S);
}

function eachTrial(check: (trial: Trial, index: number) => void): void {
  replay.trials.forEach((trial, index) => check(trial, index));
}

describe("the camera views of a replay", () => {
  it("has the views of each row of the demo, made for its trail", () => {
    eachTrial((trial, index) => {
      const own = viewsOfTrial(views, index, trial);
      expect(own?.trailLength).toBe(trial.trail.length);
    });
  });

  it("never shows a drive frame from more than half a spacing away from the car", () => {
    eachTrial((trial, index) => {
      const own = viewsOfTrial(views, index, trial);
      if (own === null) throw new Error("no views");
      const timeline = buildTimeline(replay, trial);
      for (const time of times(timeline.duration)) {
        const shot = shotAt(own, trial, timeline, time);
        if (shot.turnDeg === null) {
          expect(Math.abs(shot.alongM - carAt(trial, timeline, time).drivenM)).toBeLessThanOrEqual(own.spacingM / 2 + 1e-9);
        }
      }
    });
  });

  it("turns one full circle at the point of each look, and only during the look", () => {
    eachTrial((trial, index) => {
      const own = viewsOfTrial(views, index, trial);
      if (own === null) throw new Error("no views");
      const timeline = buildTimeline(replay, trial);
      timeline.segments.forEach((segment) => {
        const step = trial.steps[segment.step];
        const during = times(timeline.duration).filter((time) => time >= segment.actionStart && time < segment.actionEnd);
        const turns = during.map((time) => shotAt(own, trial, timeline, time).turnDeg);
        if (step?.action !== "look") {
          expect(turns.every((turn) => turn === null)).toBe(true);
          return;
        }
        const numbers = turns.filter((turn): turn is number => turn !== null);
        expect(numbers.length).toBe(during.length);
        expect(shotAt(own, trial, timeline, segment.actionStart).turnDeg).toBe(0);
        expect(numbers[0]).toBeLessThanOrEqual(15);
        expect(Math.max(...numbers)).toBeGreaterThanOrEqual(300);
        const unwrapped = numbers.slice(0, -1).every((turn, at) => (numbers[at + 1] ?? 0) >= turn);
        expect(unwrapped || numbers.at(-1) === 0).toBe(true);
        const image = shotAt(own, trial, timeline, segment.actionStart).image;
        const look = own.looks.find((entry) => entry.trailIndex === step.trailIndex);
        expect(look?.shots.map((shot) => shot.image)).toContain(image);
      });
    });
  });

  it("refuses the views of another row", () => {
    const model = replay.trials[1];
    if (model === undefined) throw new Error("no model row");
    const other = { ...model, trail: model.trail.slice(1) };
    expect(() => viewsOfTrial(views, 1, other)).toThrow(ReplayError);
    expect(viewsOfTrial(views, 9, model)).toBeNull();
  });

  it("rejects a file of another format or with no drive shot", () => {
    expect(() => parseViews("{}")).toThrow(/format 1/);
    const empty = JSON.parse(demoViews) as { trials: { drive: unknown[] }[] };
    const first = empty.trials[0];
    if (first !== undefined) first.drive = [];
    expect(() => parseViews(JSON.stringify(empty))).toThrow(/at least one shot/);
  });
});
