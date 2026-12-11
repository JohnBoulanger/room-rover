import type { Faded, Frame } from "./frame.ts";
import type { Cell, Point, Wall } from "./replay.ts";
import type { Box } from "./timeline.ts";
import { DOG_KIND, DOG_PX, dogMark } from "./dog.ts";
import { areaWords, escape, kindWords } from "./words.ts";

export interface Size {
  readonly width: number;
  readonly height: number;
}

const TINTS: Readonly<Record<string, string>> = {
  Kitchen: "#ffe5cc",
  LivingRoom: "#d7f1e0",
  Bedroom: "#e6e1fb",
  Bathroom: "#d6ebfa",
};
const NOT_NAMED = "#eceef2";
const FRONTIER_PX = 15;
const THING_PX = 7;
const CHIP_CHAR_PX = 6.6;
const LABEL_CHAR_PX = 4.4;
const LABEL_HEIGHT_PX = 10;
const TARGET_CHAR_PX = 5;
const CHIP_GAP_PX = 16;
const CHIP_HEIGHT_PX = 26;
const CAR_PX = 10;

interface Room {
  readonly left: number;
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
}

const apart = (a: Room, b: Room) => a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom;

class Labels {
  private readonly taken: Room[] = [];

  hold(x: number, y: number, text: string, charPx: number): void {
    this.taken.push(this.roomOf(x, y, text, charPx));
  }

  holdRoom(room: Room): void {
    this.taken.push(room);
  }

  take(x: number, y: number, text: string, charPx: number): boolean {
    const room = this.roomOf(x, y, text, charPx);
    const free = this.covers(room) === 0;
    if (free) this.taken.push(room);
    return free;
  }

  covers(room: Room): number {
    return this.taken.filter((other) => !apart(room, other)).length;
  }

  private roomOf(x: number, y: number, text: string, charPx: number): Room {
    const half = (text.length * charPx) / 2;
    return { left: x - half, top: y - LABEL_HEIGHT_PX, right: x + half, bottom: y + 2 };
  }
}

interface View {
  readonly x: (metres: number) => number;
  readonly y: (metres: number) => number;
  readonly scale: number;
}

const round = (value: number) => Math.round(value * 10) / 10;

function viewOf(box: Box, size: Size): View {
  const scale = Math.min(size.width / (box.maxX - box.minX), size.height / (box.maxY - box.minY));
  const middleX = (box.minX + box.maxX) / 2;
  const middleY = (box.minY + box.maxY) / 2;
  return {
    x: (metres) => round((metres - middleX) * scale + size.width / 2),
    y: (metres) => round(size.height / 2 - (metres - middleY) * scale),
    scale,
  };
}

function cellRuns(cells: readonly Cell[], view: View, size: number): string {
  const rows = new Map<number, number[]>();
  for (const cell of cells) rows.set(cell.row, [...(rows.get(cell.row) ?? []), cell.column]);
  let path = "";
  for (const [row, columns] of rows) {
    columns.sort((a, b) => a - b);
    let first = 0;
    columns.forEach((column, index) => {
      if (columns[index + 1] === column + 1) return;
      const left = view.x((columns[first] ?? column) * size);
      const right = view.x((column + 1) * size);
      path += `M${left} ${view.y((row + 1) * size)}H${right}V${view.y(row * size)}H${left}Z`;
      first = index + 1;
    });
  }
  return path;
}

function floor(frame: Frame, view: View): string {
  const size = frame.cellSizeM;
  const tint = (cell: Cell) => TINTS[frame.kinds.get(cell.area) ?? ""] ?? NOT_NAMED;
  const solid = new Map<string, Cell[]>();
  const fading: string[] = [];
  for (const { item, alpha } of frame.cells) {
    if (alpha >= 1) {
      solid.set(tint(item), [...(solid.get(tint(item)) ?? []), item]);
    } else {
      const x = view.x(item.column * size);
      const y = view.y((item.row + 1) * size);
      const side = round(size * view.scale + 0.4);
      fading.push(`<rect x="${x}" y="${y}" width="${side}" height="${side}" fill="${tint(item)}" fill-opacity="${alpha.toFixed(2)}"/>`);
    }
  }
  const paths = [...solid].map(([fill, cells]) => `<path fill="${fill}" d="${cellRuns(cells, view, size)}"/>`);
  return paths.join("") + fading.join("");
}

