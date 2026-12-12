import { renderChat } from "./chat.ts";
import { type Frame, frameAt } from "./frame.ts";
import { renderMap } from "./map.ts";
import { frameTimes, lookSpans, type Pace, speedAt } from "./pace.ts";
import { parse, type Replay, ReplayError, type Trial } from "./replay.ts";
import { buildTimeline, type Timeline } from "./timeline.ts";
import { parseViews, shotAt, type TrialViews, type Views, viewsOfTrial } from "./views.ts";
import { escape, kindWords, outcomeWords } from "./words.ts";

const SPEEDS = [0.5, 1, 2, 4];
const BACK_GRACE_S = 0.3;

interface Shown {
  readonly replay: Replay;
  readonly index: number;
  readonly trial: Trial;
  readonly timeline: Timeline;
}

interface RecordHandle {
  readonly ready: Promise<void>;
  duration(): number;
  pace(pace: Pace, fps: number, end: number): { times: number[]; speeds: number[] };
  renderAt(seconds: number): Promise<void>;
}

interface CameraViews {
  readonly views: Views;
  readonly address: (image: string) => string;
}

declare global {
  interface Window {
    replay?: RecordHandle;
  }
}

const state = {
  shown: null as Shown | null,
  time: 0,
  playing: false,
  speed: 1,
  clock: 0,
  chat: "",
  camera: null as CameraViews | null,
  trialViews: null as TrialViews | null,
};

function element<T extends HTMLElement>(id: string): T {
  const found = document.getElementById(id);
  if (found === null) throw new Error(`The page has no element #${id}.`);
  return found as T;
}

const page = {
  subtitle: element("subtitle"),
  tabs: element("tabs"),
  searcher: element("searcher"),
  rowsButton: element<HTMLButtonElement>("rows-button"),
  openButton: element<HTMLButtonElement>("open-button"),
  file: element<HTMLInputElement>("file"),
  viewsButton: element<HTMLButtonElement>("views-button"),
  viewsFolder: element<HTMLInputElement>("views-folder"),
  camera: element("camera"),
  chaseView: element<HTMLImageElement>("chase-view"),
  carView: element<HTMLImageElement>("car-view"),
  carCaption: element("car-caption"),
  cameraStatus: element("camera-status"),
  stats: element("stats"),
  map: element("map"),
  chat: element("chat"),
  play: element<HTMLButtonElement>("play"),
  playIcon: element("play-icon"),
  back: element<HTMLButtonElement>("back"),
  next: element<HTMLButtonElement>("next"),
  labels: element("labels"),
  segments: element("segments"),
  knob: element("knob"),
  scrub: element<HTMLInputElement>("scrub"),
  stepCount: element("step-count"),
  speed: element<HTMLButtonElement>("speed"),
  rows: element("rows"),
  rowsClose: element<HTMLButtonElement>("rows-close"),
  rowsList: element("rows-list"),
  landing: element("landing"),
  landingOpen: element<HTMLButtonElement>("landing-open"),
  status: element("status"),
};

const metres = (value: number) => `${value.toFixed(1)} m`;

function findMark(outcome: Frame["finds"][number]["outcome"]): string {
  if (outcome === null) return "";
  return outcome === "success" ? '<b class="found" aria-hidden="true">&#10003;</b>' : '<b class="missed" aria-hidden="true">&#10007;</b>';
}

function drawStats(frame: Frame): void {
  const { mappedM2, drivenM, frontiers, things } = frame.stats;
  page.stats.innerHTML =
    `<span class="heading">The car's map</span><span><b>${mappedM2.toFixed(1)} m²</b> mapped</span>` +
    `<span><b>${metres(drivenM)}</b> driven</span><span><b>${frontiers}</b> frontiers open</span><span><b>${things}</b> things noted</span>`;
}

function buildTabs(trial: Trial): void {
  page.tabs.innerHTML = trial.finds
    .map((find, number) =>
      `<button type="button" role="tab" data-find="${number}" aria-selected="false">${number + 1} · ${escape(kindWords(find.targetKind))}</button>`,
    )
    .join("");
}

function drawTabs(frame: Frame): void {
  for (const tab of page.tabs.querySelectorAll<HTMLElement>("[data-find]")) {
    const selected = String(Number(tab.dataset.find) === frame.find);
    if (tab.getAttribute("aria-selected") !== selected) tab.setAttribute("aria-selected", selected);
  }
}

