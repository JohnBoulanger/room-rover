// Small helpers for the words on the page. index.html holds all the words and buttons, and each of
// them names the scenes that show it in data-show.
import { CLAUDE_ICON, addressOf, DOG_ICON, PLAYER_ICON } from "./icons.ts";
import { CLAUDE_COLOUR, INK, PANEL, PLAYER_COLOUR, SKY, SOFT } from "./look.ts";
import type { Area } from "./picture.ts";

export type Scene = "home" | "count" | "race" | "cheer" | "card" | "about" | "ride" | "robot" | "robot-card";

const MORE = { race: "Race Claude", about: "How it works", ride: "Ride with Claude", robot: "See like the robot" } as const;
const WIDE_PX = 760;
const EDGE_PX = 16;

export const byId = <T extends HTMLElement = HTMLElement>(id: string): T => document.getElementById(id) as T;
export const metres = (length: number): string => `${length.toFixed(1)} m`;
export const isTouch = (): boolean => matchMedia("(pointer: coarse)").matches;
export const howToDrive = (): string => (isTouch() ? "Hold and pull to drive" : "Drive with the arrow keys");

// Changes the page only when the words are new.
export function write(id: string, text: string): void {
  const place = byId(id);
  if (place.textContent !== text) place.textContent = text;
}

export function showScene(scene: Scene): void {
  const game = byId("game");
  if (game.dataset["scene"] === scene) return;
  game.dataset["scene"] = scene;
  for (const part of document.querySelectorAll<HTMLElement>("[data-show]")) {
    part.hidden = !part.dataset["show"]!.split(" ").includes(scene);
  }
}

export function dressPage(): void {
  const colours = { ink: INK, panel: PANEL, sky: SKY, soft: SOFT, player: PLAYER_COLOUR, claude: CLAUDE_COLOUR };
  for (const [name, colour] of Object.entries(colours)) document.documentElement.style.setProperty(`--${name}`, colour);
  for (const place of document.querySelectorAll(".player-car")) place.insertAdjacentHTML("afterbegin", PLAYER_ICON);
  for (const place of document.querySelectorAll(".claude-car")) place.insertAdjacentHTML("afterbegin", CLAUDE_ICON);
  document.querySelector<HTMLLinkElement>('link[rel="icon"]')!.href = addressOf(DOG_ICON);
  // On my website, this page stands in a frame, and a button of the website lies over it.
  byId("game").toggleAttribute("data-framed", window.self !== window.top);
  // Each list leaves out the view that it belongs to.
  for (const nav of document.querySelectorAll<HTMLElement>(".more")) {
    const views = Object.entries(MORE).filter(([name]) => name !== (nav.dataset["but"] ?? "race"));
    for (const [name, words] of views) nav.append(Object.assign(document.createElement("a"), { href: `#${name}`, textContent: words }));
  }
}

const isWide = (width: number): boolean => width >= WIDE_PX;
export const wholePage = (): Area => ({ left: 0, top: 0, right: byId("game").clientWidth, bottom: byId("game").clientHeight });

// The part of the page to the right of the panel that shows now. When the panel is in the middle, or
// as wide as the screen, it is the part above or below.
export function besidePanel(): Area {
  const page = wholePage();
  const panel = [...document.querySelectorAll(".panel")].find((one) => one.clientHeight > 0);
  if (panel === undefined) return page;
  const box = panel.getBoundingClientRect();
  if (isWide(page.right) && box.left <= EDGE_PX) return { left: box.right + EDGE_PX, top: EDGE_PX, right: page.right - EDGE_PX, bottom: page.bottom - 50 };
  return box.top > page.bottom - box.bottom
    ? { left: EDGE_PX, top: EDGE_PX, right: page.right - EDGE_PX, bottom: Math.max(180, box.top - EDGE_PX) }
    : { left: EDGE_PX, top: Math.min(box.bottom + EDGE_PX, page.bottom - 200), right: page.right - EDGE_PX, bottom: page.bottom - 50 };
}

export const isWidePage = (): boolean => isWide(byId("game").clientWidth);