function walls(shown: readonly Faded<Wall>[], view: View): string {
  const line = (wall: Wall) => `M${view.x(wall.from[0])} ${view.y(wall.from[1])}L${view.x(wall.to[0])} ${view.y(wall.to[1])}`;
  const solid = shown.filter(({ alpha }) => alpha >= 1).map(({ item }) => line(item)).join("");
  const fading = shown
    .filter(({ alpha }) => alpha < 1)
    .map(({ item, alpha }) => `<path class="wall" d="${line(item)}" stroke-opacity="${alpha.toFixed(2)}"/>`);
  return `<path class="wall" d="${solid}"/>${fading.join("")}`;
}

function ring(frame: Frame, view: View): string {
  const parts: string[] = [];
  if (frame.ring !== null) {
    const { centre, radius, alpha } = frame.ring;
    parts.push(`<circle class="ring" cx="${view.x(centre[0])}" cy="${view.y(centre[1])}" r="${round(radius * view.scale)}" stroke-opacity="${alpha.toFixed(2)}"/>`);
  }
  if (frame.sight !== null) {
    const { centre, radius, alpha } = frame.sight;
    parts.push(`<circle class="sight" cx="${view.x(centre[0])}" cy="${view.y(centre[1])}" r="${round(radius * view.scale)}" opacity="${alpha.toFixed(2)}"/>`);
  }
  return parts.join("");
}

function things(frame: Frame, view: View, labels: Labels): string {
  return frame.things
    .filter((thing) => thing.furniture && thing.kind !== frame.target)
    .map((thing) => {
      const x = view.x(thing.position[0]);
      const y = view.y(thing.position[1]);
      const half = THING_PX / 2;
      const name = kindWords(thing.kind);
      const labelY = round(y + half + 9);
      const label = labels.take(x, labelY, name, LABEL_CHAR_PX) ? `<text class="thing-name" x="${x}" y="${labelY}">${escape(name)}</text>` : "";
      return `<rect class="thing" x="${round(x - half)}" y="${round(y - half)}" width="${THING_PX}" height="${THING_PX}" rx="1.5"/>${label}`;
    })
    .join("");
}

function frontiers(frame: Frame, view: View): string {
  return frame.frontiers
    .map(({ position, chosen }) => {
      const x = view.x(position[0]);
      const y = view.y(position[1]);
      const label = chosen === null ? "" : `<text class="frontier-name" x="${x}" y="${round(y - FRONTIER_PX - 5)}">${escape(chosen)}</text>`;
      return `<circle class="frontier${chosen === null ? "" : " chosen"}" cx="${x}" cy="${y}" r="${FRONTIER_PX}"/>` +
        `<circle class="frontier-dot" cx="${x}" cy="${y}" r="3"/>${label}`;
    })
    .join("");
}

function areas(frame: Frame, view: View, labels: Labels): string {
  return frame.areas
    .map((area) => {
      const x = view.x(area.point[0]);
      const y = view.y(area.point[1]);
      const kind = frame.kinds.get(area.id);
      labels.hold(x, y, kind ?? `${areaWords(area.id)} · not named`, 6);
      labels.hold(x, y + 11, areaWords(area.id), 5);
      return kind === undefined
        ? `<text class="area-dim" x="${x}" y="${y}">${escape(areaWords(area.id))} · not named</text>`
        : `<text class="area" x="${x}" y="${y}">${escape(kindWords(kind))}</text>` +
            `<text class="area-id" x="${x}" y="${round(y + 11)}">${escape(areaWords(area.id))}</text>`;
    })
    .join("");
}

