// The small map in the corner and on the end card: the rooms, the ways, and what Claude has seen.
// It is a small picture of flat squares, and the page shows each square as whole screen pixels.
import { cellAt } from "./grid.ts";
import { HOME_DEPTH, HOME_WIDTH, type Point, roomAt, WALLS } from "./home.ts";
import { CHART, CLAUDE_COLOUR, INK, PLAYER_COLOUR } from "./look.ts";
import { clamp } from "./motion.ts";

const SQUARE_M = 0.4;
const MARGIN = 1;
export const CHART_COLUMNS = Math.ceil(HOME_WIDTH / SQUARE_M) + 1 + 2 * MARGIN;
export const CHART_ROWS = Math.ceil(HOME_DEPTH / SQUARE_M) + 1 + 2 * MARGIN;

const DOG = ["bb.ww.bb", "bbbwwbbb", "bbwwwwbb", "bbkwwkbb", "bbwwwwbb", "bbwkkwbb", ".bwwwwb.", "...pp..."];
const DOG_COLOURS: Record<string, string> = { b: "#b4602f", w: "#fff8ee", k: "#241612", p: "#f08a8a" };
// The light squares around a cross keep it apart from the ways. They leave the walls as they are.
const CROSS = [".fff.", "fkfkf", "ffkff", "fkfkf", ".fff."];
const CAR = ["kkkkk", "kccck", "kccck", "kccck", "kkkkk"];

type Way = { at: Point; trail: readonly Point[] };
type Square = readonly [column: number, row: number];
// A map with `seen` belongs to a search that goes on, so it also shows where the cars are.
type MapNow = { claude: Way & { lookedAt: readonly Point[] }; player?: Way; seen?: Uint8Array; dog?: Point };

const squareOf = ([x, y]: Point): Square => [Math.round(x / SQUARE_M) + MARGIN, Math.round(y / SQUARE_M) + MARGIN];

// The rooms never change, so each square looks up its place in the home only one time.
const PLACES = Array.from({ length: CHART_COLUMNS * CHART_ROWS }, (_, i): number | undefined => {
  const point: Point = [((i % CHART_COLUMNS) - MARGIN) * SQUARE_M, (Math.floor(i / CHART_COLUMNS) - MARGIN) * SQUARE_M];
  return roomAt(point) === undefined ? undefined : cellAt(point);
});

// The colour of each square of the map, row by row. A square outside the home has none.
export function chartSquares({ claude, player, seen, dog }: MapNow): (string | undefined)[] {
  const squares = PLACES.map((cell) => (cell === undefined ? undefined : seen?.[cell] ? CHART.seen : CHART.floor)) as (string | undefined)[];
  const put = ([column, row]: Square, colour: string) => {
    const i = row * CHART_COLUMNS + column;
    if (column < 0 || row < 0 || column >= CHART_COLUMNS || row >= CHART_ROWS) return;
    if (colour !== CHART.floor || squares[i] !== INK) squares[i] = colour;
  };
  const line = (points: readonly Point[], colour: string) => {
    points.forEach((point, i) => {
      for (const square of between(squareOf(points[i - 1] ?? point), squareOf(point))) put(square, colour);
    });
  };
  const stamp = (rows: readonly string[], [column, row]: Square, colours: Record<string, string>) => {
    const [left, top] = [column - (rows[0]!.length >> 1), row - (rows.length >> 1)];
    rows.forEach((dots, y) => [...dots].forEach((dot, x) => void (dot !== "." && put([left + x, top + y], colours[dot]!))));
  };

  for (const [x0, y0, x1, y1] of WALLS) line([[x0, y0], [x1, y1]], INK);
  line([...claude.trail, claude.at], CLAUDE_COLOUR);
  if (player) line([...player.trail, player.at], PLAYER_COLOUR);
  for (const point of claude.lookedAt) stamp(CROSS, squareOf(point), { k: INK, f: CHART.floor });
  if (dog) {
    const [column, row] = squareOf(dog);
    stamp(DOG, [clamp(column, 4, CHART_COLUMNS - 4), clamp(row, 4, CHART_ROWS - 4)], DOG_COLOURS);
  }
  if (seen === undefined) return squares;
  stamp(CAR, squareOf(claude.at), { k: INK, c: CLAUDE_COLOUR });
  if (player) stamp(CAR, squareOf(player.at), { k: INK, c: PLAYER_COLOUR });
  return squares;
}

// The squares on a straight line, with no gap.
function between([x0, y0]: Square, [x1, y1]: Square): Square[] {
  const steps = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
  return Array.from({ length: steps + 1 }, (_, i): Square => {
    const part = steps === 0 ? 0 : i / steps;
    return [Math.round(x0 + (x1 - x0) * part), Math.round(y0 + (y1 - y0) * part)];
  });
}

export function drawChart(canvas: HTMLCanvasElement, now: MapNow): void {
  canvas.style.aspectRatio = `${CHART_COLUMNS / CHART_ROWS}`;
  const [width, height] = [canvas.clientWidth, canvas.clientHeight].map((size) => Math.round(size * window.devicePixelRatio)) as [number, number];
  if (width === 0) return;
  if (canvas.width !== width || canvas.height !== height) [canvas.width, canvas.height] = [width, height];
  const g = canvas.getContext("2d")!;
  g.clearRect(0, 0, width, height);
  // Each square is a whole number of screen pixels, so all have the same size and a clean edge.
  const size = Math.max(1, Math.min(Math.floor(width / CHART_COLUMNS), Math.floor(height / CHART_ROWS)));
  const [left, top] = [(width - size * CHART_COLUMNS) >> 1, (height - size * CHART_ROWS) >> 1];
  chartSquares(now).forEach((colour, i) => {
    if (colour === undefined) return;
    g.fillStyle = colour;
    g.fillRect(left + (i % CHART_COLUMNS) * size, top + Math.floor(i / CHART_COLUMNS) * size, size, size);
  });
}
