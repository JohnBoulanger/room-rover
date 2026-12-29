import { describe, expect, it } from "vitest";
import { DRIVEWAY, FRONT_PATH, GARDEN_BLOCKS, isIndoors, PORCH, STREET } from "../src/garden.ts";
import { type Box, roomAt } from "../src/home.ts";
import { CLAUDE_COLOUR, GARDEN, PLAYER_COLOUR } from "../src/look.ts";

const channels = (colour: string): number[] => [1, 3, 5].map((at) => parseInt(colour.slice(at, at + 2), 16));
const apart = (a: string, b: string): number => Math.hypot(...channels(a).map((value, i) => value - channels(b)[i]!));
const isOver = ({ x0, y0, x1, y1 }: { x0: number; y0: number; x1: number; y1: number }, [left, top, right, bottom]: Box): boolean =>
  x0 < right && x1 > left && y0 < bottom && y1 > top;

describe("the garden", () => {
  it("never has the colour of a car", () => {
    for (const [name, colour] of Object.entries(GARDEN)) {
      expect(apart(colour, PLAYER_COLOUR), name).toBeGreaterThan(75);
      expect(apart(colour, CLAUDE_COLOUR), name).toBeGreaterThan(75);
    }
  });

  it("has nothing inside the house", () => {
    expect(GARDEN_BLOCKS.filter(isIndoors)).toEqual([]);
  });

  it("has a porch against the house, and a free way from it to the street", () => {
    expect(roomAt([(PORCH[0] + PORCH[2]) / 2, PORCH[1] - 0.4])?.id).toBe("laundry");
    expect(FRONT_PATH[1]).toBe(PORCH[3]);
    const tall = GARDEN_BLOCKS.filter(({ z1 }) => z1 > 0.2);
    expect(tall.filter((block) => isOver(block, FRONT_PATH))).toEqual([]);
    expect(tall.filter((block) => isOver(block, STREET))).toEqual([]);
  });

  it("has only the car of the family on the driveway", () => {
    const tints = GARDEN_BLOCKS.filter((block) => block.z1 > 0.2 && isOver(block, DRIVEWAY)).map(({ tint }) => tint);
    expect(new Set(tints)).toEqual(new Set(["tyre", "carPaint", "glass", "white"]));
  });
});
