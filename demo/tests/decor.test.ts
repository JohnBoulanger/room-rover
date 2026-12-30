import { expect, it } from "vitest";
import { FLOOR_THINGS, RUGS } from "../src/decor.ts";
import { isFree } from "../src/grid.ts";
import { distance, HIDING_SPOTS, roomAt } from "../src/home.ts";

it("the small things lie where no car drives, and do not cover the dog", () => {
  for (const { kind, at } of FLOOR_THINGS) {
    expect(isFree(at), `${kind} ${at}`).toBe(false);
    for (const spot of HIDING_SPOTS) expect(distance(at, spot.at), spot.id).toBeGreaterThan(0.6);
  }
});

it("every room has a rug that stays inside it", () => {
  expect(new Set(RUGS.map(({ room }) => room)).size).toBe(11);
  for (const { room, box: [left, top, right, bottom] } of RUGS) {
    expect(roomAt([left, top])?.id).toBe(room);
    expect(roomAt([right, bottom])?.id).toBe(room);
  }
});
