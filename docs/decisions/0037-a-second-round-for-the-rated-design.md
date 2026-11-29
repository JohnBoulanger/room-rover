# 0037 A second round for the rated design

Status: accepted. Date: 2026-11-29. Area: agent.

## Question

On the 30 test tasks of 29 November 2026, the rated design (decision 0028) gave up in 25 of 90 trials with failures on, and in all 3 trials of one task with failures off. The loop design gave up in 10 of 90 trials with failures on. Why does the rated design give up, and what change fixes it?

## What the failed trials show

- **A missed look ends the search for a place.** With failures on, 24 of the 25 failed trials met a missed look (decision 0031: a look misses the target with the chance 0.2). The rated design marks each place that it drove to as checked, and it never drives there again. So one missed look at the right place ends the search there. It found 72.2%, and the perfect searcher, which drives once, found 73.3%.
- **A piece seen up close is not a piece searched.** In the other failure, a pen is on a dresser in test house 5. The first look saw the dresser 1.30 m away. The rated design marks furniture that a look returned within 1.5 m as checked (decision 0029, so that the rooms-only search does not drive to furniture that it saw up close). But the pen is 1.63 m from that look, so the look did not see it. The car never drove to the dresser.

## Decision

1. **A second round.** When the first round finds nothing, the rated design searches the house again from where the car is, with a new list of checked places. It uses the same ratings and makes no new model call.
2. **The second round drives to each place.** In the first round, a piece that a look returned within 1.5 m counts as checked, as before. In the second round, only a piece that the car drove to counts as checked. With rooms only, the second round drives to each room again and to each piece of furniture that its looks name.
3. **Two rounds, not more.** After the second round, the design gives up. The path of a search stays bounded.
4. **The second round does not drive to the sightings of the memory again.** The first round already drove to each sighting, and the second round drives to the furniture next to it.
5. **A tie goes to the thing that the first look returned first.** When two things of the target kind reach two looks on the same look, the one that the first look of the place returned first is the found thing. Before, the order of a Python set decided, and that order changed with `PYTHONHASHSEED`. So the same run could give two results.

The code is `Planner` and `rated_search` in `packages/agent/src/car_agent/rated.py`. `Planner` gets `trust_close_looks`, and `check_house` searches the furniture or the rooms.

## Options that lost

- **Drop the 1.5 m rule.** Each round then drives to each piece. With the saved ratings (see below), the SPL fell on the training tasks from 0.422 to 0.377 with rooms only and from 0.551 to 0.542 with the furniture list. On the test tasks it fell from 0.434 to 0.408 with the furniture list and from 0.364 to 0.337 with rooms only. It found the same share as the second round.
- **A smaller distance for the rule, such as 1.0 m.** It can fix the dresser in house 5, but not a missed look, which caused 24 of the 25 failures.
- **Three looks at each place.** Each look is one full turn at 1 rad/s, 6.3 s of simulated time (`DEFAULT_TURN_RATE_RADPS` in `packages/sim/src/car_sim/house_world.py`), at each place of each search. The second round costs time only in a search that the first round did not finish.
- **Ask the model again.** The rated design exists to make one model call (decision 0028). The second round needs no new information from the model.
- **Rounds until the target is found.** The tasks always have a target, but a real home may not. A limit of two rounds keeps a search with no target from going on for ever.

## What this costs

- In a search that the first round does not finish, the car drives the house a second time. On the 30 test tasks with failures on, the mean path went from 18.8 m to 25.4 m (95% interval of the change per task +3.0 to +10.8 m).
- More looks give more chances for a phantom target (decision 0031). In 1 of the 90 test trials with failures on, house 5, the second round reported a phantom that two looks returned at the same piece of furniture. Before the change, no trial reported a false thing.
- `packages/agent` grows from 743 to 761 lines.

## What the tests show

- `uv run poe check` passes. The agent tests grow from 54 to 64, and no test calls a real model.
- A car that misses the target in each look of the first round finds it in the second round, after one more drive.
- A car whose first look returns a near piece, but not the target on it, finds the target in the second round, after it drove to each far piece.
- Without failures, the first round still skips a piece that a look returned up close, and the second round drives to it.
- With rooms only, each room gets one drive in each round.
- A tie between two targets goes to the one that the first look returned first, for 8 pairs of positions. The old code failed 2, 5, and 5 of the 8 pairs with `PYTHONHASHSEED` 1, 2, and 3.

## What the eval shows

The rated design makes one model call, and the planner uses only its ratings. So `replay_rated.py`, a script outside the repository, runs each eval again with the ratings that each trial got in the paid run, and calls no model. Without the change, the replay gives the same table as each paid run, number for number. These are the runs of decisions 0030, 0032, and 0034, and of the test tasks of 29 November 2026, all with Claude Haiku 4.5.

| Run | Trials | Found before | Found after | SPL before | SPL after | Mean path before | Mean path after |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Training, failures on | 40 | 90.0% | 95.0% | 0.467 | 0.472 | 26.5 m | 33.5 m |
| Training, furniture list | 60 | 100% | 100% | 0.551 | 0.551 | 16.3 m | 16.3 m |
| Training, rooms only | 60 | 100% | 100% | 0.422 | 0.422 | 16.6 m | 16.6 m |
| Training, find again, memory, moved | 32 | 100% | 100% | 0.428 | 0.428 | 28.2 m | 28.2 m |
| Test, failures on | 90 | 72.2% | 93.3% | 0.336 | 0.371 | 18.8 m | 25.4 m |
| Test, furniture list | 90 | 96.7% | 100% | 0.434 | 0.434 | 12.4 m | 12.7 m |
| Test, rooms only | 90 | 96.7% | 100% | 0.364 | 0.364 | 13.5 m | 14.3 m |
| Test, find again, memory, moved | 75 | 100% | 100% | 0.507 | 0.507 | 15.1 m | 15.1 m |

![Found share and SPL of the rated design with one round and with a second round, replayed with the saved ratings](../images/second-round-eval.png)

- On the training tasks with failures on, the found share rose by 0.050 per task (95% interval +0.000 to +0.125). On the test tasks with failures on, it rose by 0.211 (+0.122 to +0.311), and the SPL by 0.034 (+0.010 to +0.075).
- Each trial that found the target before the change has the same trail after it: 65 of 65 on the test tasks with failures on.
- With failures on, the rated design now finds about as often as the loop design: 93.3% against 88.9% on the test tasks.
- The failures that led to this change came from the test houses. So the test numbers after the change are not a clean held-out result. The training numbers are the clean check, and they have few failures to fix: 4 of 40 trials before the change.

## How I explain it

When I search my home for keys and do not find them, I do not stop. I search once more, and this time I walk up to each place, even the places that I only saw from the door. The rated design now does the same: one fast round that trusts what it saw, and then one slow round that drives to each place.

## Sources

- The rated design and its planner: decision 0028.
- The rooms-only condition: decision 0030.
- The failures in the house world: decision 0031.
- The check look and the second drive: decision 0032.
- The 1.5 m rule for checked furniture: decision 0029, used in decisions 0030 and 0033.
- The test-house run: the dev log of 29 November 2026.
