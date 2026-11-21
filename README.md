# ai-car

A small robot car for my home. It takes spoken commands, drives itself on a map of the rooms, and searches for things such as my dog.

Status: planning is complete. ROS 2 and the simulator run on my PC. No hardware exists yet.

## How it works

- **Car.** A Raspberry Pi 5 runs ROS 2 Jazzy. A lidar builds the map. Nav2 plans the paths, limits the speed, and stops for obstacles.
- **Agent.** A Strands agent chooses goals through a small set of tools. It cannot command the motors.
- **Models.** Claude on Amazon Bedrock makes the decisions and checks images. An object detector runs on a local GPU.

Three rules shape the project:

1. Simulation first. Every behaviour runs and is tested on a PC without the car.
2. Measured. Each task has an eval that reports success rate, time, and cost.
3. Explained. Every design choice has a decision record in [`docs/decisions/`](docs/decisions/).

## Roadmap

| Milestone | Due | Result |
| --- | --- | --- |
| M0 Simulation and parts | 6 Dec 2026 | Parts and a 3D printer are ordered. A simulated car drives and maps a simulated house. |
| M1 Agent in simulation | 20 Dec 2026 | In simulation, the typed command "go to the kitchen" works. The first eval run is complete. |
| M2 First drive | 10 Jan 2027 | The electronics work on the bench. The chassis is printed. The car drives by keyboard. |
| M3 Autonomous at home | 24 Jan 2027 | A map of the home exists. Nav2 drives the real car. The agent runs on the car and speaks. |
| M4 Find my dog | 7 Feb 2027 | The search task works with the object detector and the image check. |
| M5 Voice and shell | 21 Feb 2027 | Voice input works. The shell is printed. |
| M6 Demo | 28 Feb 2027 | Evals on the real car, a demo video, and the write-up are complete. |

## Set up

You need Git, Python 3.12, and [uv](https://docs.astral.sh/uv/).

```sh
uv run poe setup    # turn on the commit hook
uv run poe check    # run every check that CI runs
```

The commit hook and CI both run `uv run poe check`. `uv run poe format` fixes the Python formatting.

The ROS 2 tools and the simulator run on Ubuntu 24.04. On Windows, that is Ubuntu inside WSL2. Install them once:

```sh
sudo bash scripts/setup-ros.sh    # ROS 2 Jazzy, Gazebo, Nav2, and SLAM Toolbox
bash scripts/verify-ros.sh        # prove that the install works
```

## Layout

| Path | Content |
| --- | --- |
| `packages/core` | `car_core`: positions, named places, and the ports. A port is a small interface between the agent and the car. |
| `packages/sim` | `car_sim`: a fake world in plain Python that implements the ports. |
| `packages/agent` | `car_agent`: the tools that the LLM agent calls. |
| `tests/` | Tests for repository rules, such as "every dependency has a stated reason". |
| `scripts/` | Setup and hook scripts. `setup-ros.sh` installs the ROS 2 tools on Ubuntu, and `verify-ros.sh` proves that they work. |
| `docs/decisions/` | Decision records: each design choice and the options that lost. |
| `docs/learn/` | Learning pages: small interactive HTML pages, one idea each. |
| `docs/devlog.md` | The dev log: dates, numbers, and failures. |
| `docs/images/` | Images for the dev log. No other folder may hold images. |
| `docs/conventions.md` | Facts that the code cannot state, such as units. |
| `docs/bom.md` | The parts list (draft). |
| `docs/stack.toml` | Every dependency and the reason for it. |

Planned, not yet present: `ros2_ws/` (ROS 2 packages), `firmware/` (microcontroller code), `cad/` (chassis and shell), `infra/` (AWS resources), an evals package, and the showcase website, which comes when the project is finished.
