// The small things of the invented home: rugs, windows, pictures, and what lies on the furniture.
// They are only for the eye. The cars drive over rugs, and Claude never hears of any of this.
import type { RoomId } from "./home.ts";
import type { Tint } from "./look.ts";

export type Rug = { room: RoomId; box: readonly [number, number, number, number] };
export type Window = { x: number; y: number; width: number };
export type Bit =
  | { shape: "ball"; x: number; y: number; z: number; radius: number; tint: Tint }
  | { shape: "cylinder"; x: number; y: number; z: number; radius: number; height: number; tint: Tint }
  | { shape: "box"; x: number; y: number; z: number; w: number; h: number; d: number; tint: Tint };
// A picture hangs on a wall and faces south or east.
export type Picture = { x: number; y: number; faces: "south" | "east"; width: number; big: Tint; small: Tint };

const rug = (room: RoomId, ...box: [number, number, number, number]): Rug => ({ room, box });
const pane = (x: number, y: number, width: number): Window => ({ x, y, width });
const ball = (x: number, y: number, z: number, radius: number, tint: Tint): Bit => ({ shape: "ball", x, y, z, radius, tint });
const cylinder = (x: number, y: number, z: number, radius: number, height: number, tint: Tint): Bit => ({ shape: "cylinder", x, y, z, radius, height, tint });
const box = (x: number, y: number, z: number, w: number, h: number, d: number, tint: Tint): Bit => ({ shape: "box", x, y, z, w, h, d, tint });
const picture = (x: number, y: number, faces: Picture["faces"], width: number, big: Tint, small: Tint): Picture => ({ x, y, faces, width, big, small });

export const RUGS: readonly Rug[] = [
  rug("living", 1.6, 1.35, 4.9, 3.6),
  rug("kitchen", 10.2, 0.95, 12.2, 1.6),
  rug("dining", 15.75, 1.25, 18.85, 5.5),
  rug("bed", 22.5, 1.6, 25.6, 4.4),
  rug("hall", 8.6, 8.1, 19, 8.95),
  rug("den", 0.85, 9.9, 2.6, 12.5),
  rug("bath", 6.35, 12.75, 7.6, 13.5),
  rug("study", 11.1, 11, 14.2, 14),
  rug("music", 19.1, 11.2, 21.2, 13.2),
  rug("spare", 22.8, 10.7, 24.6, 13.1),
];

export const WINDOWS: readonly Window[] = [
  pane(5.6, 0, 1.5),
  pane(0, 4.4, 0.9),
  pane(11.3, 0, 1.6),
  pane(16.1, 0, 0.9),
  pane(18.5, 0, 0.9),
  pane(25.2, 0, 1.6),
  pane(27, 5.7, 1.2),
  pane(27, 9.3, 1.3),
  pane(0, 9, 1.1),
  pane(0, 13.2, 1.1),
  pane(2.6, 14.6, 1.6),
  pane(6.95, 14.6, 1.1),
  pane(12.2, 16, 1.7),
  pane(16.3, 13.4, 0.9),
  pane(19.6, 15.2, 1.4),
  pane(25.4, 14.2, 1.4),
];

