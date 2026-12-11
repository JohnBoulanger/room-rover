import { carAt, segmentAt } from "./frame.ts";
import { fail, fields, list, number, ReplayError, text, type Trial } from "./replay.ts";
import type { Timeline } from "./timeline.ts";

export interface DriveShot {
  readonly alongM: number;
  readonly image: string;
}

export interface LookShot {
  readonly turnDeg: number;
  readonly image: string;
}

export interface Look {
  readonly trailIndex: number;
  readonly shots: readonly LookShot[];
}

export interface TrialViews {
  readonly trial: number;
  readonly houseIndex: number;
  readonly trailLength: number;
  readonly spacingM: number;
  readonly drive: readonly DriveShot[];
  readonly looks: readonly Look[];
}

export interface Views {
  readonly width: number;
  readonly height: number;
  readonly carCameraHeightM: number;
  readonly chaseHeightM: number;
  readonly trials: readonly TrialViews[];
}

export interface ShotChoice {
  readonly image: string;
  readonly alongM: number;
  readonly turnDeg: number | null;
}

const FORMAT = 1;

function count(value: unknown, path: string): number {
  const found = number(value, path);
  return Number.isInteger(found) && found >= 0 ? found : fail(path, "a whole number of 0 or more");
}

function trialViews(value: unknown, path: string): TrialViews {
  const record = fields(value, path);
  const drive = list(record.drive, `${path}.drive`, (entry, at) => {
    const shot = fields(entry, at);
    return { alongM: number(shot.along_m, `${at}.along_m`), image: text(shot.image, `${at}.image`) };
  });
  if (drive.length === 0) fail(`${path}.drive`, "a list with at least one shot");
  if (drive.some((shot, index) => index > 0 && shot.alongM < (drive[index - 1]?.alongM ?? 0))) {
    fail(`${path}.drive`, "sorted by along_m");
  }
  const trailLength = count(record.trail_length, `${path}.trail_length`);
  return {
    trial: count(record.trial, `${path}.trial`),
    houseIndex: count(record.house_index, `${path}.house_index`),
    trailLength,
    spacingM: number(record.spacing_m, `${path}.spacing_m`),
    drive,
    looks: list(record.looks, `${path}.looks`, (entry, at) => {
      const look = fields(entry, at);
      const trailIndex = count(look.trail_index, `${at}.trail_index`);
      if (trailIndex >= trailLength) fail(`${at}.trail_index`, `less than the trail length ${trailLength}`);
      const shots = list(look.shots, `${at}.shots`, (item, where) => {
        const shot = fields(item, where);
        return { turnDeg: number(shot.turn_deg, `${where}.turn_deg`), image: text(shot.image, `${where}.image`) };
      });
      return shots.length > 0 ? { trailIndex, shots } : fail(`${at}.shots`, "a list with at least one shot");
    }),
  };
}

export function parseViews(json: string): Views {
  let data: unknown;
  try {
    data = JSON.parse(json);
  } catch {
    throw new ReplayError("The views file is not JSON.");
  }
  const record = fields(data, "views");
  if (record.views_format !== FORMAT) {
    throw new ReplayError(`This page reads views of format ${FORMAT}. Make them with perception/drive_views.py.`);
  }
  return {
    width: number(record.width, "views.width"),
    height: number(record.height, "views.height"),
    carCameraHeightM: number(record.car_camera_height_m, "views.car_camera_height_m"),
    chaseHeightM: number(record.chase_height_m, "views.chase_height_m"),
    trials: list(record.trials, "views.trials", trialViews),
  };
}

export function viewsOfTrial(views: Views, index: number, trial: Trial): TrialViews | null {
  const found = views.trials.find((entry) => entry.trial === index);
  if (found === undefined) return null;
  if (found.houseIndex !== trial.houseIndex || found.trailLength !== trial.trail.length) {
    throw new ReplayError(
      `The views of row ${index} are of house ${found.houseIndex} with ${found.trailLength} trail points, ` +
        `but the replay row is house ${trial.houseIndex} with ${trial.trail.length}. Open the views made from this replay file.`,
    );
  }
  return found;
}

function nearestDrive(drive: readonly DriveShot[], alongM: number): DriveShot {
  let low = 0;
  let high = drive.length - 1;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    if ((drive[middle]?.alongM ?? 0) < alongM) low = middle + 1;
    else high = middle;
  }
  const after = drive[low];
  const before = drive[low - 1];
  if (after === undefined) throw new RangeError("A trial must have at least one drive shot.");
  return before !== undefined && alongM - before.alongM <= after.alongM - alongM ? before : after;
}

const turnGap = (a: number, b: number) => {
  const gap = Math.abs(a - b) % 360;
  return Math.min(gap, 360 - gap);
};

export function shotAt(views: TrialViews, trial: Trial, timeline: Timeline, time: number): ShotChoice {
  const now = Math.min(Math.max(time, 0), timeline.duration);
  const segment = timeline.segments[segmentAt(timeline, now)];
  const step = trial.steps[segment?.step ?? 0];
  const { drivenM } = carAt(trial, timeline, now);
  if (segment !== undefined && step?.action === "look" && now >= segment.actionStart && now < segment.actionEnd) {
    const look = views.looks.find((entry) => entry.trailIndex === step.trailIndex);
    if (look !== undefined) {
      const turn = (360 * (now - segment.actionStart)) / (segment.actionEnd - segment.actionStart);
      const shot = look.shots.reduce((best, other) => (turnGap(other.turnDeg, turn) < turnGap(best.turnDeg, turn) ? other : best));
      return { image: shot.image, alongM: drivenM, turnDeg: shot.turnDeg };
    }
  }
  const shot = nearestDrive(views.drive, drivenM);
  return { image: shot.image, alongM: shot.alongM, turnDeg: null };
}
