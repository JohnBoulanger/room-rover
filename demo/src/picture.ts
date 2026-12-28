// What the 3D scene shows at one moment. Each view of the page (src/views) makes one, and
// scene/world.ts draws it.
import type { Point } from "./home.ts";
import type { Mark } from "./think.ts";

// The part of the screen that stays free of text, in pixels.
export type Area = { left: number; top: number; right: number; bottom: number };

export type CarNow = { at: Point; heading: number; trail: readonly Point[] };

type Shot =
  | { kind: "stage"; area: Area }
  // From above, and always from the same side, as in an old game.
  | { kind: "follow"; at: Point; area: Area; isFlyingIn?: boolean }
  | { kind: "whole home"; area: Area }
  // Slowly round the dog, from the side of the winner.
  | { kind: "cheer"; dog: Point; winner: Point; seconds: number };

export type Picture = {
  // The home, the home with dark parts where `seen` has no square, or only what a laser scanner hits.
  style: "home" | "unseen is dark" | "scan";
  player?: CarNow;
  claude?: CarNow & { looking?: number | undefined };
  dog?: { at: Point; towards: Point; mood: "sits" | "walks" | "is happy" };
  seen?: Uint8Array;
  hits?: readonly Point[];
  marks?: readonly Mark[];
  shot: Shot;
};
