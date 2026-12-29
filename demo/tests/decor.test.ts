import { describe, expect, it } from "vitest";
import { RUGS, SMALL_THINGS } from "../src/decor.ts";
import { isFree } from "../src/grid.ts";
import { distance, footprint, FURNITURE, HIDING_SPOTS, type Point, roomAt } from "../src/home.ts";
import { CLAUDE_COLOUR, HOUSE, PLAYER_COLOUR, ROOM_LOOKS, TINTS } from "../src/look.ts";

const channels = (colour: string): number[] => [1, 3, 5].map((at) => parseInt(colour.slice(at, at + 2), 16));
const apart = (a: string, b: string): number => Math.hypot(...channels(a).map((value, i) => value - channels(b)[i]!));
const isGrey = (colour: string): boolean => Math.max(...channels(colour)) - Math.min(...channels(colour)) < 40;

describe("the colours of the furniture", () => {
  const colours = [...Object.values(TINTS), ...Object.values(ROOM_LOOKS).flatMap(({ pop, popLight, rug }) => [pop, popLight, rug])];

  it("are never the colour of a car", () => {
    for (const colour of colours) {
      expect(apart(colour, PLAYER_COLOUR), colour).toBeGreaterThan(75);
      expect(apart(colour, CLAUDE_COLOUR), colour).toBeGreaterThan(75);
    }
  });

  it("give rooms next to each other different accents, and stand out from the walls", () => {
    const pops = Object.values(ROOM_LOOKS).map(({ pop }) => pop);
    expect(new Set(pops).size).toBeGreaterThanOrEqual(8);
    for (const pop of pops) {
      expect(isGrey(pop), pop).toBe(false);
      expect(apart(pop, HOUSE.paint), pop).toBeGreaterThan(75);
    }
  });
});

describe("the small things", () => {
  const isOn = ([x, y]: Point): boolean =>
    FURNITURE.map(footprint).some(([left, top, right, bottom]) => x >= left && x <= right && y >= top && y <= bottom);

  it("are in every room", () => {
    const rooms = SMALL_THINGS.map(({ x, y }) => roomAt([x, y])?.id);
    expect(new Set(rooms).size).toBe(11);
    expect(new Set(RUGS.map(({ room }) => room)).size).toBe(11);
  });

  it("lie on furniture, or on floor where no car drives", () => {
    for (const { x, y, z } of SMALL_THINGS) {
      expect(z).toBeGreaterThanOrEqual(0);
      if (z > 0.2) expect(isOn([x, y]), `${x}, ${y}, ${z}`).toBe(true);
      else expect(isFree([x, y]), `${x}, ${y}`).toBe(false);
    }
  });

  it("on the floor do not cover the dog", () => {
    for (const { x, y } of SMALL_THINGS.filter(({ z }) => z < 0.2)) {
      for (const { id, at } of HIDING_SPOTS) expect(distance([x, y], at), id).toBeGreaterThan(0.6);
    }
  });

  it("rugs stay inside their room", () => {
    for (const { room, box: [left, top, right, bottom] } of RUGS) {
      expect(roomAt([left, top])?.id).toBe(room);
      expect(roomAt([right, bottom])?.id).toBe(room);
    }
  });
});
