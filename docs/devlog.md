# Dev log

Short entries: the date, what happened, the numbers, and what failed. The newest entry is first. Each entry shows its result with a picture from `docs/images/`, or has a line "No picture:" with the reason.

## 2026-11-21 Stage 1 starts: the house model and the path grid

- New code: the house types in `packages/core`, and in `packages/sim` the loader for ProcTHOR house records and a grid of 0.25 m cells that gives path lengths. Decision 0018 records the design.
- Result: all 1,000 houses of the validation file load in 0.6 seconds. Each room can be reached in 1,000 of 1,000 houses. The grid of one house builds in 1 ms at the median.
- Failure first: in the first run, one room could not be reached in 3 of the 1,000 houses. A wall ran exactly through a line of cell centres, and no step crossed the door there. The crossing rule is corrected and a test holds the case.
- Door positions: the house record does not say from which end of a wall a door hole is measured. A comparison with AI2-THOR for 30 doors settled it: one rule matched 30 of 30, and the other three matched 19, 15, and 4.
- Known gap: the grid ignores furniture. For one house of 7 rooms it has 1,951 free cells, and AI2-THOR reports 1,083 positions that its agent can reach.
- The checks pass with 111 tests. A review subagent found no correctness defect and three weak tests, which are now stronger.
- The picture below is drawn from the real data structures: the rooms, the openings, the objects, and the distances of the grid.
- The project map is now one short page of notes, `docs/learn/project-map.html`: the five layers, the main idea, the nine stages, and ten words. The first long version took too long to copy by hand. The car software page, `docs/learn/robot-software-map.html`, is again a page of its own for stages 6 and 7.
- Not done in stage 1: the car in the house, the `look_around` result, the three baselines, the eval runner, and the 2D replay.

![A floor plan of a house with coloured grid cells, orange openings, and a red path](images/house-grid-distances.png)

## 2026-11-21 Audit, a new plan, and the 3D simulator test

- Audit of the repository: it had 93 lines of agent code and 378 lines of repository rule tests. No model was called anywhere, and no eval existed. The old roadmap put the search task on the real car on 7 February 2027.
- New plan: the agent and its evals come first, in simulation. The order of work is in `README.md`, with no dates. Decisions 0012 to 0017 record the choices.
- Decisions 0002 and 0007 are replaced: the car is a kit, and I design only the shell.
- I now write the parts where the behaviour of the agent lives. Decision 0015 has the list.
- The ProcTHOR-10K house data loads in plain Python with no simulator. The file `val.jsonl.gz` has 5.1 MB. The first 200 houses have 1 to 10 rooms and 93 object types.
- AI2-THOR 5.0.0 ran in WSL2 with a ProcTHOR house of 7 rooms. Failure first: the default run drew on the CPU (`llvmpipe`) and reached 1.4 steps per second. With `GALLIUM_DRIVER=d3d12` and `MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA`, the renderer was the RTX 4070 and the rate was 15.5 steps per second.
- WSL2 has no Vulkan driver for the NVIDIA card. The headless mode of AI2-THOR needs Vulkan, so the rendered level uses the window mode.
- The repository had no remote and one commit. The work of two days is now committed. A private GitHub repository is the next step for the backup.
- The cap for model calls is US$50 for each month.
- The session start hook, `scripts/claude_session_start.py`, now offers poteto mode and does not require it. Decision 0011 has the reason.
- Not done: no part of the new plan is built. The cost estimate of about US$5 for one full eval run on Claude Haiku 5.5 and about US$90 on Claude Sonnet 5.5 is an estimate from 600 searches at 60,000 input tokens each. It is not a measurement.

![The first camera frame from AI2-THOR: a dining table with chairs in a ProcTHOR house](images/ai2thor-first-frame.png)

## 2026-11-21 ROS 2 runs, and the first simulated drive

- `scripts/setup-ros.sh` installed ROS 2 Jazzy, Gazebo, Nav2, and SLAM Toolbox in Ubuntu 24.04 on WSL2: 399 packages, 707 MB.
- `scripts/verify-ros.sh` passed. A listener node received messages from a talker node.
- The Nav2 demo simulation ran with 32 nodes. The simulated lidar sent 10.2 scans per second. Gazebo ran at 99.95% of real time.
- Failure: the first drive goal failed with the Nav2 error `START_OUTSIDE_MAP`. The start position was in simulator coordinates (x = -8), but the map has its own origin and starts at x = -7.14. With the start position (0, 0) on the map, the goal worked.
- Result: for a goal 2 m ahead, the robot stopped at 1.77 m. The goal tolerance is 0.25 m, so Nav2 reported success.
- Change of plan: learning now uses small interactive pages in `docs/learn/`. The showcase website comes when the project is finished, so the website folder was removed. Decision 0010 records this.
- Decision 0007 was revised: a coding agent writes the motor firmware, because the owner writes no code.

![The first Gazebo window, with six shapes on a grid floor](images/gazebo-shapes.png)

## 2026-11-20 Plan before parts

- Scope: a car that takes spoken commands, drives on a map of the home, and searches for something, such as the dog.
- Decisions 0001 to 0007: hybrid navigation, proven parts with an own chassis, ROS 2 Jazzy, a fake world for tests, no motor access for the agent, a cloud model with a local detector, and a proposal for the motor firmware.
- The repository was set up with tests, lint, and CI. The car code runs in a fake world without hardware.
- Expected hard parts: speech recognition on a moving robot, the search task, and odometry drift.
- No picture: this entry is a plan, and nothing was built.
