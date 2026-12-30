// Starts the page and runs one view at a time. The part of the address after # names the view, so
// each view has its own link and the back button works.
import "@fontsource/jersey-10/latin-400.css";
import "./style.css";
import { Controls } from "./controls.ts";
import { HIDING_SPOTS, type Spot } from "./home.ts";
import { byId, dressPage } from "./page.ts";
import { isStandIn, type Run } from "./run.ts";
import { another, goodRun, pickRun, runOf } from "./runs.ts";
import { World } from "./scene/world.ts";
import { AboutView } from "./views/about.ts";
import { homeView } from "./views/home.ts";
import { RaceView } from "./views/race.ts";
import { RideView } from "./views/ride.ts";
import { RobotView } from "./views/robot.ts";
import type { View } from "./views/view.ts";

const LONGEST_STEP_S = 0.05;
const stillness = window.matchMedia("(prefers-reduced-motion: reduce)");

// ?dog=sofa plays one chosen search, to show it to somebody or to test it.
const chosen = new URLSearchParams(location.search).get("dog");
const nextRun = async (pick = pickRun): Promise<Run> => (chosen === null ? undefined : await runOf(chosen)) ?? (await pick());

let view: View = homeView();
// The last race, so that "Ride with Claude" shows how Claude did in it when Claude found the dog.
let lastRun: Run | undefined;
// "Other search" was pressed.
let wantsOther = false;
let lastSpot: Spot | undefined;
let asked = 0;

async function open(world: World, controls: Controls): Promise<void> {
  const mine = ++asked;
  const next = await viewFor(location.hash.slice(1), () => void open(world, controls));
  // The visitor can ask for another view while a search loads.
  if (mine !== asked) return;
  view = next;
  hasParty = false;
  controls.letGo();
  byId("stop-photo").hidden = true;
  world.cut();
  byId("game").focus({ preventScroll: true });
}

async function viewFor(name: string, again: () => void): Promise<View> {
  const isStill = stillness.matches;
  switch (name) {
    case "race":
      lastRun = await nextRun();
      noteStandIn(lastRun);
      byId("again").onclick = again;
      return new RaceView(lastRun, isStill);
    case "ride": {
      const wasGood = lastRun !== undefined && lastRun.found_at !== null;
      const isOther = wantsOther;
      wantsOther = false;
      const run = isOther ? await nextRun() : wasGood ? lastRun! : await nextRun(goodRun);
      noteStandIn(run);
      return new RideView(run, isStill, () => {
        wantsOther = true;
        again();
      });
    }
    case "about":
      return new AboutView(isStill);
    case "robot":
      lastSpot = another(HIDING_SPOTS, lastSpot);
      byId("robot-again").onclick = again;
      return new RobotView(HIDING_SPOTS.find(({ id }) => id === chosen) ?? lastSpot);
    default:
      return homeView();
  }
}

// The note is hidden in index.html, so that it never shows over a search of Claude.
const noteStandIn = (run: Run): void => void byId("stand-in").classList.toggle("is-gone", !isStandIn(run));

let hasParty = false;

function run(world: World, controls: Controls): void {
  let last = performance.now();
  const loop = (now: number) => {
    requestAnimationFrame(loop);
    const dt = Math.min(LONGEST_STEP_S, Math.max(0, (now - last) / 1000));
    last = now;
    view.step(dt, controls.drive());
    view.write(world.view);
    const party = hasParty ? undefined : view.party?.();
    if (party !== undefined) {
      hasParty = true;
      controls.letGo();
      if (!stillness.matches) world.celebrate(party.at);
    }
    world.draw(view.picture(), dt, stillness.matches);
    if (import.meta.env.DEV) Object.assign(window, { view, world });
  };
  requestAnimationFrame(loop);
}

try {
  dressPage();
  const world = new World(byId<HTMLCanvasElement>("scene"));
  const controls = new Controls(byId("game"), byId("stick"), () => view.isDriving());
  window.addEventListener("hashchange", () => void open(world, controls));
  await open(world, controls);
  run(world, controls);
} catch (error) {
  byId("no-3d").hidden = false;
  throw error;
}
