import { describe, expect, it } from "vitest";
import { CELLS, centreOf, hasClearLine, isAtTheDog, isFree, shortestWay } from "../src/grid.ts";
import { distance, HIDING_SPOTS, PLAYER_START, roomAt, ROOMS, type Spot } from "../src/home.ts";
import { placeToShow } from "../src/found.ts";
import { carSees, isInPlainView } from "../src/shapes.ts";
import { another } from "../src/runs.ts";

const FREE = Array.from({ length: CELLS }, (_, cell) => centreOf(cell)).filter(isFree);
// The part of its room from which a car sees the dog. Spots in plain view are too easy.
const MOST_IN_VIEW = 0.55;
const MOST_ON_AVERAGE = 0.35;
const partInView = ({ at }: Spot): number => {
  const room = FREE.filter((point) => roomAt(point) === roomAt(at));
  return room.filter((point) => carSees(point, at)).length / room.length;
};

describe("the hiding spots", () => {
  it("are 16 places in 11 rooms", () => {
    expect(new Set(HIDING_SPOTS.map(({ id }) => id)).size).toBe(16);
    expect(ROOMS).toHaveLength(11);
  });

  it.each(HIDING_SPOTS)("$id can be reached and is well hidden", (spot) => {
    const { at } = spot;
    expect(shortestWay(PLAYER_START, (point) => isAtTheDog(point, at))).toBeDefined();
    expect(carSees(PLAYER_START, at)).toBe(false);
    expect(partInView(spot)).toBeLessThan(MOST_IN_VIEW);
  });

  it.each(HIDING_SPOTS)("$id has a place near it where you see all of the dog", ({ at }) => {
    const winner = shortestWay(PLAYER_START, (point) => isAtTheDog(point, at))!.at(-1)!;
    const place = placeToShow(at, [winner]);
    expect(isInPlainView(place)).toBe(true);
    expect(distance(place, at)).toBeLessThan(3);
    expect(distance(place, winner)).toBeGreaterThan(0.9);
  });

  it("are hidden from most of their rooms", () => {
    const sum = HIDING_SPOTS.reduce((total, spot) => total + partInView(spot), 0);
    expect(sum / HIDING_SPOTS.length).toBeLessThan(MOST_ON_AVERAGE);
  });

  it("never come twice in a row", () => {
    for (const last of HIDING_SPOTS) {
      for (const chance of [0, 0.3, 0.7, 0.999]) expect(another(HIDING_SPOTS, last, chance)).not.toBe(last);
    }
  });
});

it("a wall ends the view, and a dog behind a wall is not found", () => {
  const [hall, study] = [PLAYER_START, HIDING_SPOTS.find(({ id }) => id === "study")!.at];
  expect(hasClearLine(hall, study)).toBe(false);
  expect(isAtTheDog(hall, study)).toBe(false);
  expect(distance(hall, study)).toBeGreaterThan(1.6);
});
