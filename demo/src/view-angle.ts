// The angle of the camera, the same as in the town on my website: 45 degrees round the house and 30
// degrees up. The scene, the controls, and the check of what the visitor sees all use it.
import type { Point } from "./home.ts";

// The way from a place to the camera: right on the map, up, and down on the map.
export const TOWARDS_CAMERA = [1, Math.SQRT2 * Math.tan(Math.PI / 6), 1] as const;

// A push on the screen, turned to the same way on the floor. Up on the screen is up and left on the map.
export const onFloor = ([right, down]: Point): Point => [(right + down) / Math.SQRT2, (down - right) / Math.SQRT2];
