import { describe, expect, it } from "vitest";
import devlog from "../../docs/devlog.md?raw";
import readme from "../../README.md?raw";
import { isFree } from "../src/grid.ts";
import { distance, roomAt, ROOMS } from "../src/home.ts";
import { towards } from "../src/player.ts";
import { openPlaceOf, ORDER, STOPS, Tour } from "../src/tour.ts";
import { DT } from "./play.ts";

describe("the house tour", () => {
  it("has one stop for each room", () => {
    expect([...ORDER].sort()).toEqual(ROOMS.map(({ id }) => id).sort());
  });

  it.each(ORDER)("shows only measured numbers in the %s", (room) => {
    for (const { value } of (STOPS[room].charts ?? []).flatMap(({ bars }) => bars)) {
      expect(`${readme}\n${devlog}`).toContain(String(value));
    }
  });

  it.each(ORDER)("stops on open floor in the %s", (room) => {
    const place = openPlaceOf(room);
    expect(roomAt(place)?.id).toBe(room);
    expect(isFree(place)).toBe(true);
  });

  it("goes through all rooms with the button, and the dog keeps up", () => {
    const tour = new Tour();
    for (const room of ORDER.slice(1)) {
      tour.goToNext();
      for (let i = 0; i < 30 / DT && (tour.room !== room || tour.player.speed > 0.01); i++) tour.step(DT, undefined);
      expect(tour.room).toBe(room);
      expect(distance(tour.dog, tour.player.at)).toBeLessThan(1.2);
    }
    expect(tour.isDone).toBe(true);
  });

  it("gives the car back as soon as you drive", () => {
    const tour = new Tour();
    tour.goToNext();
    tour.step(DT, towards([-1, 0], 1));
    const { at } = tour.player;
    for (let i = 0; i < 2 / DT; i++) tour.step(DT, undefined);
    expect(distance(at, tour.player.at)).toBeLessThan(0.5);
  });
});
