import { describe, expect, it } from "vitest";
import { CELLS } from "../src/grid.ts";
import { HIDING_SPOTS, HOME_DEPTH, HOME_WIDTH } from "../src/home.ts";
import { isStandIn } from "../src/run.ts";
import { pagesOf, Think } from "../src/think.ts";
import { DT, RUNS, runTo } from "./play.ts";

it("has one search for each hiding spot, at the place of the spot", () => {
  expect(RUNS.map(({ id }) => id).sort()).toEqual(HIDING_SPOTS.map(({ id }) => id).sort());
  for (const { id, at, label } of HIDING_SPOTS) expect([runTo(id).dog, runTo(id).label]).toEqual([at, label]);
});

describe.each(RUNS)("the search $id", (run) => {
  it("stays on the map", () => {
    for (const [x, y] of run.trail) expect(x > 0 && x < HOME_WIDTH && y > 0 && y < HOME_DEPTH).toBe(true);
    for (const { cells } of run.scans) for (const cell of cells) expect(cell >= 0 && cell < CELLS).toBe(true);
  });

  it("says in its first words when a simple program stands in for Claude", () => {
    if (isStandIn(run)) expect(run.steps[0]!.say).toContain("simple program");
  });

  it("has a page for each step, with what the model read, and one for the end", () => {
    const pages = pagesOf(run);
    expect(pages).toHaveLength(run.steps.length + 1);
    expect(pages[0]!.got).toContain("Find: Dog");
    for (const page of pages) expect(page.got).not.toBe("");
    for (const { marks } of pages) expect(marks.filter((mark) => mark.isPicked).length).toBeLessThanOrEqual(1);
  });
});

describe("Watch Claude think", () => {
  it("plays to the end by itself and stops there", () => {
    const think = new Think(runTo("table"));
    for (let i = 0; i < 300 / DT && think.isPlaying; i++) think.step(DT, false);
    expect(think.index).toBe(think.pages.length - 1);
    expect(think.at).toEqual(think.run.trail.at(-1));
  });

  it("shows the same map for a step from both sides", () => {
    const [on, back] = [new Think(runTo("table")), new Think(runTo("table"))];
    on.isPlaying = false;
    for (const page of [1, 2, 3]) {
      on.goTo(page);
      for (let i = 0; i < 4 / DT; i++) on.step(DT, false);
    }
    back.goTo(7);
    back.goTo(3);
    expect(back.at).toEqual(on.at);
    expect([...back.seen]).toEqual([...on.seen]);
  });

  it("stays inside its steps", () => {
    const think = new Think(runTo("table"));
    think.goTo(-1);
    expect(think.index).toBe(0);
    think.goTo(999);
    expect(think.index).toBe(think.pages.length - 1);
  });
});
