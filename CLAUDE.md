# ai-car

A home robot car. It takes spoken commands, drives itself on a map of the home, and does open tasks such as "find my dog". One person builds it, for a resume and for the learning. The demo deadline is 28 February 2027.

This file holds only what the code cannot show. Every rule that a tool can check lives in a tool: `pyproject.toml`, `tests/test_repo_rules.py`, and the configs in `web/`. Before you add a rule here, try to enforce it in a tool.

## Understanding ranks above speed

The owner must be able to explain every part in an interview, down to how a motor gets its power.

- Explain each change in plain words: what it does, how it works, and why this way.
- A change that makes a design choice adds a decision record in `web/src/content/decisions/`. The record names the options that lost.
- A change that adds a component, an algorithm, or a mechanism adds or updates an explainer in `web/src/content/explainers/`.
- Prefer code that a person can read and explain over a short or clever solution. Do not hide a mechanism inside a library without an explainer of what the library does.
- Only the owner changes an explainer from `draft` to `reviewed`. That status means the owner can answer its questions without notes.

## Limits that no tool checks

- Do not spend money without approval for that action: no AWS deploys, no paid API calls, no orders.
- Maps, camera images, and recordings of the owner's home never enter the repository or the website.
- Website text is the owner's voice: first person, plain, and factual. Give a measurement or a source for each claim. Report real results, including failures.
