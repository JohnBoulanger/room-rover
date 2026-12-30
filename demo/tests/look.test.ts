import { describe, expect, it } from "vitest";
import { ROOMS } from "../src/home.ts";
import { CLAUDE_COLOUR, GARDEN, PAINT, PLAYER_COLOUR, ROOM_LOOKS } from "../src/look.ts";

const channels = (colour: string): number[] => [1, 3, 5].map((at) => parseInt(colour.slice(at, at + 2), 16));
const apart = (a: string, b: string): number => Math.hypot(...channels(a).map((value, i) => value - channels(b)[i]!));

describe("the colours", () => {
  it("of the house and the garden are never the colour of a car", () => {
    const rooms = Object.values(ROOM_LOOKS).flatMap(({ wall, floor, rug }) => [wall, ...floor.colours, ...rug]);
    for (const colour of [...Object.values(PAINT), ...Object.values(GARDEN), ...rooms]) {
      expect(apart(colour, PLAYER_COLOUR), colour).toBeGreaterThan(74);
      expect(apart(colour, CLAUDE_COLOUR), colour).toBeGreaterThan(74);
    }
  });

  it("give rooms next to each other different accents", () => {
    for (const { id, box: [left, top, right, bottom] } of ROOMS) {
      const next = ROOMS.filter(({ id: other, box: [l, t, r, b] }) => other !== id && l <= right && r >= left && t <= bottom && b >= top);
      expect(next.length).toBeGreaterThan(0);
      for (const other of next) expect(ROOM_LOOKS[other.id].pop, `${id} and ${other.id}`).not.toBe(ROOM_LOOKS[id].pop);
    }
  });
});
