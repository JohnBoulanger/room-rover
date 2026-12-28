// Shared by the tests: all recorded runs, and a driver that takes your car along the shortest way.
import { isAtTheDog, shortestWay } from "../src/grid.ts";
import type { Point } from "../src/home.ts";
import type { Drive, PlayerCar } from "../src/player.ts";
import { Route } from "../src/route.ts";
import type { Run } from "../src/run.ts";

const files = import.meta.glob<Run>("../src/runs/*.json", { import: "default", eager: true });
export const RUNS: readonly Run[] = Object.values(files);
export const runTo = (id: string): Run => RUNS.find((run) => run.id === id)!;

export const DT = 1 / 30;

export function driverTo(player: PlayerCar, dog: Point): () => Drive {
  const end = shortestWay(player.at, (point) => isAtTheDog(point, dog))!.at(-1)!;
  const route = new Route(player.at, end);
  return () => route.drive(player);
}
