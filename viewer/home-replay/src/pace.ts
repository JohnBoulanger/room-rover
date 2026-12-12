/**
 * The pace of a recorded video: which replay time each video frame shows.
 *
 * A video plays the replay at `speed`, for example 3 times, but each look of the car turns at
 * `lookSpeed`, for example 1 time, so the camera views of the turn do not blur. The speed
 * changes along a ramp of `RAMP_S` replay seconds before and after each look, so the car slows
 * down into a look and speeds up out of it. With `lookSpeed` equal to `speed`, frame k shows
 * the replay at k * speed / fps seconds, as a recorder with one speed does.
 */
import type { Trial } from "./replay.ts";
import type { Timeline } from "./timeline.ts";

export const RAMP_S = 0.4;
const STEP_S = 0.001;

export interface Pace {
  readonly speed: number;
  readonly lookSpeed: number;
}

export interface Span {
  readonly start: number;
  readonly end: number;
}

export function lookSpans(trial: Trial, timeline: Timeline): Span[] {
  return timeline.segments
    .filter((segment) => trial.steps[segment.step]?.action === "look" && segment.actionEnd > segment.actionStart)
    .map((segment) => ({ start: segment.actionStart, end: segment.actionEnd }));
}

function lookWeight(spans: readonly Span[], time: number): number {
  let weight = 0;
  for (const span of spans) {
    if (time >= span.start && time <= span.end) return 1;
    if (time < span.start) weight = Math.max(weight, 1 - (span.start - time) / RAMP_S);
    else weight = Math.max(weight, 1 - (time - span.end) / RAMP_S);
  }
  return weight;
}

/** The speed of the video at a replay time, between `pace.speed` and `pace.lookSpeed`. */
export function speedAt(spans: readonly Span[], pace: Pace, time: number): number {
  return pace.speed + (pace.lookSpeed - pace.speed) * lookWeight(spans, time);
}

/** The replay time of each video frame from 0 to `end`, at `fps` frames each second of video. */
export function frameTimes(spans: readonly Span[], pace: Pace, fps: number, end: number): number[] {
  if (!(pace.speed > 0 && pace.lookSpeed > 0 && fps > 0)) throw new RangeError("The speeds and the frame rate must be more than 0.");
  if (pace.lookSpeed === pace.speed) {
    return Array.from({ length: Math.floor((end / pace.speed) * fps) + 1 }, (_, frame) => Math.min(end, (frame * pace.speed) / fps));
  }
  const times = [0];
  let video = 0;
  for (let time = 0; time < end; time += STEP_S) {
    const step = Math.min(STEP_S, end - time);
    video += step / speedAt(spans, pace, time + step / 2);
    while (video >= times.length / fps) {
      const over = (video - times.length / fps) * speedAt(spans, pace, time + step);
      times.push(Math.min(end, time + step - over));
    }
  }
  return times;
}
