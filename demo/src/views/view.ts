// One view of the page: the home page, the race, the explanation, a search of Claude step by step,
// or the robot view. main.ts runs one at a time.
import type { Picture } from "../picture.ts";
import type { Drive } from "../player.ts";
import type { ViewCamera } from "../scene/camera.ts";

export type View = {
  // Whether the keys and the thumb stick drive your car now.
  isDriving(): boolean;
  step(dt: number, drive: Drive): void;
  // Writes the words of this moment on the page. The camera tells where things are on the screen.
  write(camera: ViewCamera): void;
  picture(): Picture;
  // The dog that you found, so that confetti falls there, once.
  party?(): Picture["dog"];
};
