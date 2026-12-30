import { describe, expect, it } from "vitest";
import devlog from "../../docs/devlog.md?raw";
import readme from "../../README.md?raw";
import { Scene, STOPS } from "../src/explain.ts";
import { distance } from "../src/home.ts";
import { DT } from "./play.ts";

describe.each(STOPS)("the stop $title", (stop) => {
  it("shows only measured numbers", () => {
    const words = [stop.title, stop.text, ...stop.signs.map((sign) => sign.words)].join(" ");
    for (const [number] of words.matchAll(/\d+(\.\d+)?/g)) expect(`${readme}\n${devlog}`).toContain(number);
  });

  it("shows its signs one after the other, and the rover arrives", () => {
    const scene = new Scene(stop);
    expect(scene.signs).toHaveLength(0);
    for (let i = 0; i < 20 / DT; i++) scene.step(DT, false);
    expect(scene.signs).toHaveLength(stop.signs.length);
    if (stop.way) expect(distance(scene.at!, stop.way.to)).toBeLessThan(0.5);
  });

  it("is at its end at once for a visitor who wants no movement", () => {
    const scene = new Scene(stop);
    scene.step(DT, true);
    expect(scene.signs).toHaveLength(stop.signs.length);
    if (stop.way) expect(distance(scene.at!, stop.way.to)).toBeLessThan(0.5);
  });
});

it("the mistake has the distance of the real test", () => {
  const { dog, way } = STOPS[2]!;
  expect(distance(way!.from, dog!)).toBeCloseTo(2.23, 2);
});

it("the stacks count what the text says", () => {
  const { stacks, text } = STOPS[3]!;
  for (const { count } of stacks!) expect(text).toContain(`${count} times`);
});
