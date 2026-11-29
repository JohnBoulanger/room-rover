# 0034 Moved objects in find-again tasks

Status: accepted. Date: 2026-11-29. Area: agent.

## Question

In a find-again task of decision 0033, nothing moves between the tour and the second search. So the memory is always right, and decision 0033 says that the measured gain is an upper bound. In a real home, people move things. How does the eval measure the memory when it can be wrong?

## Decision

1. **The option.** `--moved` moves the target of some find-again tasks. It is off by default. `--moved` without `--find-again` is a parser error.
2. **The draw.** For each find-again task, a generator with the seed "moved" and the task seed decides with the probability 0.5 (`MOVE_PROBABILITY`) if the target moves. The same seed gives the same moves.
3. **What moves.** Each thing of the target kind Y that the tour saw moves. For each sighting of kind Y, this is the thing of kind Y that is nearest to the sighting. All of them go on one piece of furniture: a random holder in another room. A holder is a piece of furniture on the floor, and not a fridge, because a fridge is shut. The thing gets the position of the holder and a height at the top of the holder, so a look can see it.
4. **The holder.** The code takes the holders that are not in a room of a moved thing, and shuffles them with the same generator. It takes the first holder for which the task is valid in the house with the move (decision 0020 point 2): the car must drive to see a Y. When no holder gives a valid task, the target stays in place.
5. **Phase two uses the house with the move.** `SearchTask.moved` holds the moved things at their new place. `house_with_moves()` in `packages/evals/src/car_evals/tasks.py` puts them in the house. `run_task()` uses that house for the world, the shortest path, the task check, and the grader. The sightings stay as the tour saw them. The start and the target kind do not change.
6. **The output.** With `--moved`, one more line comes after the table: the number of moved tasks, and the success and the SPL of each searcher on the moved and on the not-moved tasks. In the `--out` file, each trial has `moves`, and the file has `moved`.
7. **The agents do not change.** The memory of each design is as in decision 0033.
8. **The sweep refuses a run with moved objects.** `scripts/sweep_rated_planner.py` makes each task again from the `--out` file without the move. So it stops with an error for a file with `moved`, as for `memory`.

## Options that lost

- **Move every target.** Then the memory is always wrong. A searcher that ignores the memory gets the same score, so nothing measures the use of the memory.
- **Move other things than the target.** The searchers look only for the target kind, and the memory gives only the sightings of the target kind (decision 0033 point 2). So other moved things do not change the search.
- **Move the target in the same room.** A look sees a small thing from up to 1.5 m (decision 0019). A look near the old place can still see the thing in a small room. So the task tests less.
- **Move only one of the things of kind Y that the tour saw.** Then the memory is still right for the others. In 5 of the 12 moved tasks below, the tour saw 2 or 3 things of kind Y.

## What this costs

- `packages/evals/src` grows from 1062 to 1164 lines. `find_again.py` grows from 47 to 88 lines, and `cli.py` from 362 to 406. `packages/agent` does not change.
- In 5 of the 17 tasks that drew a move, no holder gives a valid task, and the target stays in place. 4 of them are in a house with 1 room. In the other, house 9, the tour saw books in both rooms of the house.
- All things of kind Y go on one holder. For example, 2 pens go on one sink. A real person moves things one at a time.
- A thing of kind Y that the tour did not see stays in place. In house 1, the house has 3 pens and the tour saw 1. So a moved task can still have a target near the old place.

## What the tests show

- `uv run poe check` passes with 344 tests, 337 before this change. No test calls a real model.
- On the 8 find-again tasks of the sample file, the moves are the same for the same seed. 6 tasks move. 1 task drew a move and kept the target, because its house has 1 room.
- Each moved thing is on a piece of furniture in another room, and it is more than 0.5 m (the tolerance of the grader) from each sighting of its kind.
- With `--moved`, the start, the target kind, and the sightings of each task are the same as without it.
- In each moved task of the sample file, the task is valid in the house with the move. A searcher that drives to the sighting and reports the target there gets a false find. In the same task without the move, it gets a success.
- With `--moved`, the trials of the not-moved tasks are the same as in a run without `--moved`.
- The sweep stops with an error for an `--out` file with `moved`.
- With `--moved` off, every number is the same as before. I ran 7 commands before and after the change, with no model: the sample file with and without `--find-again` with 2 trials, with `--find-again --faults --condition rooms`, the find-again tasks of the first 20 training tasks, and a scripted rated design with `--memory`, with and without failures. The output is the same, byte for byte. The `--out` files are the same after I remove the new `moved` and the empty `moves`.

The baselines on the find-again tasks of the first 40 training tasks, with and without `--moved`: `uv run python -m car_evals train.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1 --max-tasks 40 --find-again --moved`. 12 of the 32 tasks moved.

| Searcher | SPL, no move | SPL, `--moved` | Moved tasks: SPL | Same tasks, no move: SPL | Not-moved tasks: SPL |
| --- | --- | --- | --- | --- | --- |
| Random room order | 0.340 | 0.299 | 0.280 | 0.388 | 0.311 |
| Nearest room first | 0.331 | 0.351 | 0.364 | 0.312 | 0.343 |
| Perfect searcher | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

