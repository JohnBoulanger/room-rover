# ai-car

A home robot car. It takes spoken commands, drives itself on a map of the home, and does open tasks such as "find my dog". One person builds it, for a resume and for the learning.

The AI agent is the centerpiece, not the hardware. The agent is built and measured in simulation first. The car, the voice, the shell, and the website follow. `README.md` holds the order of work.

Check work with `uv run poe check-quick`. CI runs the full check, with every test, on each push. Fix formatting with `uv run poe format`.

## Understanding ranks above speed

The owner must be able to explain every part in an interview, down to how a motor gets its power.

- Agents write all of `packages/agent`: the agent, the system prompt, and the tool descriptions. Choose the design that is best for the agent (decision 0022). Keep it small and plain, so the owner can read all of it.
- The owner's answers in a learning assignment are for learning only. Review them for correctness, and do not use them as design requirements.
- The eval tasks and the graders are the owner's to own (decision 0015), though a coding agent wrote the first ones (decision 0020).
- Depth: the AI model harness comes first. The owner must know the agent loop, the tools, the prompts, the context, the evals, the cost, and the safety limits in depth, and the robot software and other code at a high level.

## How to answer the owner

- Short and concise: a few lines or a few bullets. Give the answer or the result first, then only what the owner needs to act.
- Plain words. Name a term only after saying what it does, for example "OWLv2, the object detector".
- Each number has its unit and what it is compared with.
- Do not end each step with a question. Ask only when a choice is the owner's: give your recommendation and one reason, then one clear question.
- After each task that changes files: what it does, how it works, and why, in one sentence each. Then say if it is committed and pushed.
- Few progress notes during long jobs: only a failure, a surprise, or a result the owner asked for.
- After a long run, end with one line: what is next.
- Teach with short answers, and offer a learning page in `docs/learn/` when a topic needs one.

## Records

- A design choice adds a decision record in `docs/decisions/` that names the options that lost.
- Make a learning page in `docs/learn/` only when the owner asks for one. Keep the existing pages correct when the code they show changes.
- Notes are limited to `docs/decisions/`, `docs/learn/`, and `docs/devlog.md`. Do not add other kinds. Facts that the code cannot state, such as units, go in the docstring of the module that they describe.

## Limits that no tool fully checks

- Maps, camera images, and recordings of the owner's home never enter the repository. Images from a simulator are not home data, and they go in `docs/images/`.
- The dev log and the decision records state facts. Give a measurement or a source for each claim. Report real results, including failures.
- Model calls cost money. The cap is US$50 for each month. Ask the owner before a single run that can cost more than US$10.
