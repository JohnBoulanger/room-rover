---
title: Cloud model for decisions, local model for detection
date: 2026-11-20
status: accepted
area: cloud
question: Where do the AI models run?
decision: An object detector runs on the GPU in my PC. Claude on Amazon Bedrock makes the decisions and confirms an object from a single image.
alternatives:
  - option: Everything in the cloud
    rejectedBecause: Every camera frame would leave my home, and continuous video costs money for each second.
  - option: Everything on my own hardware
    rejectedBecause: The models that fit on my 12 GB GPU are weaker at multi-step tool use than the hosted models. The setup also takes longer.
---

## The split

- Detection runs all the time on every frame. It must be fast and cheap, and it does not need to reason. It stays local.
- Decisions happen a few times per task. They need reasoning. They go to the cloud.
- One image goes to the cloud only when the detector reports a likely match and the agent wants a second check.

## Why AWS

The agent framework that I use, Strands Agents, works with Amazon Bedrock by default. I also want more practice with AWS.

## What this costs

- The car needs Wi-Fi and my PC for the full task. Without them it can still drive on the map.
- Each task has a cloud cost. The evals record it.