export const PICTURES: readonly Picture[] = [
  picture(1.6, 0, "south", 0.6, "teal", "sun"),
  picture(0, 1.2, "east", 0.5, "pop", "white"),
  picture(3.5, 7.4, "south", 0.5, "rose", "white"),
  picture(14.8, 5.1, "east", 0.7, "rose", "sun"),
  picture(19.8, 1.6, "east", 0.6, "sofa", "rose"),
  picture(19.8, 5.2, "east", 0.6, "teal", "sun"),
  picture(8.4, 7.4, "south", 0.6, "sun", "pop"),
  picture(9.6, 7.4, "south", 0.8, "sofa", "sun"),
  picture(13.4, 7.4, "south", 0.6, "rose", "teal"),
  picture(15.3, 7.4, "south", 0.7, "teal", "white"),
  picture(19.2, 7.4, "south", 0.6, "pop", "sun"),
  picture(9.2, 10.4, "east", 0.6, "sun", "teal"),
  picture(13.9, 9.6, "south", 0.7, "pop", "white"),
  picture(15.2, 12.5, "east", 0.5, "rose", "white"),
  picture(17.8, 11, "east", 0.6, "sun", "pop"),
  picture(18.4, 9.6, "south", 0.5, "teal", "rose"),
  picture(21.2, 9.6, "south", 0.5, "sofa", "white"),
  picture(22, 10.3, "east", 0.8, "teal", "sun"),
  picture(23.1, 7.4, "south", 0.8, "rose", "sofa"),
  picture(5.6, 13, "east", 0.6, "sun", "white"),
];

