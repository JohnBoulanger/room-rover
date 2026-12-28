// "Watch Claude think" on the page: the panel with one step, the slider, and the buttons.
import { roomAt } from "../home.ts";
import { besidePanel, byId, isTouch, showScene, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import type { Run } from "../run.ts";
import { Think, wordsOf } from "../think.ts";
import type { View } from "./view.ts";

export class ThinkView implements View {
  private readonly think: Think;
  private readonly isStill: boolean;
  private written = -1;

  constructor(run: Run, isStill: boolean, onOther: () => void) {
    const think = new Think(run);
    this.think = think;
    this.isStill = isStill;
    think.isPlaying = !isStill;
    const slider = byId<HTMLInputElement>("think-slider");
    slider.max = String(think.pages.length - 1);
    const goTo = (index: number) => {
      think.isPlaying = false;
      think.goTo(index);
    };
    slider.oninput = () => goTo(Number(slider.value));
    byId("think-back").onclick = () => goTo(think.index - 1);
    byId("think-on").onclick = () => goTo(think.index + 1);
    byId("think-other").onclick = onOther;
    byId("think-play").onclick = () => {
      const isAtEnd = think.index === think.pages.length - 1;
      if (!think.isPlaying && isAtEnd) think.goTo(0);
      think.isPlaying = !think.isPlaying;
    };
  }

  isDriving(): boolean {
    return false;
  }

  step(dt: number): void {
    this.think.step(dt, this.isStill);
  }

  write(): void {
    showScene("think");
    const { think } = this;
    const { index, pages, page, isPlaying } = think;
    write("think-play", isPlaying ? "Pause" : "Play");
    write("think-where", roomAt(think.at)?.name ?? "");
    if (this.written === index) return;
    // The arrow keys then go through the steps.
    if (this.written < 0 && !isTouch()) byId("think-slider").focus();
    this.written = index;
    write("think-step", index === pages.length - 1 ? "The end" : `Step ${index + 1} of ${pages.length - 1}`);
    write("think-got", page.got);
    byId("think-got").scrollTop = 0;
    write("think-says", page.says || "Nothing. It picks a tool at once.");
    write("think-reads", index === pages.length - 1 ? "The search in numbers" : "Claude reads");
    const tools = page.does.map((call) => {
      const item = document.createElement("li");
      const input = Object.values(call.input).join(", ");
      item.append(wordsOf(call), Object.assign(document.createElement("code"), { textContent: `${call.tool}(${input})` }));
      return item;
    });
    byId("think-does").replaceChildren(...tools);
    byId<HTMLInputElement>("think-slider").value = String(index);
  }

  picture(): Picture {
    const { at, heading, trail, looking, seen, page, run, index, pages } = this.think;
    const isFound = index === pages.length - 1 && run.found_at !== null;
    return {
      style: "unseen is dark",
      claude: { at, heading, trail, looking },
      dog: { at: run.dog, towards: at, mood: isFound ? "is happy" : "sits" },
      seen,
      marks: page.marks,
      shot: { kind: "whole home", area: besidePanel() },
    };
  }
}
