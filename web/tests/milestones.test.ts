import { describe, expect, it } from "vitest";
import { milestones } from "../src/data/milestones";
import { isRealIsoDay } from "./content-files";

describe("milestones", () => {
  it("have unique ids", () => {
    const ids = milestones.map((milestone) => milestone.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it("have real ISO due dates", () => {
    for (const milestone of milestones) {
      expect(isRealIsoDay(milestone.due), milestone.id).toBe(true);
    }
  });

  it("have due dates in ascending order", () => {
    const dues = milestones.map((milestone) => milestone.due);
    expect(dues).toEqual([...dues].sort());
  });

  it("have at most one active milestone", () => {
    const active = milestones.filter(
      (milestone) => milestone.status === "active",
    );
    expect(active.length).toBeLessThanOrEqual(1);
  });
});