export const BITS: readonly Bit[] = [
  // Living room
  box(2.65, 4.15, 0.46, 0.4, 0.3, 0.14, "sun"),
  box(3.75, 4.15, 0.46, 0.4, 0.3, 0.14, "rose"),
  box(0.7, 1.9, 0.46, 0.14, 0.3, 0.4, "teal"),
  box(2.9, 2.45, 0.4, 0.34, 0.05, 0.24, "teal"),
  box(2.91, 2.46, 0.45, 0.28, 0.05, 0.2, "sun"),
  cylinder(3.55, 2.62, 0.4, 0.05, 0.1, "white"),
  box(3.3, 2.3, 0.4, 0.05, 0.02, 0.16, "ink"),
  ball(6.2, 0.75, 0, 0.12, "sun"),
  ball(6.25, 1.25, 0, 0.08, "teal"),
  box(4.9, 6.2, 0.7, 0.44, 0.03, 0.44, "white"),
  cylinder(4.81, 6.1, 0.73, 0.04, 0.05, "pop"),
  cylinder(4.99, 6.28, 0.73, 0.04, 0.05, "ink"),
  cylinder(4.81, 6.3, 0.73, 0.04, 0.05, "ink"),
  cylinder(5.01, 6.1, 0.73, 0.04, 0.05, "pop"),
  // Kitchen
  box(10.3, 0.44, 0.9, 0.5, 0.03, 0.34, "steel"),
  cylinder(10.3, 0.2, 0.92, 0.02, 0.24, "steel"),
  box(10.3, 0.27, 1.14, 0.035, 0.035, 0.17, "steel"),
  cylinder(11.05, 0.4, 0.95, 0.09, 0.15, "steel"),
  ball(11.05, 0.4, 1.08, 0.05, "ink"),
  cylinder(12.65, 0.5, 0.92, 0.05, 0.12, "white"),
  cylinder(12.8, 0.42, 0.92, 0.05, 0.12, "rose"),
  box(11.15, 0.755, 0.12, 0.62, 0.52, 0.02, "ink"),
  box(11.15, 0.775, 0.56, 0.5, 0.03, 0.03, "steel"),
  box(10.05, 0.75, 0.5, 0.2, 0.03, 0.03, "white"),
  box(12.1, 0.75, 0.5, 0.2, 0.03, 0.03, "white"),
  box(12.8, 0.75, 0.5, 0.2, 0.03, 0.03, "white"),
  box(13.58, 0.9, 0.62, 0.03, 0.3, 0.03, "steel"),
  box(13.58, 0.9, 1.15, 0.03, 0.3, 0.03, "steel"),
  cylinder(11.8, 3.2, 0.92, 0.2, 0.07, "white"),
  ball(11.72, 3.16, 0.96, 0.07, "pop"),
  ball(11.87, 3.17, 0.96, 0.07, "leaf"),
  ball(11.8, 3.3, 0.96, 0.07, "sun"),
  box(10.8, 3.2, 0.92, 0.42, 0.03, 0.26, "wood"),
  cylinder(10.85, 3.2, 0.95, 0.09, 0.09, "sun"),
  cylinder(13.35, 7.05, 0, 0.13, 0.07, "pop"),
  cylinder(13.35, 7.05, 0.07, 0.1, 0.01, "woodDark"),
  cylinder(13.7, 7.05, 0, 0.13, 0.07, "sofa"),
  cylinder(13.7, 7.05, 0.07, 0.1, 0.01, "water"),
  // Dining room
  cylinder(16.95, 2.75, 0.7, 0.13, 0.02, "white"),
  cylinder(17.14, 2.63, 0.7, 0.035, 0.1, "sofaLight"),
  cylinder(16.95, 4.05, 0.7, 0.13, 0.02, "white"),
  cylinder(17.14, 3.93, 0.7, 0.035, 0.1, "sofaLight"),
  cylinder(17.65, 2.75, 0.7, 0.13, 0.02, "white"),
  cylinder(17.84, 2.63, 0.7, 0.035, 0.1, "sofaLight"),
  cylinder(17.65, 4.05, 0.7, 0.13, 0.02, "white"),
  cylinder(17.84, 3.93, 0.7, 0.035, 0.1, "sofaLight"),
  cylinder(17.3, 3.4, 0.7, 0.09, 0.2, "teal"),
  ball(17.27, 3.38, 0.88, 0.1, "rose"),
  ball(17.36, 3.44, 0.92, 0.07, "sun"),
  cylinder(16.8, 0.36, 0.74, 0.05, 0.2, "steel"),
  cylinder(16.95, 0.34, 0.74, 0.05, 0.14, "rose"),
  // Bedroom
  box(24.95, 3, 0.53, 0.5, 0.05, 1.82, "rose"),
  box(23.4, 4.05, 0.03, 0.26, 0.07, 0.11, "sofaLight"),
  box(23.4, 4.22, 0.03, 0.26, 0.07, 0.11, "sofaLight"),
  cylinder(23.35, 0.35, 0.74, 0.05, 0.16, "rose"),
  cylinder(23.5, 0.32, 0.74, 0.04, 0.1, "teal"),
  box(26.6, 4.2, 0.74, 0.2, 0.05, 0.16, "teal"),
  box(24.65, 6.8, 0.46, 0.4, 0.3, 0.14, "glow"),
  // Hall
  cylinder(9.1, 7.64, 0.74, 0.12, 0.04, "teal"),
  box(14.35, 7.64, 0.74, 0.22, 0.03, 0.16, "white"),
  box(10.5, 7.68, 0, 0.11, 0.08, 0.28, "pop"),
  box(10.66, 7.68, 0, 0.11, 0.08, 0.28, "pop"),
  box(13.1, 7.68, 0, 0.11, 0.08, 0.28, "sofa"),
  box(13.26, 7.68, 0, 0.11, 0.08, 0.28, "sofa"),
  // Den
  box(3.25, 10.65, 0.46, 0.14, 0.3, 0.4, "rose"),
  box(3.25, 11.75, 0.46, 0.14, 0.3, 0.4, "glow"),
  box(0.45, 11.7, 0.42, 0.14, 0.05, 0.26, "white"),
  box(0.65, 14.2, 0.28, 0.16, 0.16, 0.16, "pop"),
  box(0.95, 14.18, 0.28, 0.16, 0.16, 0.16, "sun"),
  box(0.8, 14.2, 0.44, 0.16, 0.16, 0.16, "teal"),
  box(1.55, 14.23, 0, 0.18, 0.18, 0.18, "sofa"),
  box(1.8, 14.26, 0, 0.18, 0.18, 0.18, "rose"),
  box(4.2, 13.75, 0.7, 0.4, 0.015, 0.3, "sofaLight"),
  box(4.55, 13.65, 0.7, 0.14, 0.015, 0.1, "leaf"),
  box(4.6, 13.9, 0.7, 0.12, 0.015, 0.1, "sun"),
  // Bathroom
  cylinder(8.35, 9.86, 0.8, 0.045, 0.14, "rose"),
  cylinder(8.88, 9.86, 0.8, 0.05, 0.1, "white"),
  box(8.6, 9.98, 0.8, 0.36, 0.015, 0.24, "steel"),
  box(8.6, 9.76, 0.8, 0.03, 0.14, 0.03, "steel"),
  box(6.3, 13.745, 0.28, 0.36, 0.24, 0.03, "pop"),
  box(6.3, 13.83, 0.5, 0.36, 0.025, 0.2, "pop"),
  ball(7.3, 14.16, 0.49, 0.09, "sun"),
  ball(7.38, 14.16, 0.62, 0.055, "sun"),
  box(7.45, 14.16, 0.63, 0.05, 0.02, 0.04, "pop"),
  cylinder(9, 11.9, 0, 0.07, 0.12, "white"),
  cylinder(9, 11.9, 0.12, 0.07, 0.12, "white"),
  // Study
  box(12.1, 15.45, 0.71, 0.4, 0.02, 0.14, "white"),
  box(12.6, 15.5, 0.71, 0.22, 0.01, 0.3, "white"),
  cylinder(11.45, 15.45, 0.71, 0.045, 0.1, "pop"),
  cylinder(10.85, 9.94, 0.5, 0.08, 0.04, "woodDark"),
  ball(10.85, 9.94, 0.54, 0.14, "sofaLight"),
  box(13.1, 12.3, 0.4, 0.24, 0.05, 0.34, "teal"),
  box(13.11, 12.31, 0.45, 0.2, 0.05, 0.28, "rose"),
  cylinder(13.15, 12.8, 0.4, 0.05, 0.1, "white"),
  box(14.45, 11.95, 0.46, 0.14, 0.3, 0.4, "sofaLight"),
  // Laundry
  box(15.9, 12.95, 0.86, 0.4, 0.12, 0.3, "rose"),
  box(15.9, 12.95, 0.98, 0.36, 0.1, 0.28, "white"),
  cylinder(16.65, 13.1, 0.86, 0.07, 0.2, "teal"),
  cylinder(17.4, 13.05, 0.45, 0.17, 0.09, "white"),
  // Music room
  cylinder(20.95, 14.3, 0.05, 0.3, 0.3, "pop"),
  cylinder(20.95, 14.3, 0.35, 0.3, 0.02, "white"),
  cylinder(20.5, 13.95, 0.3, 0.17, 0.2, "pop"),
  cylinder(20.5, 13.95, 0.5, 0.17, 0.02, "white"),
  cylinder(21.4, 13.95, 0.3, 0.19, 0.22, "pop"),
  cylinder(21.4, 13.95, 0.52, 0.19, 0.02, "white"),
  cylinder(20.5, 13.95, 0, 0.02, 0.3, "steel"),
  cylinder(21.4, 13.95, 0, 0.02, 0.3, "steel"),
  cylinder(20.4, 14.55, 0, 0.02, 0.86, "steel"),
  cylinder(20.4, 14.55, 0.86, 0.22, 0.02, "sun"),
  cylinder(21.5, 14.55, 0, 0.02, 0.96, "steel"),
  cylinder(21.5, 14.55, 0.96, 0.24, 0.02, "sun"),
  box(18.3, 14.72, 0.28, 0.5, 0.3, 0.36, "ink"),
  box(18.45, 12.4, 0.86, 0.02, 0.2, 0.3, "white"),
  // Spare room
  box(25.2, 11.9, 0.53, 0.5, 0.05, 1.42, "sun"),
  box(26.6, 13.6, 0.28, 0.36, 0.26, 0.46, "rose"),
  box(26.6, 13.6, 0.54, 0.05, 0.05, 0.18, "ink"),
  box(24.7, 7.85, 0.71, 0.4, 0.02, 0.14, "white"),
  cylinder(25.15, 7.75, 0.71, 0.05, 0.12, "teal"),
];
