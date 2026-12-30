// What the 3D scene shows at one moment. Each view of the page (src/views) makes one, and
// scene/world.ts draws it.
import type { Point } from "./home.ts";

// The part of the screen that stays free of text, in pixels.
export type Area = { left: number; top: number; right: number; bottom: number };

export type CarNow = { at: Point; heading: number; trail: readonly Point[] };

type Shot =
  // `at` is in the middle of the area, and `high` metres fit in its height. Without `high`, the view has
  // the size of a race, which is the same whatever covers the page.
  | { kind: "near"; at: Point; area: Area; high?: number; isCar?: boolean }
  // `isFromTown` has the angle of the town on my website, where a visitor may come from.
  | { kind: "whole home"; area: Area; isFromTown?: true };

export type Picture = {
  // The home, the home with dark parts where `seen` has no square, or only what a laser scanner hits.
  style: "home" | "unseen is dark" | "scan";
  player?: CarNow;
  claude?: CarNow & { looking?: number | undefined };
  // A dog that is hiding does not show through furniture.
  dog?: { at: Point; towards: Point; mood: "sits" | "jumps" | "is happy"; high?: number; isHiding?: true };
  seen?: Uint8Array;
  hits?: readonly Point[];
  goal?: Point | undefined;
  // Two stacks of boxes on the floor that count something, for the page about the project.
  stacks?: readonly Stack[];
  shot: Shot;
};
export type Stack = { at: Point; count: number; who: "claude" | "program" };
