import "@fontsource/lilita-one/latin.css";
import "@fontsource-variable/figtree/wght.css";
import "./style.css";
import { Controls } from "./controls.ts";
import { Hud } from "./hud.ts";
import { Race } from "./race.ts";
import { type Hides, pickRun, runOf } from "./runs.ts";
import { CHEER_S, World } from "./scene/world.ts";

const LONGEST_STEP_S = 0.05;
// A page that does not move needs few new pictures.
const REST_AFTER_S = { ready: 2, over: 14 };
const REST_FRAMES = 40;

const game = document.getElementById("game")!;
const isStill = window.matchMedia("(prefers-reduced-motion: reduce)");

// ?dog=sofa plays one chosen run, to show it to somebody or to test it.
const chosen = new URLSearchParams(location.search).get("dog");

async function main(world: World): Promise<void> {
  let hides: Hides = chosen?.startsWith("anywhere") ? "anywhere" : "usual";
  let race = new Race((chosen === null ? undefined : await runOf(chosen)) ?? (await pickRun(hides)));
  let isLoading = false;
  let hasCheered = false;

  const deal = async () => {
    race = new Race(await pickRun(hides));
    hasCheered = false;
  };
  const start = async () => {
    if (isLoading) return;
    isLoading = true;
    if (race.phase === "over") await deal();
    isLoading = false;
    controls.letGo();
    race.start();
    game.focus({ preventScroll: true });
  };
  const choose = async (next: Hides) => {
    hides = next;
    hud.showHides(hides);
    if (race.phase === "ready") await deal();
  };
  const controls = new Controls(game, () => race.phase === "count" || race.phase === "race");
  const hud = new Hud(() => void start(), (next) => void choose(next));
  hud.showHides(hides);

  let last = performance.now();
  let frame = 0;
  const loop = (now: number) => {
    requestAnimationFrame(loop);
    const dt = Math.min(LONGEST_STEP_S, Math.max(0, (now - last) / 1000));
    last = now;
    if (import.meta.env.DEV) Object.assign(window, { race });
    const hasNewSize = world.fit();
    const isResting = (race.phase === "ready" || race.phase === "over") && race.clock > REST_AFTER_S[race.phase];
    race.step(dt, controls.drive);
    if (isResting && !hasNewSize && frame++ % REST_FRAMES !== 0) return;
    if (race.phase === "over" && !hasCheered) {
      hasCheered = true;
      if (!isStill.matches) world.celebrate(race.dog);
    }
    const showsCard = race.phase === "over" && (isStill.matches || race.clock > CHEER_S);
    hud.draw(race, dt, showsCard, world.view, world.height);
    world.draw(race, dt, hud.area(world.width, world.height), isStill.matches);
  };
  requestAnimationFrame(loop);
}

try {
  await main(new World(document.getElementById("scene") as HTMLCanvasElement));
} catch (error) {
  document.getElementById("no-3d")!.hidden = false;
  throw error;
}