function drawBar(frame: Frame): void {
  const total = frame.duration || 1;
  const spans = frame.finds.map((find, number) => {
    const end = frame.finds[number + 1]?.start ?? frame.duration;
    return { find, start: find.start, share: (end - find.start) / total };
  });
  page.labels.innerHTML = spans
    .map(({ find, share }, number) => {
      const words = `${escape(kindWords(find.kind))}${find.outcome === null ? "" : ` ${outcomeWords(find.outcome)}`}`;
      return `<span class="${number === frame.find ? "now" : ""}" style="width:${(share * 100).toFixed(2)}%">${findMark(find.outcome)}${words}</span>`;
    })
    .join("");
  page.segments.innerHTML = spans
    .map(({ start, share }) => {
      const filled = Math.min(1, Math.max(0, (frame.time - start) / (share * total || 1)));
      return `<div style="width:${(share * 100).toFixed(2)}%"><i style="width:${(filled * 100).toFixed(1)}%"></i></div>`;
    })
    .join("");
  page.knob.style.left = `${((frame.time / total) * 100).toFixed(2)}%`;
  page.scrub.max = String(frame.duration);
  page.scrub.value = String(frame.time);
  page.stepCount.textContent = `Step ${frame.step + 1} of ${frame.stepCount}`;
  page.speed.textContent = `${state.speed}×`;
  page.play.setAttribute("aria-label", state.playing ? "Pause" : "Play");
  page.playIcon.setAttribute("d", state.playing ? "M2 1.5h3.5v13H2zM8.5 1.5H12v13H8.5z" : "M3 1.5L13 8L3 14.5Z");
}

function setImage(image: HTMLImageElement, address: string): void {
  if (image.getAttribute("src") !== address) image.src = address;
}

function drawCamera(shown: Shown): void {
  const camera = state.camera;
  const own = state.trialViews;
  if (camera === null || own === null) return;
  const shot = shotAt(own, shown.trial, shown.timeline, state.time);
  setImage(page.chaseView, camera.address(`${shot.image}.chase.jpg`));
  setImage(page.carView, camera.address(`${shot.image}.car.jpg`));
  const height = `${(camera.views.carCameraHeightM * 100).toFixed(0)} cm`;
  page.carCaption.textContent = shot.turnDeg === null ? `Car camera, ${height}` : `Car camera, ${height}, turning ${shot.turnDeg}°`;
}

function draw(): void {
  const shown = state.shown;
  if (shown === null) return;
  drawCamera(shown);
  const frame = frameAt(shown.replay, shown.trial, shown.timeline, state.time);
  page.map.innerHTML = renderMap(frame, { width: page.map.clientWidth, height: page.map.clientHeight });
  const chat = renderChat(frame, shown.trial.searcher);
  if (chat !== state.chat) {
    page.chat.innerHTML = chat;
    state.chat = chat;
  }
  drawStats(frame);
  drawTabs(frame);
  drawBar(frame);
}

function drawRows(replay: Replay, chosen: number): void {
  page.rowsList.innerHTML = replay.trials
    .map((trial, index) => {
      const results = trial.finds
        .map((find) => `${escape(kindWords(find.targetKind))} ${outcomeWords(find.outcome)}, SPL ${find.spl.toFixed(2)}`)
        .join(" · ");
      const repeat = trial.repeat > 0 ? `, repeat ${trial.repeat + 1}` : "";
      return `<button type="button" data-trial="${index}" aria-current="${index === chosen}"><span>${escape(trial.searcher)}</span>` +
        `<span>house ${trial.houseIndex}${repeat}</span><small>${results}</small></button>`;
    })
    .join("");
}

function choose(replay: Replay, index: number): void {
  const trial = replay.trials[index];
  if (trial === undefined) throw new ReplayError(`The file has no row number ${index}. It has ${replay.trials.length}.`);
  state.shown = { replay, index, trial, timeline: buildTimeline(replay, trial) };
  state.time = 0;
  state.chat = "";
  page.subtitle.textContent = `Unknown home, house ${trial.houseIndex}`;
  page.searcher.textContent = trial.searcher;
  page.searcher.hidden = false;
  page.rowsButton.hidden = replay.trials.length < 2;
  buildTabs(trial);
  drawRows(replay, index);
  chooseViews();
  draw();
}

