---
title: ROS 2 Jazzy
date: 2026-11-20
status: accepted
area: ros
question: Which ROS 2 release does the car use?
decision: ROS 2 Jazzy on Ubuntu 24.04. It is supported until May 2029, and my reference design and most current guides target it.
alternatives:
  - option: ROS 2 Lyrical, the newest long-term release (May 2026, Ubuntu 26.04)
    rejectedBecause: It is six months old. My reference design targets Jazzy, and fewer tested guides exist. I am new to ROS, so I take the most travelled path.
  - option: ROS 2 Humble, the release that most hobby kits ship with
    rejectedBecause: Its support ends in May 2027. I do not want to start on a release that is near its end.
---

## What follows from this

- Python is fixed at 3.12 in this repository, because Jazzy on Ubuntu 24.04 uses Python 3.12. Code that I test on my PC then runs unchanged on the car.
- The Raspberry Pi 5 runs Ubuntu 24.04.
- My Windows PC runs the ROS 2 tools inside WSL2, which is Linux inside Windows.

## When I would change this

If a package that I need exists only for Lyrical, I move. The agent code does not import ROS, so the move would touch only the ROS adapters.
