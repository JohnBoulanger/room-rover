// The house tour: you drive through the same house, the dog comes along, and each room tells one
// part of the project. tests/tour.test.ts checks that README.md or the dev log holds each number.
import { CELLS, centreOf, isFree } from "./grid.ts";
import { distance, PLAYER_START, type Point, type RoomId, roomAt, ROOMS } from "./home.ts";
import { type Drive, PlayerCar, TOP_SPEED_MPS } from "./player.ts";
import { Route } from "./route.ts";

type Bar = { name: string; value: number; who: "claude" | "program"; unit?: string };
export type Chart = { title: string; bars: readonly Bar[] };
type Stop = {
  title: string;
  text: string;
  charts?: readonly Chart[];
  note?: string;
  // The one picture of the tour: the dog of the dev log under his table.
  picture?: true;
  link?: { to: "think" | "robot" | "race" | "code"; words: string };
};

const SCORE = "Score: found by the shortest way is 1, not found is 0.";
const versus = (title: string, claude: number, program: number, unit?: string): Chart => ({
  title,
  bars: [
    { name: "Claude", value: claude, who: "claude", ...(unit && { unit }) },
    { name: "Simple program", value: program, who: "program", ...(unit && { unit }) },
  ],
});

// In the order of a drive through the house that does not go back and forth.
export const STOPS: Record<RoomId, Stop> = {
  hall: {
    title: "A robot that finds things",
    text: "You say what you lost. Claude, the AI model, picks where to look, and plain code drives the car there. All of it runs in simulation first. The real car is not built yet.",
    link: { to: "code", words: "See the code" },
  },
  study: {
    title: "How Claude searches",
    text: "Claude reads the map as text and picks one tool: drive to a place, look around, name a room, report the find, or give up. It reads the result and picks again, until the search ends.",
    link: { to: "think", words: "Watch it think" },
  },
  bath: {
    title: "A map from laser light",
    text: "A scanner on the roof sends 360 rays, one for each degree, up to 6 m. Where a ray stops, there is a wall or furniture. The map starts empty and grows while the car drives.",
    link: { to: "robot", words: "See like the robot" },
  },
  den: {
    title: "What went wrong",
    text: "Claude found this dog once. Then it failed 4 times out of 4: it saw the dining table, but it went to check the dog bed. The dog was under the table, 2.23 m from its nearest look.",
    picture: true,
    note: "Over 14 homes, Claude found the dog in 11, and the simple program in 14.",
  },
  living: {
    title: "Claude never steers",
    text: "Claude can only name a place, such as the sofa. Path planning code picks the way and stops for obstacles. A bad idea from Claude can waste time, but it cannot turn a wheel.",
  },
  kitchen: {
    title: "Test results",
    text: "Claude and a simple program with no AI search for the same things in test homes that nobody tuned for. The program goes to the nearest room first.",
    charts: [versus("Find one thing, map known", 0.435, 0.362), versus("The same, with blocked drives and wrong sightings", 0.342, 0.23)],
    note: `${SCORE} With the map known, the lead can be chance. With things going wrong, it is clear.`,
  },
  dining: {
    title: "Where the program wins",
    text: "In a home that the car has never seen, Claude is a little better on the first search. On the next three, Claude has notes, and the simple program still beats it.",
    charts: [versus("First search in a new home", 0.35, 0.331), versus("Searches 2 to 4 in that home", 0.608, 0.669)],
    note: SCORE,
  },
  bed: {
    title: "The camera makes mistakes",
    text: "OWLv2, the object detector, finds about a third of the small things within 1.5 m, and sometimes it sees things that are not there. Claude looks twice before it reports.",
    charts: [versus("Wrong finds in 76 searches, fewer is better", 3, 21), versus("Right finds in 76 searches", 63, 52)],
  },
  spare: {
    title: "Three simulators",
    text: "A fast house in plain Python runs hundreds of searches. AI2-THOR draws rendered rooms for the camera. Gazebo runs the real navigation software. The next steps are voice, a kit car in Gazebo, and then the real car.",
  },
  music: {
    title: "Inside one search",
    text: "Each search is a short chain of decisions. Step through one: what Claude reads, what it says, and which tool it picks.",
    link: { to: "think", words: "Watch Claude think" },
  },
  laundry: {
    title: "What a search costs",
    text: "In the first design, Claude picks each drive. In the second, it rates the furniture once and code picks the drives. With a known map, both designs find things equally well.",
    charts: [{
      title: "Model cost of one search, map known",
      bars: [
        { name: "Claude picks each drive", value: 2.14, who: "claude", unit: "US cents" },
        { name: "Claude rates once", value: 0.32, who: "claude", unit: "US cents" },
      ],
    }],
  },
};
export const ORDER = Object.keys(STOPS) as RoomId[];

