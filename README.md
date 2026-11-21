# ai-car

A small robot car for my home. It takes spoken commands, drives itself on a map of the rooms, and searches for things such as my dog.

Status: planning is complete. No hardware exists yet. The roadmap is in [`web/src/data/milestones.ts`](web/src/data/milestones.ts).

## How it works

- **Car.** A Raspberry Pi 5 runs ROS 2 Jazzy. A lidar builds the map. Nav2 plans the paths, limits the speed, and stops for obstacles.
- **Agent.** A Strands agent chooses goals through a small set of tools. It cannot command the motors.
- **Models.** Claude on Amazon Bedrock makes the decisions and checks images. An object detector runs on a local GPU.

Three rules shape the project:

1. Simulation first. Every behaviour runs and is tested on a PC without the car.
2. Measured. Each task has an eval that reports success rate, time, and cost.
3. Explained. Every design choice has a [decision record](web/src/content/decisions/). Every part has an [explainer](web/src/content/explainers/).

## Set up

You need Git, Python 3.12, [uv](https://docs.astral.sh/uv/), and Node 24.

```sh
uv run poe setup            # install the website dependencies and turn on the commit hook
uv run poe check            # run every check that CI runs
npm --prefix web run dev    # serve the website at http://localhost:4321
```

The commit hook and CI both run `uv run poe check`. `uv run poe format` fixes the Python formatting.

## Layout

| Path | Content |
| --- | --- |
| `packages/core` | `car_core`: positions, named places, and the ports. A port is a small interface between the agent and the car. |
| `packages/sim` | `car_sim`: a fake world in plain Python that implements the ports. |
| `packages/agent` | `car_agent`: the tools that the LLM agent calls. |
| `tests/` | Tests for repository rules, such as "every dependency has a stated reason". |
| `web/` | The website: showcase, dev log, decision records, and explainers. |
| `docs/bom.md` | The parts list (draft). |
| `docs/stack.toml` | Every dependency and the reason for it. |

Planned, not yet present: `ros2_ws/` (ROS 2 packages), `firmware/` (microcontroller code), `cad/` (chassis and shell), `infra/` (AWS resources), and an evals package.
