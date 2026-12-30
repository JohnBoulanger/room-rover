// The angle of the camera: 45 degrees round the house, as in the town on my website, and 40 degrees up.
// The town has 30, but here the camera must look over the furniture onto the floor. The scene, the controls, and the check of what the visitor sees all use it.
import type { Point } from "./home.ts";

export const DEGREES_UP = 40;
export const TOWN_DEGREES_UP = 30;

// The way from a place to the camera: right on the map, up, and down on the map.
export const towardsCamera = (degreesUp: number) => [1, Math.SQRT2 * Math.tan((degreesUp * Math.PI) / 180), 1] as const;
export const TOWARDS_CAMERA = towardsCamera(DEGREES_UP);

// A push on the screen, turned to the same way on the floor. Up on the screen is up and left on the map.
export const onFloor = ([right, down]: Point): Point => [(right + down) / Math.SQRT2, (down - right) / Math.SQRT2];
