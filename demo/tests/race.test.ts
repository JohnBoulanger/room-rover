import { describe, expect, it } from "vitest";
import { driveOfKeys, driveOfStick } from "../src/controls.ts";
import { distance, HIDING_SPOTS, PLAYER_START } from "../src/home.ts";
import { PlayerCar } from "../src/player.ts";
import { Race } from "../src/race.ts";
import { DT, driverTo, RUNS, runTo } from "./play.ts";

function start(id: string): Race {
  const race = new Race(runTo(id));
  while (race.phase === "count") race.step(DT, undefined);
  return race;
}

describe("the controls", () => {
  it("go the way that you push on the screen, which is turned from the map by 45 degrees", () => {
    const car = new PlayerCar();
    for (let i = 0; i < 20; i++) car.step(DT, driveOfKeys(["ArrowLeft"]));
    const [dx, dy] = [car.at[0] - PLAYER_START[0], car.at[1] - PLAYER_START[1]];
    expect(dx).toBeLessThan(-0.3);
    expect(dy).toBeGreaterThan(0.3);
    expect(driveOfKeys(["ArrowUp"])!.heading).toBeCloseTo((-3 * Math.PI) / 4);
    expect(driveOfStick([100, 0])!.heading).toBeCloseTo(-Math.PI / 4);
  });

  it("join two keys, and two opposite keys do nothing", () => {
    expect(driveOfKeys(["ArrowUp", "ArrowRight"])!.heading).toBeCloseTo(-Math.PI / 2);
    expect(driveOfKeys(["w", "d"])).toEqual(driveOfKeys(["ArrowUp", "ArrowRight"]));
    expect(driveOfKeys(["ArrowUp", "ArrowDown"])).toBeUndefined();
    expect(driveOfKeys([])).toBeUndefined();
  });

  it("drive slower with a short pull of the stick, and not at all with a tiny one", () => {
    expect(driveOfStick([2, 2])).toBeUndefined();
    expect(driveOfStick([28, 0])!.part).toBeCloseTo(0.5);
    expect(driveOfStick([500, 0])!.part).toBe(1);
  });
});

describe("a race", () => {
  it("begins after the count, and nobody moves before", () => {
    const race = new Race(runTo("sofa"));
    race.step(0.5, driveOfKeys(["ArrowLeft"]));
    expect([race.phase, race.count, race.player.driven]).toEqual(["count", 3, 0]);
  });

  it.each(HIDING_SPOTS)("can be won: $id", ({ id }) => {
    const race = start(id);
    const drive = driverTo(race.player, race.dog);
    for (let i = 0; i < 60 / DT && race.phase === "race"; i++) race.step(DT, drive());
    expect(race.winner).toBe("you");
    expect(race.showsTheDog).toBe(true);
  });

  it.each(RUNS)("is lost to a run that finds him when you stand still: $id", (run) => {
    const race = start(run.id);
    for (let i = 0; i < 600 / DT && race.phase === "race" && !race.claude.hasGivenUp; i++) race.step(DT, undefined);
    expect(race.winner).toBe(run.found_at === null ? undefined : "claude");
    expect(race.claude.hasGivenUp).toBe(run.found_at === null);
  });

  it("shows the dog only when your car sees him", () => {
    const race = start("sofa");
    const drive = driverTo(race.player, race.dog);
    expect(race.showsTheDog).toBe(false);
    while (!race.showsTheDog && race.phase === "race") race.step(DT, drive());
    expect(distance(race.player.at, race.dog)).toBeLessThan(8);
  });
});
