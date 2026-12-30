import { describe, expect, it } from "vitest";
import { CELLS } from "../src/grid.ts";
import { distance, HIDING_SPOTS, HOME_DEPTH, HOME_WIDTH } from "../src/home.ts";
import { doesOf, pagesOf, Ride } from "../src/ride.ts";
import { isStandIn } from "../src/run.ts";
import { GAME_RUNS, goodRun, pickRun } from "../src/runs.ts";
import { DT, RUNS, runTo } from "./play.ts";

it("has one search for each hiding spot, at the place of the spot", () => {
  expect(RUNS.map(({ id }) => id).sort()).toEqual(HIDING_SPOTS.map(({ id }) => id).sort());
  for (const { id, at, label } of HIDING_SPOTS) expect([runTo(id).dog, runTo(id).label]).toEqual([at, label]);
});

it("plays all searches that find the dog, and no other", async () => {
  const played = await Promise.all(GAME_RUNS.map((load) => load()));
  expect(played.map(({ id }) => id).sort()).toEqual(RUNS.filter((run) => run.found_at !== null).map(({ id }) => id).sort());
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
    for (const page of pages.slice(0, -1)) expect(page.got).not.toBe("");
    for (const page of pages) expect(page.does).toMatch(/^[A-Z\d].*\.$/);
    for (const { goal, picks } of pages) expect(goal !== undefined).toBe(picks.includes("go_to"));
  });
});

describe("Ride with Claude", () => {
  it("opens on a search that finds the dog, and then goes on to another", async () => {
    const good = await goodRun();
    expect(good.found_at).not.toBeNull();
    for (let i = 0; i < 40; i++) {
      await goodRun();
      expect((await pickRun()).id).not.toBe(good.id);
    }
  });

  it("plays to the end by itself and stops there", () => {
    const ride = new Ride(runTo("table"));
    for (let i = 0; i < 300 / DT && ride.isPlaying; i++) ride.step(DT, false);
    expect(ride.index).toBe(ride.pages.length - 1);
    expect(distance(ride.at, ride.run.dog)).toBeLessThan(1.1);
  });

  it("shows the same map for a step from both sides", () => {
    const [on, back] = [new Ride(runTo("table")), new Ride(runTo("table"))];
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

  it("keeps the reason for a drive on the page until the car is there", () => {
    const ride = new Ride(runTo("table"));
    ride.goTo(1);
    ride.goTo(2);
    expect(ride.shown).toBe(ride.pages[1]);
    for (let i = 0; i < 6 / DT; i++) ride.step(DT, true);
    expect(ride.shown).toBe(ride.page);
  });

  it("says in plain words what Claude does", () => {
    const calls = [{ tool: "go_to", input: { place: "ShelvingUnit_1" } }, { tool: "look_around", input: {} }];
    expect(doesOf(calls)).toBe("Drives to shelving unit 1, then looks around.");
  });

  it("stays inside its steps", () => {
    const ride = new Ride(runTo("table"));
    ride.goTo(-1);
    expect(ride.index).toBe(0);
    ride.goTo(999);
    expect(ride.index).toBe(ride.pages.length - 1);
  });
});
