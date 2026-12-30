// One way to drive: the car goes the way you push on the screen. Hold the arrow keys or W, A, S, and D, or hold a
// finger or the mouse down and pull. A thumb stick then shows where you hold.
import type { Point } from "./home.ts";
import { clamp } from "./motion.ts";
import { type Drive, towards } from "./player.ts";
import { onFloor } from "./view-angle.ts";

const KEYS: Record<string, Point> = {
  ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0], w: [0, -1], s: [0, 1], a: [-1, 0], d: [1, 0],
};
const STICK_PX = 56;
const DEAD_PART = 0.15;

// The push of all held keys together, so up and right go up and to the right.
export function driveOfKeys(held: Iterable<string>): Drive {
  const [x, y] = [...held].reduce<Point>(([a, b], key) => [a + KEYS[key]![0], b + KEYS[key]![1]], [0, 0]);
  return towards(onFloor([x, y]), 1);
}

export function driveOfStick([x, y]: Point): Drive {
  const pull = Math.hypot(x, y) / STICK_PX;
  return pull < DEAD_PART ? undefined : towards(onFloor([x, y]), clamp(pull, 0, 1));
}

export class Controls {
  private readonly held = new Set<string>();
  private pull: { from: Point; to: Point } | undefined;
  private readonly game: HTMLElement;
  private readonly stick: HTMLElement;

  constructor(game: HTMLElement, stick: HTMLElement, isDriving: () => boolean) {
    this.game = game;
    this.stick = stick;
    window.addEventListener("keydown", (event) => {
      const key = keyOf(event);
      if (!(key in KEYS) || !isDriving() || event.ctrlKey || event.metaKey || event.altKey) return;
      event.preventDefault();
      this.held.add(key);
    });
    window.addEventListener("keyup", (event) => this.held.delete(keyOf(event)));
    window.addEventListener("blur", () => this.letGo());
    game.addEventListener("pointerdown", (event) => {
      if (!isDriving() || (event.target as Element).closest("a, button, .panel")) return;
      game.setPointerCapture(event.pointerId);
      const at = this.placeOf(event);
      this.pull = { from: at, to: at };
    });
    game.addEventListener("pointermove", (event) => {
      if (this.pull !== undefined) this.pull = { from: this.pull.from, to: this.placeOf(event) };
    });
    for (const end of ["pointerup", "pointercancel"] as const) game.addEventListener(end, () => (this.pull = undefined));
  }

  letGo(): void {
    this.held.clear();
    this.pull = undefined;
  }

  drive(): Drive {
    this.showStick();
    if (this.held.size > 0 || this.pull === undefined) return driveOfKeys(this.held);
    const { from, to } = this.pull;
    return driveOfStick([to[0] - from[0], to[1] - from[1]]);
  }

  private showStick(): void {
    this.stick.hidden = this.pull === undefined;
    if (this.pull === undefined) return;
    const { from, to } = this.pull;
    const [x, y] = [to[0] - from[0], to[1] - from[1]];
    const part = Math.min(1, STICK_PX / Math.max(1, Math.hypot(x, y)));
    this.stick.style.transform = `translate(${from[0]}px, ${from[1]}px)`;
    (this.stick.firstElementChild as HTMLElement).style.transform = `translate(${x * part}px, ${y * part}px)`;
  }

  private placeOf(event: PointerEvent): Point {
    const box = this.game.getBoundingClientRect();
    return [event.clientX - box.left, event.clientY - box.top];
  }
}

const keyOf = ({ key }: KeyboardEvent): string => (key.length === 1 ? key.toLowerCase() : key);
