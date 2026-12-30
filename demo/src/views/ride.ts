// "Ride with Claude" on the page: the camera follows Claude's car through one search, what it says
// is in the bubble of the race, and a small panel holds what it does and the buttons.
import { drawChart } from "../chart.ts";
import { besidePanel, byId, isTouch, showScene, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import { Ride } from "../ride.ts";
import { foundDog, placeToShow } from "../found.ts";
import type { Point } from "../home.ts";
import type { Run } from "../run.ts";
import type { View } from "./view.ts";

const FOUND_HIGH_M = 4;

export class RideView implements View {
  private readonly ride: Ride;
  private readonly isStill: boolean;
  private hasBegun = false;
  private frames = 0;
  private showPlace: Point | undefined;

  constructor(run: Run, isStill: boolean, onOther: () => void) {
    const ride = new Ride(run);
    this.ride = ride;
    this.isStill = isStill;
    ride.isPlaying = !isStill;
    const slider = byId<HTMLInputElement>("ride-slider");
    slider.max = String(ride.pages.length - 1);
    const goTo = (index: number) => {
      ride.isPlaying = false;
      ride.goTo(index);
    };
    slider.oninput = () => goTo(Number(slider.value));
    byId("ride-back").onclick = () => goTo(ride.index - 1);
    byId("ride-on").onclick = () => goTo(ride.index + 1);
    byId("ride-other").onclick = onOther;
    byId("ride-play").onclick = () => {
      if (!ride.isPlaying && ride.isAtEnd) ride.goTo(0);
      ride.isPlaying = !ride.isPlaying;
    };
    // Nobody can read the raw text while the ride goes on.
    const raw = byId<HTMLDetailsElement>("ride-raw");
    raw.open = false;
    raw.ontoggle = () => void (raw.open && (ride.isPlaying = false));
  }

  isDriving(): boolean {
    return false;
  }

  step(dt: number): void {
    this.ride.step(dt, this.isStill);
  }

  write(): void {
    showScene("ride");
    const { ride } = this;
    const { index, pages, shown, isPlaying, isAtEnd } = ride;
    // The arrow keys then go through the steps.
    if (!this.hasBegun && !isTouch()) byId("ride-slider").focus();
    this.hasBegun = true;
    const steps = pages.length - 1;
    const step = pages.indexOf(shown);
    write("ride-step", step === steps ? "The end" : `Step ${step + 1} of ${steps}`);
    write("said", shown.says);
    write("ride-does", shown.does);
    write("ride-play", isPlaying ? "Pause" : isAtEnd && !ride.isDriving ? "Again" : "Play");
    write("ride-got", shown.got);
    write("ride-picks", shown.picks);
    byId("ride-raw").hidden = step === steps;
    byId<HTMLButtonElement>("ride-back").disabled = index === 0;
    byId<HTMLButtonElement>("ride-on").disabled = isAtEnd;
    byId<HTMLInputElement>("ride-slider").value = String(index);
    // The map would cover the dog in the last picture.
    byId("map").hidden = ride.isFound;
    if (this.frames++ % 3 === 0) drawChart(byId<HTMLCanvasElement>("map"), { claude: ride, seen: ride.seen, dog: ride.run.dog });
  }

  picture(): Picture {
    const { at, heading, trail, looking, seen, shown, run, isFound, sinceArrival } = this.ride;
    this.showPlace = isFound ? (this.showPlace ?? placeToShow(run.dog, [at])) : undefined;
    return {
      style: isFound ? "home" : "unseen is dark",
      claude: { at, heading, trail, looking },
      dog: this.showPlace ? foundDog(run.dog, this.showPlace, at, this.isStill ? 100 : sinceArrival) : { at: run.dog, towards: at, mood: "sits" },
      seen,
      goal: shown.goal,
      shot: this.showPlace
        ? { kind: "near", at: this.showPlace, high: FOUND_HIGH_M, area: besidePanel() }
        : { kind: "near", at, area: besidePanel(), isCar: true },
    };
  }
}
