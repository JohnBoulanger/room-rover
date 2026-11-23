# ai-car

A home robot car. It takes spoken commands, drives itself on a map of the home, and does open tasks such as "find my dog". One person builds it, for a resume and for the learning.

The AI agent is the centerpiece, not the hardware. The agent is built and measured in simulation first. The car, the voice, the shell, and the website follow. There is no fixed date. The owner starts to apply for jobs in January 2027, so the agent and its eval results come first. `README.md` holds the order of work.

Check work with `uv run poe check`. Fix formatting with `uv run poe format`.

## Understanding ranks above speed

The owner must be able to explain every part in an interview, down to how a motor gets its power.

- Agents write all of `packages/agent`: the loop study with no framework, the Strands agent, the system prompt, and the tool descriptions. Choose the design that is best for the agent. Decision 0022 records this.
- The owner's answers in a learning assignment are for learning only. Review them for correctness, and do not use them as requirements for the design.
- The eval task definitions and the grader functions are on the owner's list in decision 0015. A coding agent wrote the first ones, by decision 0020.
- The owner must be able to read all of `packages/agent`. Keep it small and plain.
- The owner must understand each tool and each design choice well, and the other code at a high level.
- The AI model harness comes first. The owner wants the deepest understanding there: the agent loop, the tools, the prompts, the context, the evals, the cost, and the safety limits. The robot software needs less depth.
- Teach with small interactive HTML pages in `docs/learn/` and with short answers. Long text does not help the owner learn.
- Explain each change in plain words: what it does, how it works, and why this way.
- A design choice adds a decision record in `docs/decisions/` that names the options that lost.
- A new robot tool or mechanism gets a learning page in `docs/learn/`.
- Notes are limited to `docs/decisions/`, `docs/learn/`, `docs/devlog.md`, and `docs/conventions.md`. Do not add other kinds.
- The showcase website comes when the project is finished. The owner designs it.

## Limits that no tool fully checks

- Maps, camera images, and recordings of the owner's home never enter the repository. Images from a simulator are not home data, and they go in `docs/images/`.
- The dev log and the decision records state facts. Give a measurement or a source for each claim. Report real results, including failures.
- Model calls cost money. The cap is US$50 for each month. Ask the owner before a single run that can cost more than US$10.