const DOG_BEHIND_M = 0.8;
const ROOM_AROUND_M = 0.75;
const AROUND = [0, 1, 2, 3, 4, 5, 6, 7].map((i): Point => [Math.cos((i * Math.PI) / 4) * ROOM_AROUND_M, Math.sin((i * Math.PI) / 4) * ROOM_AROUND_M]);

// The place nearest to the middle of the room with free floor all round, so furniture hides nothing.
export function openPlaceOf(id: RoomId): Point {
  const [left, top, right, bottom] = ROOMS.find((room) => room.id === id)!.box;
  const middle: Point = [(left + right) / 2, (top + bottom) / 2];
  const places = Array.from({ length: CELLS }, (_, cell) => centreOf(cell))
    .filter((place) => roomAt(place)?.id === id && AROUND.every(([dx, dy]) => isFree([place[0] + dx, place[1] + dy])))
    .sort((a, b) => distance(a, middle) - distance(b, middle));
  return places[0] ?? middle;
}

export class Tour {
  readonly player = new PlayerCar();
  readonly visited = new Set<RoomId>();
  room: RoomId = "hall";
  dog: Point = [PLAYER_START[0] - DOG_BEHIND_M, PLAYER_START[1]];
  isDogWalking = false;
  private route: Route | undefined;
  private goal: RoomId | undefined;
  private dogNext = 0;

  constructor() {
    this.visited.add(this.room);
  }

  get isDone(): boolean {
    return this.visited.size === ORDER.length;
  }

  // The next room that you have not seen, and after all of them just the next one.
  get next(): RoomId {
    const at = ORDER.indexOf(this.room);
    const after = [...ORDER.slice(at + 1), ...ORDER.slice(0, at)];
    return after.find((room) => !this.visited.has(room)) ?? after[0]!;
  }

  goToNext(): void {
    this.goal = this.next;
    this.route = new Route(this.player.at, openPlaceOf(this.goal));
  }

  step(dt: number, drive: Drive): void {
    if (drive !== undefined || this.route?.isDone) this.route = undefined;
    this.player.step(dt, drive ?? this.route?.drive(this.player));
    const room = roomAt(this.player.at)?.id;
    // On the way to the next room, the rooms between do not open.
    if (room !== undefined && (this.route === undefined || room === this.goal)) {
      this.room = room;
      this.visited.add(room);
    }
    this.walkTheDog(dt);
  }

  // The dog follows the way of your car and stops a little behind it.
  private walkTheDog(dt: number): void {
    const { trail, at } = this.player;
    const start = this.dog;
    let left = TOP_SPEED_MPS * 1.3 * dt;
    while (left > 0 && distance(this.dog, at) > DOG_BEHIND_M) {
      const goal = trail[this.dogNext] ?? at;
      const gap = distance(this.dog, goal);
      const part = Math.min(1, left / Math.max(gap, 1e-6));
      this.dog = [this.dog[0] + (goal[0] - this.dog[0]) * part, this.dog[1] + (goal[1] - this.dog[1]) * part];
      left -= gap * part;
      if (part === 1 && this.dogNext < trail.length) this.dogNext++;
      else if (part === 1) break;
    }
    this.isDogWalking = distance(start, this.dog) > 1e-3;
  }
}
