# Dev log

Short entries: the date, what happened, the numbers, and what failed. The newest entry is first.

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