function chooseViews(): void {
  const shown = state.shown;
  state.trialViews = null;
  page.cameraStatus.textContent = "";
  if (shown === null || state.camera === null) {
    page.camera.hidden = true;
    document.body.classList.remove("with-views");
    return;
  }
  page.chaseView.removeAttribute("src");
  page.carView.removeAttribute("src");
  try {
    state.trialViews = viewsOfTrial(state.camera.views, shown.index, shown.trial);
    if (state.trialViews === null) page.cameraStatus.textContent = `The camera views have no row ${shown.index + 1}.`;
  } catch (error) {
    if (!(error instanceof ReplayError)) throw error;
    page.cameraStatus.textContent = error.message;
  }
  page.camera.hidden = false;
  document.body.classList.add("with-views");
}

function openViews(text: string, address: (image: string) => string): void {
  try {
    state.camera = { views: parseViews(text), address };
  } catch (error) {
    if (!(error instanceof ReplayError)) throw error;
    state.camera = null;
    page.status.textContent = error.message;
  }
  chooseViews();
  draw();
}

async function openViewsFolder(files: FileList): Promise<void> {
  const byPath = new Map([...files].map((file) => [file.webkitRelativePath.split("/").slice(1).join("/"), file]));
  const manifest = byPath.get("views.json");
  if (manifest === undefined) {
    state.camera = null;
    chooseViews();
    page.cameraStatus.textContent = "The folder has no views.json. Choose the --out folder of perception/drive_views.py.";
    page.camera.hidden = false;
    return;
  }
  const made = new Map<string, string>();
  openViews(await manifest.text(), (image) => {
    const known = made.get(image);
    if (known !== undefined) return known;
    const file = byPath.get(image);
    const address = file === undefined ? "" : URL.createObjectURL(file);
    made.set(image, address);
    return address;
  });
}

async function imageReady(image: HTMLImageElement): Promise<void> {
  if (page.camera.hidden || !image.getAttribute("src")) return;
  try {
    await image.decode();
  } catch {
    throw new ReplayError(`The camera image ${image.getAttribute("src") ?? ""} did not load.`);
  }
}

function firstModelRow(replay: Replay): number {
  return Math.max(0, replay.trials.findIndex((trial) => trial.finds.some((find) => find.messages.length > 0)));
}

function open(text: string, trial: number | null): ReplayError | null {
  try {
    const replay = parse(text);
    page.landing.hidden = true;
    page.viewsButton.hidden = false;
    page.status.textContent = "";
    choose(replay, trial ?? firstModelRow(replay));
    return null;
  } catch (error) {
    if (!(error instanceof ReplayError)) throw error;
    page.landing.hidden = false;
    page.status.textContent = error.message;
    return error;
  }
}

function seek(time: number): void {
  const shown = state.shown;
  if (shown === null) return;
  state.time = Math.min(Math.max(time, 0), shown.timeline.duration);
  if (state.time >= shown.timeline.duration) state.playing = false;
  draw();
}

function tick(now: number): void {
  if (!state.playing) return;
  seek(state.time + ((now - state.clock) / 1000) * state.speed);
  state.clock = now;
  if (state.playing) requestAnimationFrame(tick);
}

function togglePlay(): void {
  const shown = state.shown;
  if (shown === null) return;
  if (!state.playing && state.time >= shown.timeline.duration) state.time = 0;
  state.playing = !state.playing;
  state.clock = performance.now();
  draw();
  if (state.playing) requestAnimationFrame(tick);
}

function stepStarts(): number[] {
  return state.shown?.timeline.segments.map((segment) => segment.start) ?? [];
}

function next(): void {
  const later = stepStarts().find((start) => start > state.time + 0.001);
  seek(later ?? state.shown?.timeline.duration ?? 0);
}

function back(): void {
  seek(stepStarts().findLast((start) => start < state.time - BACK_GRACE_S) ?? 0);
}

async function openFile(file: File): Promise<void> {
  open(await file.text(), null);
}

