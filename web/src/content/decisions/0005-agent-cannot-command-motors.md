---
title: The agent cannot command the motors
date: 2026-11-20
status: accepted
area: agent
question: What is the LLM agent allowed to control directly?
decision: The agent calls high-level tools only, such as "go to a place" and "say this". It has no tool that sets a wheel speed. An import rule in CI stops the agent package from importing ROS or hardware modules.
alternatives:
  - option: Give the agent a velocity tool for fine moves
    rejectedBecause: A model answer takes a second or more and can be wrong. A wrong velocity command moves a real object in my home. Nav2 already limits the speed and stops for obstacles.
---

## Why a rule in CI and not a rule in a document

A sentence in a document can be forgotten. The import rule fails the build if the agent package imports a ROS or hardware module. Nobody has to remember it, and a coding agent cannot break it by accident.

## What this costs

The agent cannot recover from a situation that needs a small manual move. If that becomes a real problem, the answer is a new high-level tool with its own limits, for example "turn in place by 30 degrees". The answer is not raw motor access.

## How I explain it

Safety must not depend on the model being right. The model can ask. Only deterministic software can move the car.
