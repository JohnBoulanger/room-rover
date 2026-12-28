// The keyboard and the pointer. Hold anywhere on the page to drive, and slide sideways to steer.
import { clamp } from "./motion.ts";
import type { Drive } from "./player.ts";

const KEYS: Record<string, "up" | "down" | "left" | "right"> = {
  ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", w: "up", s: "down", a: "left", d: "right",
};
const REVERSE_FROM = 0.88;

export class Controls {
  private readonly held = new Set<string>();
  private pointer: { x: number; y: number } | undefined;
  private readonly game: HTMLElement;

  constructor(game: HTMLElement, isDriving: () => boolean) {
    this.game = game;
    window.addEventListener("keydown", (event) => {
      const key = keyOf(event);
      if (key === undefined || !isDriving()) return;
      event.preventDefault();
      this.held.add(key);
    });
    window.addEventListener("keyup", (event) => this.held.delete(keyOf(event) ?? ""));
    window.addEventListener("blur", () => this.letGo());
    game.addEventListener("pointerdown", (event) => {
      if (!isDriving() || (event.target as Element).closest("button")) return;
      game.setPointerCapture(event.pointerId);
      this.follow(event);
    });
    game.addEventListener("pointermove", (event) => {
      if (this.pointer !== undefined) this.follow(event);
    });
    for (const end of ["pointerup", "pointercancel"] as const) game.addEventListener(end, () => (this.pointer = undefined));
  }

  letGo(): void {
    this.held.clear();
    this.pointer = undefined;
  }

  get drive(): Drive {
    const on = (key: string) => (this.held.has(key) ? 1 : 0);
    const [forward, right] = [on("up") - on("down"), on("right") - on("left")];
    if (this.pointer === undefined || forward !== 0 || right !== 0) return { forward, right };
    const steer = clamp((this.pointer.x - 0.5) * 3, -1, 1);
    return { forward: this.pointer.y > REVERSE_FROM ? -1 : 1, right: Math.abs(steer) < 0.1 ? 0 : steer };
  }

  // The place of the pointer in parts of the page, from 0 to 1.
  private follow(event: PointerEvent): void {
    const box = this.game.getBoundingClientRect();
    this.pointer = { x: (event.clientX - box.left) / box.width, y: (event.clientY - box.top) / box.height };
  }
}

const keyOf = (event: KeyboardEvent) => KEYS[event.key.length === 1 ? event.key.toLowerCase() : event.key];
