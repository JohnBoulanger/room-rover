import { describe, expect, it } from "vitest";
import { frameTimes, lookSpans, RAMP_S, type Span, speedAt } from "../src/pace.ts";
import { parse } from "../src/replay.ts";
import { buildTimeline } from "../src/timeline.ts";
import demo from "./fixtures/demo-row.json?raw";

const FPS = 30;
const replay = parse(demo);

function demoSpans(): { spans: Span[]; duration: number } {
  const trial = replay.trials[0];
  if (trial === undefined) throw new Error("no trial");
  const timeline = buildTimeline(replay, trial);
  return { spans: lookSpans(trial, timeline), duration: timeline.duration };
}

describe("the pace of a recorded video", () => {
  it("finds the looks of the demo row", () => {
    const { spans } = demoSpans();
    expect(spans.length).toBeGreaterThan(0);
    for (const span of spans) expect(span.end).toBeGreaterThan(span.start);
  });

  it("gives the frames of a recorder with one speed when the look speed is the same", () => {
    const { spans, duration } = demoSpans();
    const times = frameTimes(spans, { speed: 3, lookSpeed: 3 }, FPS, duration);
    expect(times.length).toBe(Math.floor((duration / 3) * FPS) + 1);
    times.forEach((time, frame) => expect(time).toBeCloseTo(Math.min(duration, (frame * 3) / FPS), 9));
  });

  it("plays each look at the look speed and the rest at the speed", () => {
    const { spans, duration } = demoSpans();
    const pace = { speed: 3, lookSpeed: 1 };
    const times = frameTimes(spans, pace, FPS, duration);
    let inLook = 0;
    let away = 0;
    for (let frame = 1; frame < times.length; frame += 1) {
      const before = times[frame - 1] ?? 0;
      const now = times[frame] ?? 0;
      const gap = now - before;
      if (spans.some((span) => before >= span.start && now <= span.end)) {
        expect(gap).toBeCloseTo(1 / FPS, 3);
        inLook += 1;
      } else if (spans.every((span) => now < span.start - RAMP_S || before > span.end + RAMP_S) && now < duration) {
        expect(gap).toBeCloseTo(3 / FPS, 3);
        away += 1;
      }
    }
    expect(inLook).toBeGreaterThan(0);
    expect(away).toBeGreaterThan(0);
  });

  it("starts at 0, never goes back, and ends at the end", () => {
    const { spans, duration } = demoSpans();
    const times = frameTimes(spans, { speed: 3, lookSpeed: 1 }, FPS, duration);
    expect(times[0]).toBe(0);
    for (let frame = 1; frame < times.length; frame += 1) expect(times[frame]).toBeGreaterThan(times[frame - 1] ?? 0);
    expect(times.at(-1)).toBeLessThanOrEqual(duration);
    expect(duration - (times.at(-1) ?? 0)).toBeLessThan(3 / FPS);
  });

  it("makes the video longer by the slower looks and the ramps only", () => {
    const { spans, duration } = demoSpans();
    const looks = spans.reduce((sum, span) => sum + span.end - span.start, 0);
    const times = frameTimes(spans, { speed: 3, lookSpeed: 1 }, FPS, duration);
    const longer = times.length / FPS - duration / 3;
    const slowLooks = looks - looks / 3;
    expect(longer).toBeGreaterThan(slowLooks);
    expect(longer).toBeLessThan(slowLooks + spans.length * 2 * RAMP_S);
  });

  it("changes the speed along a ramp, not in one step", () => {
    const spans = [{ start: 10, end: 11 }];
    const pace = { speed: 3, lookSpeed: 1 };
    expect(speedAt(spans, pace, 10 - RAMP_S - 0.01)).toBe(3);
    expect(speedAt(spans, pace, 10 - RAMP_S / 2)).toBeCloseTo(2, 9);
    expect(speedAt(spans, pace, 10.5)).toBe(1);
    expect(speedAt(spans, pace, 11 + RAMP_S / 2)).toBeCloseTo(2, 9);
    expect(speedAt(spans, pace, 11 + RAMP_S + 0.01)).toBe(3);
  });

  it("refuses a speed of 0", () => {
    expect(() => frameTimes([], { speed: 0, lookSpeed: 1 }, FPS, 10)).toThrow(RangeError);
  });
});
