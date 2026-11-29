# 0033 A memory of an earlier search

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

Decision 0016 point 3 plans a memory: "The agent stores what it saw, where, and when. A later search starts from the last sighting." Until now, each search starts with no knowledge of the small objects. How does each agent design use what the car saw in an earlier search, and how does an eval measure it?

## Decision

1. **A sighting.** `Sighting` in `packages/core/src/car_core/ports.py` has a kind and a position. It is in `car_core` because the agent and the evals both use it, and `car_agent` must not import `car_evals`. It has no time yet, because each find-again task has exactly one earlier search.
2. **The memory is an argument.** `search()` and `rated_search()` have the argument `memory: Sequence[Sighting] = ()`. The code keeps only the sightings of the target kind. The model never gets the other sightings. With an empty memory, both designs behave as before.
3. **The loop design.** When a sighting of the target kind exists, the first message ends with one more section, for example "In an earlier search, the car saw:" and then "  CoffeeMachine at (5.22, 10.35), next to CounterTop_1." The name is the furniture of the known map that is nearest to the sighting, when it is 1.5 m or nearer (`NEXT_TO_M`). Else, the section names the room, for example "in Kitchen_1". The system prompt has one new line: "The first message can say where the car saw the object in an earlier search. The object can be gone since then. Look there first, and when it is not there, search on." The model drives and looks as before. The rule of two looks for a report does not change.
4. **The rated design.** The rating call does not change, and its first message has no sighting section. After the ratings, the car looks at the start, as before. Then the code drives to each sighting of the target kind, the nearest first by straight line, and looks there. A thing of the target kind that two looks from one place returned is the found target (decision 0032). When no sighting confirms the target, the rated search goes on as before. Each piece of furniture that a look at a sighting returned from 1.5 m or nearer counts as checked (decision 0029).
5. **The find-again task.** `find_again_task()` in `packages/evals/src/car_evals/find_again.py` makes it from a normal valid task: the house, the start, the target kind X, and the seed.
   - Phase one is a fixed tour. The nearest room first program searches for X from the start, with failures off, on the known map with furniture.
   - Each thing that a look of the tour returned and that furniture holds, with a kind that is not a furniture kind, is a sighting. A painting or a floor lamp is not a sighting.
   - Phase two starts where the tour stopped. The target is a kind Y that the tour saw and that is not X. The code shuffles the kinds with the seed and takes the first Y for which the task is valid (decision 0020 point 2): the car must drive to see a Y.
   - When no Y fits, the task is skipped.
   - The tour is the same for each searcher. So each searcher gets the same memory, and the scores compare.
6. **The eval options.** `--find-again` makes the find-again tasks from the normal tasks. A second line gives the count, for example "Find-again tasks: 13 of 20. 7 skipped". `--memory` gives the sightings of the tour to the model agent. `--memory` without `--find-again` is a parser error. Both are off by default. The first line says "Find again: off. Memory: off." or "on". Both combine with `--condition` and `--faults`.
7. **The baselines have no memory.** They are the reference without memory. The perfect searcher does not change. `Entrant.uses_memory` is true only for the model agent. In the `--out` file, each trial records the sightings that its searcher got, and the file records `find_again` and `memory`.
8. **The sweep refuses a run with memory.** `scripts/sweep_rated_planner.py` replays the ratings with no memory. So it stops with an error for an `--out` file with `memory`, as for `faults`.

## Options that lost

- **The whole memory in the first message.** The memory grows with each search. Most of it is not about the target. In the 13 find-again tasks of the first 20 training tasks, the tour saw from 3 to 38 other kinds (measured with `tour()`).
- **A memory tool `recall`.** Decision 0016 point 1 planned it. Code that keeps the sightings of the target kind gives the same facts with no model call. The rated design makes only one model call, and a tool would add more.
- **A find-again target that each searcher picks from its own first search.** Then the memory differs between the searchers, and the scores do not compare.
- **Objects that move in this first version.** In a find-again task, each object is where the tour saw it. A test moves the coffee machine in the test house, and the rated search goes on and finds it. Objects that move in the eval are a later step.

## What this costs

- `packages/agent/src` grows from 736 to 777 lines. `prompt.py` grows from 88 to 113 lines, `rated.py` from 212 to 226, and `search.py` from 145 to 147.
- The rated design drives to the position of the sighting. A look sees a small thing from up to 1.5 m. So the drive is longer than the shortest path. In the scripted measurement below, it was 1.31 m to 3.46 m longer (median 1.60 m) in the 11 tasks where the thing that the tour saw is also the nearest target.
- A nearer target of the same kind can exist. In 2 of the 13 tasks, the shortest path goes to another thing of kind Y (0.25 m against 10.11 m, and 3.77 m against 7.41 m). Then the memory makes the rated search drive farther.
- 7 of the first 20 training tasks give no find-again task. In each, every other kind that the tour saw is in view from where the tour stopped. All 3 tasks of house 0 are skipped. That house has 1 room, a kitchen.

## What the tests show

