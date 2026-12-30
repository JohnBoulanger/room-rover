// The first page: the two cars at the start of the race with the dog between them. Nothing gives away
// where he will hide.
import { PLAYER_START, type Point } from "../home.ts";
import { besidePanel, showScene } from "../page.ts";
import type { View } from "./view.ts";

const [X, Y] = PLAYER_START;
const DOG: Point = [X + 0.9, Y - 0.5];

export function homeView(): View {
  return {
    isDriving: () => false,
    step: () => {},
    write: () => showScene("home"),
    picture: () => ({
      style: "home",
      player: { at: [X, Y - 0.35], heading: 0.5, trail: [] },
      claude: { at: [X + 1.75, Y - 0.85], heading: 1.2, trail: [] },
      dog: { at: DOG, towards: [DOG[0] + 1, DOG[1] + 1], mood: "sits" },
      shot: { kind: "near", at: [X + 0.8, Y - 0.4], high: 5.5, area: besidePanel() },
    }),
  };
}
