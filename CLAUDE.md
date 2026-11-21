# ai-car

A home robot car. It takes spoken commands, drives itself on a map of the home, and does open tasks such as "find my dog". One person builds it, for a resume and for the learning. The demo deadline is 28 February 2027.

Check work with `uv run poe check`. Fix formatting with `uv run poe format`.

## Understanding ranks above speed

The owner must be able to explain every part in an interview, down to how a motor gets its power.

- The owner writes no code. Agents write all code. The owner must understand each tool and each design choice well, and the code at a high level.
- The AI model harness comes first. The owner wants the deepest understanding there: the agent loop, the tools, the prompts, the context, the evals, the cost, and the safety limits. The robot software needs less depth.
- Teach with small interactive HTML pages in `docs/learn/` and with short answers. Long text does not help the owner learn.
- Explain each change in plain words: what it does, how it works, and why this way.
- A design choice adds a decision record in `docs/decisions/` that names the options that lost.
- A new robot tool or mechanism gets a learning page in `docs/learn/`.
- Notes are limited to `docs/decisions/`, `docs/learn/`, `docs/devlog.md`, and `docs/conventions.md`. Do not add other kinds.
- The showcase website comes when the project is finished. The owner designs it.

## Limits that no tool fully checks

- Maps, camera images, and recordings of the owner's home never enter the repository.
- The dev log and the decision records state facts. Give a measurement or a source for each claim. Report real results, including failures.