- `uv run poe check` passes with 337 tests, 323 before this change. No test calls a real model.
- A find-again task is the same for the same seed. It starts where the nearest room first program stopped.
- The sightings of a tour in a small test house are the mug and the remote control. The box on the table (a furniture kind), the floor lamp (on the floor), and the egg in the fridge (shut in) are not sightings.
- For the first 9 tasks of the sample file, Y is never X, Y is a kind that the tour saw, and the find-again task is valid.
- The loop design: with a sighting of a laptop and of the coffee machine, the first message gives only the coffee machine, next to CounterTop_1. With only the laptop, the first message is the same as with no memory. With rooms only, the sighting names Kitchen_1.
- The rated design: with a sighting of the coffee machine, the car drives only to the sighting, makes 3 looks, and finds it. When the test house moves the coffee machine to a dining table in another room, the car drives to the old position first, goes on, and finds the coffee machine at the new position.
- With `--memory`, only the model agent gets the sightings, and the rows of the baselines do not change.
- With both options off, every number is the same as before. On the 9 tasks of the sample file, 2 trials, a scripted run of each design in each condition, with and without failures, gives the same output after the first line and the same `--out` file. The first line only adds "Find again: off. Memory: off.", each trial adds an empty `sightings`, and the file adds `find_again` and `memory`. Two fields of each model message changed, because Strands sets them from a random number and from the clock: `tracking_id` and `timeToFirstByteMs`.

The baselines on the find-again tasks of the first 20 training tasks: `uv run python -m car_evals train.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1 --max-tasks 20 --find-again`. The normal tasks are the same command with no `--find-again`.

| Searcher | Tasks | Success | SPL | Mean path | Normal tasks: SPL | Normal tasks: mean path |
| --- | --- | --- | --- | --- | --- | --- |
| Random room order | 13 | 13 of 13 | 0.402 | 23.1 m | 0.366 | 19.5 m |
| Nearest room first | 13 | 13 of 13 | 0.365 | 18.6 m | 0.297 | 26.2 m |
| Perfect searcher | 13 | 13 of 13 | 1.000 | 5.7 m | 1.000 | 6.4 m |

- The shortest path of a find-again task is 6.75 m at the median, from 0.25 m to 9.99 m. For the 20 normal tasks, it is 5.14 m. 2 of 13 find-again tasks have a shortest path under 1 m (0.25 m and 0.75 m). 2 of 20 normal tasks also have one.

A scripted measurement of the rated design, without a model: the script gives all ratings as 0, so the code chooses each drive by the distance only. It ran on the same 13 find-again tasks.

| Failures | Trials | Memory | Success | SPL | Mean path | Mean looks |
| --- | --- | --- | --- | --- | --- | --- |
| Off | 13 | Off | 13 of 13 | 0.361 | 23.4 m | 6.5 |
| Off | 13 | On | 13 of 13 | 0.658 | 8.4 m | 3.0 |
| On | 65 | Off | 56 of 65 | 0.307 | 28.6 m | 8.1 |
| On | 65 | On | 64 of 65 | 0.604 | 10.6 m | 3.8 |

- With failures on, 5 trials for each task, pass^5 goes from 46.2% to 92.3% with memory.
- The loop design needs a model, so this measurement does not include it.

## How I explain it

When I lose my keys, I first look where I saw them last. If they are not there, I search the house as usual. The car does the same. Code keeps the list of what the car saw. It gives the agent only the sightings of the thing to find, so the prompt stays short.

## Sources

- The plan for the memory and the `recall` tool: decision 0016.
- The two designs: decisions 0023 and 0028.
- The valid task and the baselines: decision 0020.
- The rule of two looks and the second drive: decision 0032.
- Memory of sightings with place and time: "ReMEmbR", 2024: <https://arxiv.org/abs/2409.13682>

## What the eval shows

Both designs ran with `--find-again` on the first 40 training tasks, which give 32 find-again tasks (8 skipped), with 1 trial for each task and Claude Haiku 4.5, at commit f6ad8bd. Each design ran with and without `--memory`. I used 1 trial, because the cost bound of one task with 1 trial is US$2, and US$3.64 was left.

| Searcher | Found | SPL | Mean path | Model calls | Cost for each trial |
| --- | --- | --- | --- | --- | --- |
| Random room order | 32 of 32 | 0.340 | 30.6 m | none | none |
| Nearest room first | 32 of 32 | 0.331 | 20.5 m | none | none |
| Loop design, no memory | 30 of 32 | 0.384 | 32.2 m | 10.9 | US$0.0281 |
| Loop design, memory | 32 of 32 | 0.638 | 7.9 m | 4.4 | US$0.0113 |
| Rated design, no memory | 32 of 32 | 0.438 | 28.1 m | 1.0 | US$0.0038 |
| Rated design, memory | 32 of 32 | 0.637 | 7.9 m | 1.0 | US$0.0039 |

- Task by task, memory raised the SPL of the loop design by 0.254 (95% bootstrap interval +0.158 to +0.354): higher on 21 tasks, the same on 9, lower on 2. It raised the SPL of the rated design by 0.199 (+0.115 to +0.286): higher on 23 tasks, lower on 9.
- With memory, the loop design used 4.4 model calls instead of 10.9, so a trial cost 60% less.
- Both designs reach about the same SPL with memory: 0.638 and 0.637. The SPL stays below 1 because the car drives to the position of the thing, while a look sees it from about 1.5 m, and because in some tasks another thing of the same kind is nearer.
- In this first version, nothing moves between the two searches, so the memory is always right. This makes the gain an upper bound.
- The four runs cost US$1.51: US$0.3610 and US$0.8998 for the loop design, US$0.1243 and US$0.1228 for the rated design.
