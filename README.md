# room-rover

![A replay of a real run in a simulated house that the car has never seen: the map grows from nothing as the lidar scans, the car finds four objects in a row, and the words of Claude Haiku 4.5 show beside the map](docs/images/unknown-home-replay.gif)

| Search on held-out test houses | Claude Haiku 4.5 agent | Program with no model |
| --- | --- | --- |
| Find one object, map known (30 tasks, 3 trials each) | SPL 0.435 | SPL 0.362 |
| The same, with blocked drives, timeouts, and false detections | SPL 0.342, found in 88.9% | SPL 0.230 |
| Unknown home, first find (29 rows of 4 finds) | SPL 0.350 | SPL 0.331 |
| Unknown home, finds 2 to 4, with notes from the earlier finds | SPL 0.608 | SPL 0.669 |
| Model cost of one search, map known | 2.14 US cents, or 0.32 with one rating call | US$0 |

SPL is success weighted by path length: 1 is a find by the shortest path, and 0 is no find. The houses are ProcTHOR test houses, and no change was tuned on them before these runs on 29 November 2026. The program with no model is "nearest room first" when the map is known and "nearest place first" in an unknown home. In an unknown home, the program still beats the agent on later finds; the [dev log](docs/devlog.md) has the cause.

room-rover is a small robot car for my home that takes a spoken request, such as "find my keys", and searches the rooms for it with an AI agent on Claude through Amazon Bedrock. I build and measure the agent in simulation first, with evals against programs that have no model, and the real car, the voice, and the shell follow.

Start with the project map, [`docs/learn/project-map.html`](docs/learn/project-map.html). Open it in a browser. It shows the architecture and the order of the work on one short page.

## Try it

`demo/` is a small game in the browser: race Claude through a house to find the dog, read how the project works in four stops, ride along with a search of Claude, or drive with only the view of the laser scanner. It plays recorded searches, so it calls no model (decision 0047). Claude Haiku 4.5 did the 16 searches in simulation and found the dog in 4 of them. The game plays those 4.

```sh
npm --prefix demo ci
npm --prefix demo run dev
```

![Four views of the demo: the home page, a race, the second stop of the explanation, and a ride along with a search](docs/images/race-demo-angled.jpg)

## Status

Now: stage 4, the rendered 3D level. The measured detector is in the house world as an option, and a model run with it is next. Then stage 5, voice in simulation.

Stages 1 to 3 are done, and stage 4 has started. The search agent runs on Strands Agents in two designs: in the loop design, the model chooses each drive, and in the rated design, the model rates the furniture one time and code chooses each drive. Both designs can use a memory of an earlier search, check a detection, and try a failed drive again. In a home that it does not know, the car maps the rooms with a simulated lidar while it drives, the model names the rooms and chooses where to explore, and the map and the notes stay for the next find. A local object detector, OWLv2 on the GPU, finds about a third of the small objects within 1.5 m in rendered houses. With `--detector owlv2`, the house world uses that measured chance by distance in place of its fixed 1.5 m rule (decision 0046). The path grid holds the furniture, so the car stops beside a piece of furniture, not inside it. A run can be driven again in AI2-THOR, with a camera on the car and a low camera behind it that goes round furniture, and the replay app shows both next to the map. A demo task hides a dog under a table, and a drawn dog shows in the rendered frames. ROS 2, Gazebo, and Nav2 run on my PC. No hardware exists yet.

## How it will work

- **Agent.** An LLM agent searches a home through a small set of tools. Code holds its belief about where an object is, and the model advises. It cannot command the motors.
- **Simulators.** Three levels share one house: a fast house world in plain Python, a rendered 3D view with a camera, and Gazebo with the real navigation software.
- **Evals.** Each agent version runs the same tasks several times. The results stand next to simple search programs that have no model.
- **Models.** Claude on Amazon Bedrock makes the decisions and checks images. An object detector runs on a local GPU.
- **Car.** A robot kit with a lidar and a camera runs ROS 2 Jazzy. Nav2 plans the paths, limits the speed, and stops for obstacles. I design and print the shell.

Three rules shape the project:

