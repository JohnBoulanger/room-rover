// The pixel icons of the dog and the cars, as SVG text. The page and the small map both draw them.
import { CLAUDE_COLOUR, INK, PLAYER_COLOUR } from "./look.ts";

const DOG = [
  "...bbbwwbbb...", "..bbbbwwbbbb..", ".bbbbbwwbbbbb.", "bbbbwwwwwwbbbb", "bbbwwkwwkwwbbb", "bbbwwkwwkwwbbb", "bbbwwwwwwwwbbb",
  "bbbwwwkkwwwbbb", "bbbwwwkkwwwbbb", "bbb.wwwwww.bbb", ".bb..wppw..bb.", "......pp......",
];
const CAR = [
  "....kkkk......", "....kkkk......", "...wwwwwww....", "...wwwwkkw....", ".cccccccccccc.", "cccccccccccccc", "cccccccccccccw",
  "cckkkkcckkkkcc", "..kkkk..kkkk..", "...kk....kk...",
];

function pixels(rows: readonly string[], colours: Record<string, string>): string {
  const size = Math.max(rows.length, rows[0]!.length);
  const [left, top] = [(size - rows[0]!.length) / 2, (size - rows.length) / 2];
  const dots = rows.flatMap((row, y) =>
    [...row].map((dot, x) => (dot === "." ? "" : `<rect x="${x + left}" y="${y + top}" width="1.02" height="1.02" fill="${colours[dot]}"/>`)),
  );
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="96" height="96" class="icon" aria-hidden="true" shape-rendering="crispEdges">${dots.join("")}</svg>`;
}

export const DOG_ICON = pixels(DOG, { b: "#b4602f", w: "#fff8ee", k: "#241612", p: "#f08a8a" });
export const PLAYER_ICON = pixels(CAR, { c: PLAYER_COLOUR, w: "#ffffff", k: INK });
export const CLAUDE_ICON = pixels(CAR, { c: CLAUDE_COLOUR, w: "#ffffff", k: INK });

export const addressOf = (icon: string): string => `data:image/svg+xml,${encodeURIComponent(icon)}`;

let dog: HTMLImageElement | undefined;

export function drawDog(g: CanvasRenderingContext2D, x: number, y: number, size: number): void {
  if (dog === undefined) {
    dog = new Image();
    dog.src = addressOf(DOG_ICON);
  }
  if (dog.complete) g.drawImage(dog, x - size / 2, y - size / 2, size, size);
}
