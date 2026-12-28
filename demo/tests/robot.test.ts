import { describe, expect, it } from "vitest";
import { cellAt, hasClearLine } from "../src/grid.ts";
import { distance, HIDING_SPOTS, PLAYER_START } from "../src/home.ts";
import { RANGE_M, reachOf, scanFrom } from "../src/lidar.ts";
import { CAMERA_M, RobotSearch } from "../src/robot.ts";
import { DT, driverTo } from "./play.ts";

describe("the laser scanner", () => {
  it("measures the distance to a box, and misses a box behind it", () => {
    expect(reachOf([0, 0], 1, 0.0001, [2, -1, 3, 1])).toBeCloseTo(2);
    expect(reachOf([0, 0], -1, 0.0001, [2, -1, 3, 1])).toBe(Infinity);
  });

  it("sees no farther than 6 m and not through walls", () => {
    const { cells, hits } = scanFrom(PLAYER_START);
    for (const hit of hits) expect(distance(PLAYER_START, hit)).toBeLessThanOrEqual(RANGE_M);
    const behindWalls = HIDING_SPOTS.filter(({ at }) => !hasClearLine(PLAYER_START, at));
    expect(behindWalls.length).toBeGreaterThan(10);
    for (const { at } of behindWalls) expect(cells.has(cellAt(at)!)).toBe(false);
  });
});

it.each(HIDING_SPOTS)("the robot search finds $id, and the camera shows him only from near", (spot) => {
  const search = new RobotSearch(spot);
  const drive = driverTo(search.player, spot.at);
  const before = search.mapped;
  for (let i = 0; i < 60 / DT && !search.isFound; i++) {
    const wasSeen = search.seesTheDog;
    search.step(DT, drive());
    if (!wasSeen && search.seesTheDog) expect(distance(search.player.at, spot.at)).toBeLessThan(CAMERA_M);
  }
  expect(search.isFound).toBe(true);
  expect(search.mapped).toBeGreaterThan(before);
  expect(search.mapped).toBeLessThan(1);
});
