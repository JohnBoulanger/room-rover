// The invented home. home.json is also what the recorder gives to the real agent
// (packages/evals/src/car_evals/demo_home.py), so Claude searches the same rooms that you drive in.
// Positions are in metres: x grows to the right and y grows down on the map.
import record from "./home.json";

export type Point = readonly [x: number, y: number];
export type Box = readonly [left: number, top: number, right: number, bottom: number];
export type RoomId =
  | "living" | "kitchen" | "dining" | "bed" | "hall" | "den"
  | "bath" | "study" | "laundry" | "music" | "spare";
export type FurnitureKind =
  | "bed" | "bin" | "bookcase" | "box" | "chair" | "coffee" | "counter" | "desk" | "dogbed"
  | "dresser" | "drums" | "fridge" | "island" | "lamp" | "piano" | "plant" | "shelf" | "sink"
  | "sofa" | "stool" | "table" | "toilet" | "tub" | "tv" | "wardrobe" | "washer";
export type Side = "n" | "e" | "s" | "w";

type Room = { id: RoomId; name: string; box: Box };
export type Furniture = { kind: FurnitureKind; x: number; y: number; w: number; d: number; back: Side };
export type Spot = { id: string; at: Point; label: string };
type HomeRecord = {
  size: Point;
  player_start: Point;
  rooms: Room[];
  walls: Box[];
  furniture: Furniture[];
  hiding_spots: Spot[];
};

const home = record as unknown as HomeRecord;

export const [HOME_WIDTH, HOME_DEPTH] = home.size;
export const PLAYER_START = home.player_start;
export const ROOMS: readonly Room[] = home.rooms;
export const WALLS: readonly Box[] = home.walls;
export const FURNITURE: readonly Furniture[] = home.furniture;
export const HIDING_SPOTS: readonly Spot[] = home.hiding_spots;

export const footprint = ({ x, y, w, d }: Furniture): Box => [x - w / 2, y - d / 2, x + w / 2, y + d / 2];

export const roomAt = ([x, y]: Point): Room | undefined =>
  ROOMS.find(({ box: [left, top, right, bottom] }) => x >= left && x < right && y >= top && y < bottom);

export const distance = (a: Point, b: Point): number => Math.hypot(b[0] - a[0], b[1] - a[1]);
