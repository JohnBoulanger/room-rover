// The small map in the corner and on the end card: the rooms, the ways, and what Claude has seen.
import { CELL, CELLS, centreOf, isFloor } from "./grid.ts";
import { HOME_DEPTH, HOME_WIDTH, type Point, ROOMS, WALLS } from "./home.ts";
import { drawDog } from "./icons.ts";
import { CHART, CLAUDE_COLOUR, INK, PLAYER_COLOUR } from "./look.ts";
import { clamp } from "./motion.ts";

const MARGIN_M = 0.25;
const DOG_M = 2.6;
const [WIDTH_M, HEIGHT_M] = [HOME_WIDTH + 2 * MARGIN_M, HOME_DEPTH + 2 * MARGIN_M];

type Way = { at: Point; trail: readonly Point[] };
// A map with `seen` belongs to a search that goes on, so it also shows where the cars are.
type MapNow = { claude: Way & { lookedAt: readonly Point[] }; player?: Way; seen?: Uint8Array; dog?: Point };

export function drawChart(canvas: HTMLCanvasElement, { claude, player, seen, dog }: MapNow): void {
  canvas.style.aspectRatio = `${WIDTH_M / HEIGHT_M}`;
  const pixels = Math.round(canvas.clientWidth * Math.min(2, window.devicePixelRatio));
  if (pixels === 0) return;
  const height = Math.round((pixels * HEIGHT_M) / WIDTH_M);
  if (canvas.width !== pixels || canvas.height !== height) [canvas.width, canvas.height] = [pixels, height];
  const g = canvas.getContext("2d")!;
  const scale = pixels / WIDTH_M;
  g.setTransform(scale, 0, 0, scale, MARGIN_M * scale, MARGIN_M * scale);
  g.clearRect(-1, -1, WIDTH_M + 1, HEIGHT_M + 1);
  g.lineCap = g.lineJoin = "round";

  g.fillStyle = CHART.floor;
  for (const { box: [left, top, right, bottom] } of ROOMS) g.fillRect(left - 0.04, top - 0.04, right - left + 0.08, bottom - top + 0.08);
  if (seen !== undefined) {
    g.fillStyle = CHART.seen;
    for (let cell = 0; cell < CELLS; cell++) {
      if (!seen[cell] || !isFloor[cell]) continue;
      const [x, y] = centreOf(cell);
      g.fillRect(x - CELL / 2 - 0.015, y - CELL / 2 - 0.015, CELL + 0.03, CELL + 0.03);
    }
  }
  drawLines(g, WALLS.map(([x0, y0, x1, y1]) => [[x0, y0], [x1, y1]]), INK, 0.2);
  drawLines(g, [[...claude.trail, claude.at]], CLAUDE_COLOUR, 0.24);
  if (player) drawLines(g, [[...player.trail, player.at]], PLAYER_COLOUR, 0.24);
  const crosses = claude.lookedAt.flatMap(([x, y]): Point[][] => [
    [[x - 0.3, y - 0.3], [x + 0.3, y + 0.3]],
    [[x + 0.3, y - 0.3], [x - 0.3, y + 0.3]],
  ]);
  drawLines(g, crosses, INK, 0.14);
  if (dog) drawDog(g, clamp(dog[0], DOG_M / 2, HOME_WIDTH - DOG_M / 2), clamp(dog[1], DOG_M / 2, HOME_DEPTH - DOG_M / 2), DOG_M);
  if (seen === undefined) return;
  drawCar(g, claude.at, CLAUDE_COLOUR);
  if (player) drawCar(g, player.at, PLAYER_COLOUR);
}

function drawLines(g: CanvasRenderingContext2D, lines: readonly (readonly Point[])[], colour: string, width: number): void {
  g.beginPath();
  for (const [start, ...rest] of lines) {
    g.moveTo(...start!);
    for (const point of rest) g.lineTo(...point);
  }
  g.strokeStyle = colour;
  g.lineWidth = width;
  g.stroke();
}

function drawCar(g: CanvasRenderingContext2D, [x, y]: Point, colour: string): void {
  g.fillStyle = INK;
  g.fillRect(x - 0.6, y - 0.6, 1.2, 1.2);
  g.fillStyle = colour;
  g.fillRect(x - 0.46, y - 0.46, 0.92, 0.92);
}
