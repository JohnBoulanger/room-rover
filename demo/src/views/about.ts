// "How it works" on the page: a low bar with two sentences, and signs that stand on the map.
import picture from "../../../docs/images/dog-under-dining-table.jpg";
import { Scene, STOPS } from "../explain.ts";
import { clamp } from "../motion.ts";
import { besidePanel, byId, showScene, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import type { ViewCamera } from "../scene/camera.ts";
import type { View } from "./view.ts";

const EDGE_PX = 8;
const CODE = "https://github.com/JohnBoulanger/room-rover";

export class AboutView implements View {
  private readonly isStill: boolean;
  private index = 0;
  private scene = new Scene(STOPS[0]!);

  constructor(isStill: boolean) {
    this.isStill = isStill;
    byId("stop-next").onclick = () => {
      if (this.index === STOPS.length - 1) location.hash = "race";
      else this.goTo(this.index + 1);
    };
    byId("stop-back").onclick = () => this.goTo(this.index - 1);
    this.goTo(0);
  }

  private goTo(index: number): void {
    this.index = index;
    const stop = STOPS[index]!;
    const isLast = index === STOPS.length - 1;
    this.scene = new Scene(stop);
    write("stop-count", `${index + 1} of ${STOPS.length}`);
    write("stop-title", stop.title);
    write("stop-text", stop.text);
    write("stop-next", isLast ? "Race Claude" : "Next");
    byId<HTMLButtonElement>("stop-back").disabled = index === 0;
    byId("stop-race").hidden = isLast;
    const link = byId<HTMLAnchorElement>("stop-link");
    link.textContent = stop.link.words;
    link.href = stop.link.to === "code" ? CODE : `#${stop.link.to}`;
    const image = byId<HTMLImageElement>("stop-picture");
    if (stop.hasPicture) image.src = picture;
    byId("signs").replaceChildren();
  }

  isDriving(): boolean {
    return false;
  }

  step(dt: number): void {
    this.scene.step(dt, this.isStill);
  }

  // Each sign appears once and then follows its place on the page.
  write(camera: ViewCamera): void {
    showScene("about");
    const place = byId("signs");
    byId("stop-photo").hidden = !this.scene.stop.hasPicture;
    this.scene.signs.forEach(({ words, at, z, look, isBelow }, i) => {
      const sign = (place.children[i] ?? place.appendChild(signOf(words, look, isBelow))) as HTMLElement;
      const [x, y] = camera.onPage(at === "rover" ? this.scene.at! : at, z);
      // On a phone, a sign near the edge moves in, so that all its words show.
      const half = (sign.firstElementChild as HTMLElement).offsetWidth / 2 + EDGE_PX;
      const inside = clamp(x, half, byId("game").clientWidth - half);
      sign.style.transform = `translate(${Math.round(inside)}px, ${Math.round(y)}px)`;
    });
  }

  picture(): Picture {
    const { at, heading, trail, ahead, seen, stop } = this.scene;
    return {
      style: stop.knows ? "unseen is dark" : "home",
      ...(at && { claude: { at, heading, trail: stop.knows ? [...trail, ...ahead] : trail } }),
      ...(stop.dog && { dog: { at: stop.dog, towards: [stop.dog[0] + 1, stop.dog[1] + 1], mood: "sits" } }),
      ...(stop.stacks && { stacks: stop.stacks }),
      seen,
      goal: stop.knows ? this.scene.way.at(-1) : undefined,
      shot: { kind: "near", at: stop.middle, high: stop.high, area: besidePanel() },
    };
  }
}

function signOf(words: string, look: string, isBelow = false): HTMLElement {
  const sign = document.createElement("div");
  sign.append(Object.assign(document.createElement("p"), { className: `sign ${look}${isBelow ? " below" : ""}`, textContent: words }));
  return sign;
}
