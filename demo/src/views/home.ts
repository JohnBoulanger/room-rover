// The home page: the dog sits between the two cars, and nothing gives away where he will hide.
import type { Point } from "../home.ts";
import { showScene, wholePage } from "../page.ts";
import type { Area, CarNow } from "../picture.ts";
import { STAGE } from "../scene/camera.ts";
import type { View } from "./view.ts";

const SOUTH = Math.PI / 2;

// The free part of the page between the title and the button.
function betweenTheWords(): Area {
  const [words, button] = [document.querySelector(".home > p")!, document.querySelector(".start")!];
  return { ...wholePage(), top: words.getBoundingClientRect().bottom, bottom: button.getBoundingClientRect().top };
}

function car(side: -1 | 1): CarNow {
  const { right, bottom } = wholePage();
  // The cars stand closer together on a tall screen.
  const [out, back] = right < bottom ? [0.68, 0.4] : [0.95, 0.15];
  const at: Point = [STAGE[0] + side * out, STAGE[1] - back];
  return { at, heading: SOUTH + side * 0.4, trail: [] };
}

export function homeView(): View {
  return {
    isDriving: () => false,
    step: () => {},
    write: () => showScene("home"),
    picture: () => ({
      style: "home",
      player: car(-1),
      claude: car(1),
      dog: { at: STAGE, towards: [STAGE[0] + 0.15, STAGE[1] + 1], mood: "sits" },
      shot: { kind: "stage", area: betweenTheWords() },
    }),
  };
}
