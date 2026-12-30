// The rugs, and the small things on the floor. They are only for the eye. The cars drive over the rugs,
// and the other things lie where no car drives. Claude never hears of any of this.
import type { Box, Point, RoomId } from "./home.ts";
import type { Paint } from "./look.ts";

export type Rug = { room: RoomId; box: Box; look: "stars" | "diamonds" };
export type FloorThing = { kind: "food" | "water" | "ball" | "shoes"; at: Point; paint: Paint };

export const RUGS: readonly Rug[] = [
  { room: "living", box: [2, 1.35, 4.95, 3.7], look: "stars" },
  { room: "kitchen", box: [11, 1.3, 13.4, 2.1], look: "diamonds" },
  { room: "dining", box: [17.1, 1.55, 20.05, 5.4], look: "stars" },
  { room: "bed", box: [24.9, 1.7, 27.6, 4.7], look: "stars" },
  { room: "hall", box: [9, 8.65, 21, 9.45], look: "diamonds" },
  { room: "den", box: [0.95, 10.75, 2.95, 13.05], look: "stars" },
  { room: "bath", box: [7.95, 13.15, 9.05, 13.8], look: "diamonds" },
  { room: "study", box: [12.2, 11.9, 14.85, 14.4], look: "stars" },
  { room: "laundry", box: [17.25, 12.7, 18.45, 13.35], look: "diamonds" },
  { room: "music", box: [21.1, 13.8, 23.45, 15.75], look: "stars" },
  { room: "spare", box: [25.2, 11.4, 27.2, 13.95], look: "stars" },
];

export const FLOOR_THINGS: readonly FloorThing[] = [
  { kind: "food", at: [14.28, 0.28], paint: "blue" },
  { kind: "water", at: [14.28, 0.62], paint: "steel" },
  { kind: "ball", at: [6.86, 0.24], paint: "teal" },
  { kind: "ball", at: [8.15, 0.2], paint: "rose" },
  { kind: "shoes", at: [9.29, 7.98], paint: "teal" },
  { kind: "shoes", at: [16.35, 7.98], paint: "rose" },
];
