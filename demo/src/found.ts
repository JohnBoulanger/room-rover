// The end of a search: the dog jumps out of his hiding spot to a place where you see all of him.
import { CELLS, centreOf, hasClearLine, isFree } from "./grid.ts";
import { distance, type Point } from "./home.ts";
import type { Picture } from "./picture.ts";
import { isInPlainView } from "./shapes.ts";

const JUMP_S = 0.8;
const JUMP_HIGH_M = 0.8;
const FROM_CAR_M = 1;

// The nearest open place that no furniture and no car hides, with no wall on the way there.
export function placeToShow(dog: Point, cars: readonly Point[]): Point {
  const isOpen = (place: Point) => isFree(place) && isInPlainView(place) && hasClearLine(dog, place) && cars.every((car) => distance(car, place) > FROM_CAR_M);
  return Array.from({ length: CELLS }, (_, cell) => centreOf(cell))
    .sort((a, b) => distance(a, dog) - distance(b, dog))
    .find(isOpen) ?? dog;
}

// The dog `seconds` after a car found him. In the end he looks at the camera.
export function foundDog(from: Point, to: Point, seconds: number): NonNullable<Picture["dog"]> {
  const part = Math.min(1, seconds / JUMP_S);
  const at: Point = [from[0] + (to[0] - from[0]) * part, from[1] + (to[1] - from[1]) * part];
  return { at, towards: part < 1 ? to : [to[0] + 1, to[1] + 1], mood: part < 1 ? "jumps" : "is happy", high: Math.sin(part * Math.PI) * JUMP_HIGH_M };
}