function wire(): void {
  page.play.addEventListener("click", togglePlay);
  page.back.addEventListener("click", back);
  page.next.addEventListener("click", next);
  page.scrub.addEventListener("input", () => seek(Number(page.scrub.value)));
  page.speed.addEventListener("click", () => {
    state.speed = SPEEDS[(SPEEDS.indexOf(state.speed) + 1) % SPEEDS.length] ?? 1;
    draw();
  });
  page.tabs.addEventListener("click", (event) => {
    const tab = (event.target as HTMLElement).closest<HTMLElement>("[data-find]");
    const start = state.shown?.timeline.finds[Number(tab?.dataset.find)]?.start;
    if (start !== undefined) seek(start);
  });
  page.rowsButton.addEventListener("click", () => (page.rows.hidden = !page.rows.hidden));
  page.rowsClose.addEventListener("click", () => (page.rows.hidden = true));
  page.rowsList.addEventListener("click", (event) => {
    const row = (event.target as HTMLElement).closest<HTMLElement>("[data-trial]");
    if (row !== null && state.shown !== null) {
      state.playing = false;
      choose(state.shown.replay, Number(row.dataset.trial));
      page.rows.hidden = true;
    }
  });
  for (const button of [page.openButton, page.landingOpen]) button.addEventListener("click", () => page.file.click());
  page.viewsButton.addEventListener("click", () => page.viewsFolder.click());
  page.viewsFolder.addEventListener("change", () => {
    const files = page.viewsFolder.files;
    if (files !== null && files.length > 0) void openViewsFolder(files);
  });
  page.file.addEventListener("change", () => {
    const file = page.file.files?.[0];
    if (file !== undefined) void openFile(file);
  });
  window.addEventListener("dragover", (event) => {
    event.preventDefault();
    document.body.classList.add("dragging");
  });
  window.addEventListener("dragleave", () => document.body.classList.remove("dragging"));
  window.addEventListener("drop", (event) => {
    event.preventDefault();
    document.body.classList.remove("dragging");
    const file = event.dataTransfer?.files[0];
    if (file !== undefined) void openFile(file);
  });
  window.addEventListener("keydown", (event) => {
    if (event.target instanceof HTMLInputElement && event.target.type !== "range") return;
    if (event.target instanceof HTMLButtonElement && event.key === " ") return;
    const keys: Record<string, () => void> = { " ": togglePlay, ArrowLeft: back, ArrowRight: next };
    const action = keys[event.key];
    if (action !== undefined) {
      event.preventDefault();
      action();
    }
  });
  window.addEventListener("resize", draw);
}

async function fromAddress(): Promise<void> {
  const query = new URLSearchParams(location.search);
  const address = query.get("replay");
  const trial = query.get("trial");
  if (address === null) {
    if (query.has("record")) throw new ReplayError("Record mode needs ?replay=<url>.");
    return;
  }
  const response = await fetch(address);
  if (!response.ok) throw new ReplayError(`${address} gave ${response.status} ${response.statusText}.`);
  const problem = open(await response.text(), trial === null ? null : Number(trial));
  const views = query.get("views");
  if (views !== null) {
    const manifest = new URL(views, location.href);
    const answer = await fetch(manifest);
    if (!answer.ok) throw new ReplayError(`${views} gave ${answer.status} ${answer.statusText}.`);
    openViews(await answer.text(), (image) => new URL(image, manifest).href);
  }
  if (query.has("record")) {
    if (problem !== null) throw problem;
    if (views !== null && state.trialViews === null) {
      throw new ReplayError(page.cameraStatus.textContent || "The views do not match the replay.");
    }
    await document.fonts.ready;
  }
}

wire();
const loading = fromAddress();
if (new URLSearchParams(location.search).has("record")) {
  document.body.classList.add("recording");
  window.replay = {
    ready: loading,
    duration: () => state.shown?.timeline.duration ?? 0,
    pace: (pace, fps, end) => {
      const shown = state.shown;
      if (shown === null) throw new ReplayError("No replay is open.");
      const spans = lookSpans(shown.trial, shown.timeline);
      const times = frameTimes(spans, pace, fps, end);
      return { times, speeds: times.map((time) => speedAt(spans, pace, time)) };
    },
    renderAt: async (seconds) => {
      seek(seconds);
      await Promise.all([imageReady(page.chaseView), imageReady(page.carView)]);
    },
  };
} else {
  loading.catch((error: unknown) => {
    page.landing.hidden = false;
    page.status.textContent = error instanceof Error ? error.message : String(error);
  });
}
