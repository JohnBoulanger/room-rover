// The map in the corner and on the end card: the rooms, both ways, and what Claude has seen.
import { CELL, CELLS, centreOf, isFloor } from "./grid.ts";
import { type Point, ROOMS, WALLS } from "./home.ts";
import { CLAUDE_COLOUR, INK, PLAYER_COLOUR } from "./look.ts";
import type { Race } from "./race.ts";

const WIDTH_M = 27.5;
const HEIGHT_M = 16.5;
const MARGIN_M = 0.25;
const SEEN = "#ffe694";
const CLAUDE_LINE = "#f0b000";
const CROSS = "#8a6400";

export function drawChart(canvas: HTMLCanvasElement, race: Race, isEnd: boolean): void {
  const width = canvas.clientWidth;
  if (width === 0) return;
  const ratio = Math.min(2, window.devicePixelRatio);
  const pixels = Math.round(width * ratio);
  if (canvas.width !== pixels) {
    canvas.width = pixels;
    canvas.height = Math.round((pixels * HEIGHT_M) / WIDTH_M);
  }
  const g = canvas.getContext("2d")!;
  const scale = pixels / WIDTH_M;
  g.setTransform(scale, 0, 0, scale, MARGIN_M * scale, MARGIN_M * scale);
  g.clearRect(-1, -1, WIDTH_M + 1, HEIGHT_M + 1);
  g.lineCap = g.lineJoin = "round";

  g.fillStyle = "#fff";
  for (const { box: [left, top, right, bottom] } of ROOMS) g.fillRect(left - 0.04, top - 0.04, right - left + 0.08, bottom - top + 0.08);
  const { player, claude } = race;
  if (!isEnd) {
    g.fillStyle = SEEN;
    for (let cell = 0; cell < CELLS; cell++) {
      if (!claude.seen[cell] || !isFloor[cell]) continue;
      const [x, y] = centreOf(cell);
      g.fillRect(x - CELL / 2 - 0.015, y - CELL / 2 - 0.015, CELL + 0.03, CELL + 0.03);
    }
  }
  g.beginPath();
  for (const [x0, y0, x1, y1] of WALLS) {
    g.moveTo(x0, y0);
    g.lineTo(x1, y1);
  }
  stroke(g, INK, 0.24);
  drawWay(g, [...claude.trail, claude.at], CLAUDE_LINE, isEnd);
  drawWay(g, [...player.trail, player.at], PLAYER_COLOUR, isEnd);
  for (const [x, y] of claude.lookedAt) {
    g.beginPath();
    g.moveTo(x - 0.3, y - 0.3);
    g.lineTo(x + 0.3, y + 0.3);
    g.moveTo(x + 0.3, y - 0.3);
    g.lineTo(x - 0.3, y + 0.3);
    stroke(g, CROSS, 0.2);
  }
  if (isEnd) return drawDogFace(g, race.dog, 2.3);
  drawArrow(g, claude.at, claude.heading, CLAUDE_COLOUR);
  drawArrow(g, player.at, player.heading, PLAYER_COLOUR);
}

function stroke(g: CanvasRenderingContext2D, colour: string, width: number): void {
  g.strokeStyle = colour;
  g.lineWidth = width;
  g.stroke();
}

function drawWay(g: CanvasRenderingContext2D, way: readonly Point[], colour: string, isEnd: boolean): void {
  g.beginPath();
  way.forEach(([x, y]) => g.lineTo(x, y));
  stroke(g, colour, isEnd ? 0.24 : 0.2);
}

function drawArrow(g: CanvasRenderingContext2D, at: Point, heading: number, colour: string): void {
  g.save();
  g.translate(...(at as [number, number]));
  g.rotate(heading);
  g.scale(1.5, 1.5);
  g.beginPath();
  g.moveTo(0.62, 0);
  g.lineTo(-0.42, 0.42);
  g.lineTo(-0.2, 0);
  g.lineTo(-0.42, -0.42);
  g.closePath();
  g.fillStyle = colour;
  g.fill();
  stroke(g, INK, 0.1);
  g.restore();
}

const EAR = "M-11 -15C-18 -18-24 -11-24 -3C-25 3-22 6-24 10C-22 13-24 17-21 20C-19 23-16 21-15 23C-12 23-12 19-11 16C-9 10-11 4-9 -1C-8 -7-7 -12-11 -15Z";
const PATCH = "M-14 -5C-15 -13-9 -18-3 -17C-2 -12-4 -6-8 -2C-11 0-13 -2-14 -5Z";

// The face of the dog, drawn from the left half and its mirror image.
function drawDogFace(g: CanvasRenderingContext2D, [x, y]: Point, size: number): void {
  const [line, chestnut, cream] = ["#5a2c12", "#b5562b", "#fffaf3"];
  const oval = (cx: number, cy: number, rx: number, ry: number, colour: string, edge = 0) => {
    g.beginPath();
    g.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    g.fillStyle = colour;
    g.fill();
    if (edge > 0) stroke(g, line, edge);
  };
  const bothSides = (draw: () => void) => {
    draw();
    g.save();
    g.scale(-1, 1);
    draw();
    g.restore();
  };
  g.save();
  g.translate(x, y);
  g.scale(size / 48, size / 48);
  oval(0, 15, 14, 8, cream, 1.4);
  bothSides(() => oval(-6, 21, 4.5, 3, cream, 1.3));
  oval(0, -3, 15, 14, cream, 1.4);
  bothSides(() => {
    g.fillStyle = chestnut;
    g.fill(new Path2D(PATCH));
  });
  oval(0, -13.5, 2.2, 1.7, chestnut);
  bothSides(() => {
    const ear = new Path2D(EAR);
    g.fillStyle = chestnut;
    g.fill(ear);
    g.strokeStyle = line;
    g.lineWidth = 1.4;
    g.stroke(ear);
  });
  bothSides(() => {
    oval(-6, -5, 3.3, 3.3, "#2b1a12");
    oval(-5, -6.2, 1.1, 1.1, "#fff");
  });
  oval(0, 3.5, 6.5, 4.8, cream);
  oval(0, 1.4, 2.7, 2, "#1d1d1d");
  oval(0, 7.2, 1.5, 1.3, "#ef8080");
  g.restore();
}