function markers(frame: Frame, view: View, labels: Labels): string {
  const targets = frame.things
    .filter((thing) => thing.kind === frame.target)
    .map((thing) => {
      const x = view.x(thing.position[0]);
      const y = view.y(thing.position[1]);
      const name = kindWords(thing.kind);
      if (thing.kind === DOG_KIND) {
        const half = DOG_PX / 2;
        labels.holdRoom({ left: x - half, top: y - half, right: x + half + 4 + name.length * TARGET_CHAR_PX, bottom: y + half });
        return `<circle class="pulse" cx="${x}" cy="${y}" r="${half + 4}"/>${dogMark(x, y)}` +
          `<text class="target-name" x="${round(x + half + 4)}" y="${round(y - half + 10)}">${escape(name)}</text>`;
      }
      labels.holdRoom({ left: x - 13, top: y - 21, right: x + 10 + name.length * TARGET_CHAR_PX, bottom: y + 13 });
      return `<circle class="pulse" cx="${x}" cy="${y}" r="13"/><circle class="target" cx="${x}" cy="${y}" r="6"/>` +
        `<text class="target-name" x="${round(x + 10)}" y="${round(y - 9)}">${escape(name)}</text>`;
    });
  const missed = frame.wasHere.map((thing) => {
    const x = view.x(thing.position[0]);
    const y = view.y(thing.position[1]);
    const name = `${kindWords(thing.kind)} was here`;
    labels.holdRoom({ left: x - 8, top: y - 8, right: x + 10 + name.length * TARGET_CHAR_PX, bottom: y + 8 });
    return `<circle class="was-here" cx="${x}" cy="${y}" r="7"/>` +
      `<path class="was-here-cross" d="M${x - 3.5} ${y - 3.5}l7 7m0 -7l-7 7"/>` +
      `<text class="was-here-name" x="${round(x + 10)}" y="${round(y + 4)}">${escape(name)}</text>`;
  });
  return targets.join("") + missed.join("");
}

function trail(points: readonly Point[], view: View): string {
  return `<polyline class="trail" points="${points.map((point) => `${view.x(point[0])},${view.y(point[1])}`).join(" ")}"/>`;
}

function chip(frame: Frame, view: View, size: Size, labels: Labels): string {
  const width = round(frame.chip.length * CHIP_CHAR_PX + 24);
  const carX = view.x(frame.car[0]);
  const carY = view.y(frame.car[1]);
  const [right, left, middle] = [carX + CHIP_GAP_PX, carX - CHIP_GAP_PX - width, carX - width / 2];
  const [below, above, level] = [carY + 14, carY - 14 - CHIP_HEIGHT_PX, carY - CHIP_HEIGHT_PX / 2];
  const sides = [
    [right, below],
    [right, above],
    [left, below],
    [left, above],
    [middle, below],
    [middle, above],
    [right, level],
    [left, level],
  ].map(([left = 0, top = 0]) => {
    const x = Math.min(Math.max(left, 4), size.width - width - 4);
    const y = Math.min(Math.max(top, 4), size.height - CHIP_HEIGHT_PX - 4);
    return { x, y, covered: labels.covers({ left: x, top: y, right: x + width, bottom: y + CHIP_HEIGHT_PX }) };
  });
  const { x, y } = sides.reduce((best, side) => (side.covered < best.covered ? side : best));
  labels.holdRoom({ left: x, top: y, right: x + width, bottom: y + CHIP_HEIGHT_PX });
  return `<g class="chip" transform="translate(${round(x)} ${round(y)})"><rect width="${width}" height="${CHIP_HEIGHT_PX}" rx="13"/>` +
    `<text x="12" y="17">${escape(frame.chip)}</text></g>`;
}

export function renderMap(frame: Frame, size: Size): string {
  const view = viewOf(frame.camera, size);
  const labels = new Labels();
  const areaLabels = areas(frame, view, labels);
  const targetMarks = markers(frame, view, labels);
  const [carX, carY] = [view.x(frame.car[0]), view.y(frame.car[1])];
  labels.holdRoom({ left: carX - CAR_PX, top: carY - CAR_PX, right: carX + CAR_PX, bottom: carY + CAR_PX });
  const actionChip = chip(frame, view, size, labels);
  const thingMarks = things(frame, view, labels);
  const empty = frame.cells.length === 0
    ? `<text class="empty" x="${size.width / 2}" y="${round(size.height * 0.75)}">Nothing is on the map yet. The first lidar scan comes next.</text>`
    : "";
  const looks = frame.looks.map((point) => `<circle class="look" cx="${view.x(point[0])}" cy="${view.y(point[1])}" r="4"/>`);
  const car = `<circle class="car" cx="${carX}" cy="${carY}" r="7.5"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size.width}" height="${size.height}" viewBox="0 0 ${size.width} ${size.height}" role="img" aria-label="The map of the car at ${frame.time.toFixed(1)} s">` +
    floor(frame, view) + ring(frame, view) + walls(frame.walls, view) + trail(frame.trail, view) + looks.join("") +
    thingMarks + frontiers(frame, view) + areaLabels + car + targetMarks + actionChip +
    empty + "</svg>";
}
