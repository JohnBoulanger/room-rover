# 0006 Cloud model for decisions, local model for detection

Status: accepted. Date: 2026-11-20. Area: cloud.

Note of 21 November 2026: the detector and the image check are not tested yet. The rendered 3D level of decision 0012 is where they first run on images. Decision 0013 compares Strands Agents with other frameworks.

## Question

Where do the AI models run?

## Decision

An object detector runs on the GPU in my PC. Claude on Amazon Bedrock makes the decisions and confirms an object from a single image.

## Options that lost

- **Everything in the cloud.** Every camera frame would leave my home, and continuous video costs money for each second.
- **Everything on my own hardware.** The models that fit on my 12 GB GPU are weaker at multi-step tool use than the hosted models. The setup also takes longer.

## The split

- Detection runs all the time on every frame. It must be fast and cheap, and it does not need to reason. It stays local.
- Decisions happen a few times per task. They need reasoning. They go to the cloud.
- One image goes to the cloud only when the detector reports a likely match and the agent wants a second check.

## Why AWS

The agent framework that I use, Strands Agents, works with Amazon Bedrock by default. I also want more practice with AWS.

## What this costs

- The car needs Wi-Fi and my PC for the full task. Without them it can still drive on the map.
- Each task has a cloud cost. The evals record it.
