---
title: Plan before parts
date: 2026-11-20
summary: Research, scope, and the rules for the build. No hardware yet.
tags: [planning, scope]
milestone: M0
---

I want a robot car that knows my home, takes spoken commands, and can do an open task such as "find my dog". Before I buy anything, I compared the options and fixed the scope.

## What I decided

- Navigation is hybrid. A lidar map and Nav2 do the driving. An LLM agent only chooses goals. See [decision 0001](/decisions/0001-hybrid-navigation/).
- I buy proven drive parts and design the chassis and shell myself. See [decision 0002](/decisions/0002-proven-parts-own-chassis/).
- The software runs without the car. A small fake world stands in for the hardware, so the tests take seconds. See [decision 0004](/decisions/0004-fake-world-first/).
- The agent cannot command the motors. See [decision 0005](/decisions/0005-agent-cannot-command-motors/).

## Three rules

1. Simulation first. Every behaviour runs and is tested on a PC without the car.
2. Measured. Each task has an eval that reports success rate, time, and cost.
3. Explained. I must be able to explain every part, down to how a motor gets its power. Each design choice has a decision record. Each part has an explainer.

## What I expect to be hard

- Speech recognition on a moving robot. Motor noise and distance both hurt it.
- "Find my dog". The dog moves. I will report the real success rate, not the best run.
- Odometry, which is the position estimate from wheel rotation. It drifts and needs calibration.

## Next

Order the parts and a 3D printer. Then drive a simulated car through a simulated house. Target: 6 December.
