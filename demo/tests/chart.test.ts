import { describe, expect, it } from "vitest";
import { CHART_COLUMNS, CHART_ROWS, chartSquares } from "../src/chart.ts";
import { HOME_DEPTH, HOME_WIDTH, PLAYER_START, type Point } from "../src/home.ts";
import { CLAUDE_COLOUR, INK, PLAYER_COLOUR } from "../src/look.ts";
import { RUNS, runTo } from "./play.ts";

const { dog, trail } = runTo("sofa");
const claude = { at: trail.at(-1)!, trail, lookedAt: [] as Point[] };
const count = (squares: readonly (string | undefined)[], colour: string) => squares.filter((one) => one === colour).length;

describe("the small map", () => {
  it("draws a way with no gap: each square touches the next one", () => {
    const squares = chartSquares({ claude });
    const way = squares.flatMap((colour, i) => (colour === CLAUDE_COLOUR ? [[i % CHART_COLUMNS, Math.floor(i / CHART_COLUMNS)] as const] : []));
    const reached = [way[0]!];
    for (const [x, y] of reached) {
      reached.push(...way.filter((one) => !reached.includes(one) && Math.abs(one[0] - x) <= 1 && Math.abs(one[1] - y) <= 1));
    }
    expect(way.length).toBeGreaterThan(10);
    expect(reached.length).toBe(way.length);
  });

  it("marks each look with a cross of five dark squares", () => {
    const [before, after] = [[], [[4, 4] as Point]].map((lookedAt) => chartSquares({ claude: { at: PLAYER_START, trail: [], lookedAt } }));
    expect(count(after!, INK) - count(before!, INK)).toBe(5);
  });

  it.each(RUNS)("shows the whole face of the dog: $id", (run) => {
    const plain = chartSquares({ claude });
    const squares = chartSquares({ claude, dog: run.dog });
    expect(count(squares, "#f08a8a") - count(plain, "#f08a8a")).toBe(2);
    expect(count(squares, "#241612")).toBe(4);
  });

  it("shows both cars in a race, also in a corner of the home", () => {
    const seen = new Uint8Array(HOME_WIDTH * HOME_DEPTH * 16);
    const squares = chartSquares({ claude: { at: [0.3, 0.3], trail: [], lookedAt: [] }, player: { at: [HOME_WIDTH - 0.3, 1], trail: [] }, seen, dog });
    expect(count(squares, CLAUDE_COLOUR)).toBe(9);
    expect(count(squares, PLAYER_COLOUR)).toBe(9);
    expect(squares.length).toBe(CHART_COLUMNS * CHART_ROWS);
  });
});
