---
title: Hybrid navigation
date: 2026-11-20
status: accepted
area: navigation
question: Who decides where the car drives, and who does the driving?
decision: A lidar map and Nav2 do the driving. The LLM agent only chooses goals, such as a named room or the next search point.
alternatives:
  - option: A vision-language model steers the car from camera images
    rejectedBecause: Each model call takes a second or more, and the car has no accurate position. It cannot react to an obstacle in time.
  - option: Map-based navigation with fixed commands and no agent
    rejectedBecause: It cannot do an open task such as "find my dog", where the next step depends on what the car sees.
---

## The idea

Driving and deciding run at different speeds, so different software does each job.

- Driving is a fast loop. Nav2 reads the lidar and corrects the wheel speeds many times per second. It must be predictable.
- Deciding is a slow loop. "Which room do I check next?" can take a second or two. An LLM is good at this.

The two meet at one small interface. The agent gives a goal position on the map. Nav2 reports that the car arrived, was blocked, or ran out of time.

## What this costs

- The car needs a map before it can do anything. I must drive it through the home once to build one.
- The agent needs a list of named places with map coordinates.
- The agent cannot make fine moves, such as "a little to the left". That is a later problem.

## How I explain it

The LLM is the navigator who reads the address. Nav2 is the driver who keeps the car on the road. I do not let the navigator hold the wheel.
