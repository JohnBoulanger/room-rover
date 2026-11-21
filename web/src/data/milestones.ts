export const MILESTONE_IDS = [
  "M0",
  "M1",
  "M2",
  "M3",
  "M4",
  "M5",
  "M6",
] as const;

export type MilestoneId = (typeof MILESTONE_IDS)[number];

export type MilestoneStatus = "planned" | "active" | "done";

export type IsoDate = `${number}-${number}-${number}`;

export interface Milestone {
  readonly id: MilestoneId;
  readonly title: string;
  readonly due: IsoDate;
  readonly outcome: string;
  readonly status: MilestoneStatus;
}

export const milestones: readonly Milestone[] = [
  {
    id: "M0",
    due: "2026-12-06",
    title: "Simulation and parts",
    outcome:
      "Parts and a 3D printer are ordered. A simulated car drives and maps a simulated house.",
    status: "active",
  },
  {
    id: "M1",
    due: "2026-12-20",
    title: "Agent in simulation",
    outcome:
      'In simulation, the typed command "go to the kitchen" works. The first eval run is complete.',
    status: "planned",
  },
  {
    id: "M2",
    due: "2027-01-10",
    title: "First drive",
    outcome:
      "The electronics work on the bench. The chassis is printed. The car drives by keyboard.",
    status: "planned",
  },
  {
    id: "M3",
    due: "2027-01-24",
    title: "Autonomous at home",
    outcome:
      "A map of the home exists. Nav2 drives the real car. The agent runs on the car and speaks.",
    status: "planned",
  },
  {
    id: "M4",
    due: "2027-02-07",
    title: "Find my dog",
    outcome:
      "The search task works with the object detector and the image check.",
    status: "planned",
  },
  {
    id: "M5",
    due: "2027-02-21",
    title: "Voice and shell",
    outcome: "Voice input works. The shell is printed.",
    status: "planned",
  },
  {
    id: "M6",
    due: "2027-02-28",
    title: "Demo",
    outcome:
      "Evals on the real car, a demo video, and the write-up are complete.",
    status: "planned",
  },
];

export function activeMilestone(
  list: readonly Milestone[] = milestones,
): Milestone | undefined {
  return list.find((milestone) => milestone.status === "active");
}

export function finalMilestone(
  list: readonly Milestone[] = milestones,
): Milestone | undefined {
  return list.at(-1);
}

export function milestoneById(id: MilestoneId): Milestone | undefined {
  return milestones.find((milestone) => milestone.id === id);
}