- Each searcher found the target in each of the 32 tasks, with and without `--moved`.
- In the 12 moved tasks, the new place is from 2.30 m to 26.30 m from the nearest sighting of its kind (median 8.10 m). The shortest path is 6.29 m at the median, against 7.18 m for the same tasks without the move.
- The 20 not-moved tasks give the same 60 trials as the run without `--moved`.

A scripted measurement of the rated design, without a model: the script gives all ratings as 0, so the code chooses each drive by the distance only. It ran on the same 32 tasks.

| Tasks | Memory | Success | SPL | Mean path | Mean looks |
| --- | --- | --- | --- | --- | --- |
| 12 moved tasks | Off | 12 of 12 | 0.170 | 60.2 m | 11.8 |
| 12 moved tasks | On | 12 of 12 | 0.207 | 56.2 m | 9.9 |
| Same 12 tasks, no move | Off | 12 of 12 | 0.354 | 30.6 m | 6.7 |
| Same 12 tasks, no move | On | 12 of 12 | 0.773 | 10.7 m | 3.0 |
| 20 not-moved tasks | Off | 20 of 20 | 0.323 | 19.5 m | 6.2 |
| 20 not-moved tasks | On | 20 of 20 | 0.555 | 6.2 m | 3.0 |

- On the 12 moved tasks, memory gave a higher SPL on 5 tasks and a lower SPL on 7. Most of the mean gain of 0.037 comes from 1 task: in house 1, the SPL went from 0.220 to 0.655. That house has 3 pens, and the tour saw 1.
- Without the move, the memory raised the SPL of the same 12 tasks by 0.419. With the move, the memory did not help on most of them, and each search still found the target.
- The loop design needs a model, so this measurement does not include it.

## How I explain it

When I lose my keys, I first look where I saw them last. Sometimes another person put them in another room. Then my first look fails, and I search the house. The eval now does this to the car in half of the find-again tasks. It tells me if an agent can stop trusting a memory that is wrong.

## Sources

- The find-again task and the memory: decision 0033.
- The valid task, the grader, and the baselines: decision 0020.
- The sight range of a look: decision 0019.
- A small thing on the floor or on furniture: decision 0029.

## What the eval shows

Both designs with Claude Haiku 4.5 (`global.anthropic.claude-haiku-4-5-20251001-v1:0`), on the same 32 find-again tasks as the baselines, 1 trial each, at commit `4e429cb`: `uv run python -m car_evals train.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1 --max-tasks 40 --trials 1 --find-again --moved --agent <model> --design loop|rated`, with and without `--memory`. The four runs cost US$1.94 in total.

| Design | Memory | All 32 tasks: SPL | 20 not-moved tasks: SPL | 12 moved tasks: SPL | Mean path | Cost for each trial |
| --- | --- | --- | --- | --- | --- | --- |
| Loop | Off | 0.365 | 0.393 | 0.318 | 27.9 m | US$0.0302 |
| Loop | On | 0.431 | 0.563 | 0.211 | 21.7 m | US$0.0228 |
| Rated | Off | 0.353 | 0.390 | 0.292 | 36.9 m | US$0.0039 |
| Rated | On | 0.428 | 0.555 | 0.217 | 28.2 m | US$0.0038 |

The differences that memory makes, with paired 95% bootstrap intervals over the tasks:

| Design | All 32 tasks | 20 not-moved tasks | 12 moved tasks |
| --- | --- | --- | --- |
| Loop | +0.066 [-0.027, +0.158] | +0.170 [+0.079, +0.269] | -0.107 [-0.255, +0.018] |
| Rated | +0.075 [-0.005, +0.159] | +0.165 [+0.072, +0.267] | -0.075 [-0.180, +0.011] |

![SPL of both designs with and without memory, on the not-moved and the moved tasks](../images/moved-eval.png)

- Each search found the target, and no search reported a false thing.
- When the memory is right, it helps both designs, and the interval does not include 0.
- When the memory is wrong, the SPL of both designs is lower with memory: on 7 of the 12 moved tasks for each design. The interval includes 0, so 12 tasks with 1 trial do not show that the loss is real.
- On all 32 tasks, the mean SPL is higher with memory for both designs, but the interval includes 0.
- The rated design with memory lost more on the moved tasks than the scripted rated design above, where all ratings are 0: 0.217 against 0.207 with memory, and 0.292 against 0.170 without. With memory, the model gives high ratings to the places of the old sightings, and the code drives to all of them before it goes on.
- In the 25 find-again tasks of the test houses, with 3 trials (the dev log of 29 November 2026), the loop design gave up on 5 of its 36 trials of a moved task. In each of them, it did not drive to the furniture that held the target. Its nearest look was from 1.78 m to 2.80 m from the target, so the 1.5 m rule did not let it see the target. Then it said that it had checked every room.