1. Simulation first. Every behaviour runs and is tested on a PC without the car.
2. Measured. Each claim about the agent has an eval number behind it: success rate, path efficiency, reliability, cost, and latency.
3. Explained. Every design choice has a decision record in [`docs/decisions/`](docs/decisions/).

## Order of work

There are no dates. Each stage ends with something that I can show.

| Stage | Result |
| --- | --- |
| 1 Test ground | The house world, a 2D replay in the browser, three search programs with no model, and the eval runner. |
| 2 Agent | The agent on Strands Agents, then the first eval numbers with a model. Decision 0023 removed the loop study. |
| 3 Better agent | Belief, memory, recovery from failures, ablations, and the full results table. |
| 4 Rendered 3D | The same houses with a camera view, a real object detector, and a Claude image check. |
| 5 Voice in simulation | Speech from the PC microphone to the simulated car. |
| 6 Gazebo | The kit is chosen. A model of the kit drives in Gazebo with Nav2. |
| 7 Real car | The kit is built. A map of the home exists. The agent runs on the car, with evals on the car. |
| 8 Shell | The shell is designed and printed. |
| 9 Website | The showcase website. |

## Set up

You need Git, Python 3.12, and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/JohnBoulanger/room-rover.git
cd room-rover
uv run poe setup    # turn on the commit hook
uv run poe check    # run every check that CI runs
```

The commit hook runs `uv run poe check-quick`, the lint and the type checks. CI runs everything that `uv run poe check` runs, in jobs that run at the same time. The tests run in two parts: the long searches, which have the mark `slow` and run with no coverage, and all the others. `uv run poe format` fixes the Python formatting.

The ROS 2 tools and the simulator run on Ubuntu 24.04. On Windows, that is Ubuntu inside WSL2. Install them once:

```sh
sudo bash scripts/setup-ros.sh    # ROS 2 Jazzy, Gazebo, Nav2, and SLAM Toolbox
bash scripts/verify-ros.sh        # prove that the install works
```

## Layout

| Path | Content |
| --- | --- |
| `packages/core` | `car_core`: positions, the house types, the detection type, and the ports. A port is a small interface between the agent and the car. |
| `packages/sim` | `car_sim`: the house world. It has the loader for ProcTHOR houses, the path grid, the sight rule, and the car that drives and looks. `MappingWorld` is the house world in a home that the car does not know at the start: a lidar scan maps the cells while the car drives, and the map gives the areas and the frontiers (decision 0038). `footprints` gives each piece of furniture its box, so the grid blocks the cells under it and a drive stops beside it (decision 0043). `camera_path` places the camera shots of the rendered replay along a trail (decisions 0042 and 0044). `dog_model` is the drawn dog of the demo (decision 0045). `detector` gives each small object the chance of OWLv2 to be found at its distance (decision 0046). Also the first fake world, which the house world replaces in stage 1. |
| `packages/agent` | `car_agent`: the search agent on Strands Agents. It has the names of the places, the system prompt, the four tools, the search function with its limits, and a scripted model for tests. A second design, `rated_search`, lets the model rate each piece of furniture one time, and code chooses each drive (decision 0028). `explore` searches a home that the car does not know: the model drives to frontiers, names the areas, and keeps notes for the next find (decision 0038). |
| `packages/evals` | `car_evals`: the search tasks, the grader, three search programs with no model, the model agent as a fourth entrant, the cost estimate, and the eval runner. `uv run python -m car_evals <house file>` prints the results table, `--agent` adds the model agent, `--design rated` makes it the rated agent, `--condition rooms` gives the searchers the rooms and the doors and no furniture (decision 0030), `--faults` adds blocked drives, timeouts, missed targets, and phantom targets to the simulator (decision 0031), `--find-again` makes each task a second search after a fixed first search, `--memory` gives the model agent what that first search saw (decision 0033), `--moved` puts the target of about half of the find-again tasks on furniture in another room before the second search (decision 0034), `--row N` makes each task a row of N targets in a home that the searchers do not know at the start (decision 0038), `--no-notes` adds the model agent that forgets its notes between the finds of a row, `--dog` hides a dog under a table and makes a row of one find for each house (decision 0045), `--detector owlv2` replaces the 1.5 m rule for small objects with the measured chance of OWLv2 by distance and adds its phantoms (decision 0046), and `--trials N` runs each task N times and gives pass^k. |
| `tests/` | Tests for repository rules, such as "every dependency has a stated reason". |
| `scripts/` | Setup and hook scripts. `setup-ros.sh` installs the ROS 2 tools on Ubuntu, and `verify-ros.sh` proves that they work. `scripts/fill_search_agent_page.py` fills the search agent lesson from one scripted search, and `uv run poe learn` runs it. `scripts/sweep_rated_planner.py` replays the ratings of a `--design rated` run with other values of K and FLOOR and calls no model: `uv run poe sweep <house file> <out file>`. `scripts/export_replay.py` writes a replay file for the replay viewers: `uv run poe replay <house file> <out file> <replay file>`. `scripts/record_demo_runs.py` records the searches of the race demo: `uv run poe record-demo`, or with `--stand-in` for a free simple program. `scripts/make_demo_replay.py` writes the replay of a scripted demo row, the test fixture of the replay app: `uv run poe demo-replay`. |
| `viewer/` | `replay.html`, the replay viewer for a run with a given map. Open it in a browser, then open a replay file. It draws the floor plan, the path of the car, and each look, and it plays one search step by step, with each message of the model next to the step that it caused (decision 0036). `home-replay/`, the replay app for a row run in an unknown home (decision 0039). It starts with an empty map and shows each wall, thing, and room name only when the car learns it, with the conversation of the model next to the map. `npm --prefix viewer/home-replay run dev` serves it, and `npm --prefix viewer/home-replay run record -- --replay <file> --trial <n> --out <file.mp4>` records a video, and `--speed 3 --look-speed 1` plays the drives and messages at 3 times the speed and each look at 1 time. With the views of `perception/drive_views.py` (button "Open camera views", or `--views <folder>` for the recorder), it also shows the car in AI2-THOR from behind and through its camera (decision 0042). |
| `demo/` | The race demo (decisions 0047 and 0048). `src/home.json` is its invented home, `src/runs/` holds the recorded searches, `src/scene/` draws in 3D, and `src/views/` holds the home page, the race, the explanation in four stops, the ride with Claude, and the robot view. The other files are the rules, with no drawing. `npm --prefix demo run check` checks the types, runs the tests, and builds the static page into `demo/dist/`. |
| `perception/` | The detector measurement of stage 4. It runs only in Ubuntu on WSL2, from its own project and lock, so PyTorch and AI2-THOR never enter the main workspace (decision 0035). `render_views.py` renders frames in ProcTHOR training houses with AI2-THOR, `detect.py` runs one detector on them, and `report.py` scores the detections. `claude_check.py` asks Claude Haiku 4.5 if a named small object is in a frame and scores the answers next to OWLv2 (decision 0041, proposed). `drive_views.py` drives the trail of a replay file again in the same house and saves a car camera view and a chase view each 0.1 m and during each look (decision 0042). `drawing.py` draws the car and the dog into those frames with the depth image. `asset_sizes.py` measures the box of each AI2-THOR asset for the furniture footprints (decision 0043). `bash perception/run.sh <script> <arguments>` runs a script with the GPU settings. |
| `docs/decisions/` | Decision records: each design choice and the options that lost. |
| `docs/learn/` | Learning pages: small interactive HTML pages. `project-map.html` is the short overview. Each other page goes deeper into one part, such as `house-world.html` and `search-agent.html`. |
| `docs/devlog.md` | The dev log: dates, numbers, and failures. |
| `docs/images/` | Images for the dev log and the decision records. No other folder may hold images. |
| `docs/bom.md` | The old parts list. Decision 0014 replaced it with a kit. |
| `docs/stack.toml` | Every dependency and the reason for it. |

Planned, not yet present: `ros2_ws/` (ROS 2 packages), `cad/` (the shell), `infra/` (AWS resources), and the showcase website, which comes when the project is finished.
