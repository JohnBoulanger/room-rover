// The house tour on the page: a panel with the words, the chart, and the picture of each room.
import picture from "../../../docs/images/dog-under-dining-table.jpg";
import { ROOMS } from "../home.ts";
import { besidePanel, byId, howToDrive, showScene, write } from "../page.ts";
import type { Picture } from "../picture.ts";
import type { Drive } from "../player.ts";
import { type Chart, ORDER, STOPS, Tour } from "../tour.ts";
import type { View } from "./view.ts";

const CODE = "https://github.com/JohnBoulanger/room-rover";
const RACE = { to: "race", words: "Race Claude" };
const HINT_M = 3;

const wordsOf = (value: number, unit: string | undefined): string =>
  unit !== undefined ? `${value} ${unit}` : value < 1 ? value.toFixed(3) : String(value);

function chartOf({ title, bars }: Chart): HTMLElement {
  const figure = document.createElement("figure");
  figure.append(Object.assign(document.createElement("figcaption"), { textContent: title }));
  // A score ends at 1, so its bar shows the part of the best possible. Other bars fit the longest.
  const most = bars.every((bar) => bar.value < 1 && bar.unit === undefined) ? 1 : Math.max(...bars.map((bar) => bar.value));
  for (const { name, value, who, unit } of bars) {
    const row = document.createElement("p");
    const line = Object.assign(document.createElement("i"), { className: who });
    line.style.width = `${(value / most) * 100}%`;
    row.append(
      Object.assign(document.createElement("span"), { textContent: name }),
      Object.assign(document.createElement("b"), { textContent: wordsOf(value, unit) }),
      line,
    );
    figure.append(row);
  }
  return figure;
}

export class TourView implements View {
  private readonly tour: Tour;
  private written: string | undefined;

  constructor(tour: Tour) {
    this.tour = tour;
    byId("stop-next").onclick = () => tour.goToNext();
  }

  isDriving(): boolean {
    return true;
  }

  step(dt: number, drive: Drive): void {
    this.tour.step(dt, drive);
  }

  write(): void {
    showScene("tour");
    const { room, visited, player, isDone } = this.tour;
    write("news", "");
    write("how", player.driven < HINT_M ? howToDrive() : "");
    write("stop-count", isDone ? "You saw all rooms" : `${visited.size} of ${ORDER.length} rooms`);
    if (this.written === room) return;
    this.written = room;
    const { title, text, charts = [], note, picture: hasPicture } = STOPS[room];
    const link = STOPS[room].link ?? (isDone ? RACE : undefined);
    byId("stop-title").parentElement!.scrollTop = 0;
    write("stop-room", ROOMS.find(({ id }) => id === room)!.name);
    write("stop-title", title);
    write("stop-text", text);
    write("stop-note", note ?? "");
    byId("stop-charts").replaceChildren(...charts.map(chartOf));
    const image = byId<HTMLImageElement>("stop-picture");
    image.hidden = hasPicture === undefined;
    if (hasPicture) image.src = picture;
    const place = byId<HTMLAnchorElement>("stop-link");
    place.hidden = link === undefined;
    if (link === undefined) return;
    place.href = link.to === "code" ? CODE : `#${link.to}`;
    place.textContent = link.words;
  }

  picture(): Picture {
    const { player, dog, isDogWalking } = this.tour;
    return {
      style: "home",
      player: { ...player, trail: [] },
      dog: { at: dog, towards: player.at, mood: isDogWalking ? "walks" : "sits" },
      shot: { kind: "follow", at: player.at, area: besidePanel() },
    };
  }
}
