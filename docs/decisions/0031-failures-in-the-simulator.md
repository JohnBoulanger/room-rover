# 0031 Failures in the simulator: blocked drives, timeouts, misses, and phantoms

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

Decision 0016 point 4 plans recovery: the simulator injects failures, and the agent must recover. A real car meets a person in the way, a drive that stops early, and a detector that is wrong. Until now, each drive in the house world arrives and each look is correct. How do the two agent designs search when the car fails?

## Decision

1. **Four failures.** The house world can fail in four ways.
   - A blocked drive. With the probability P_BLOCK, a drive returns `BLOCKED`, and the car does not move. The block is temporary, like a person in the way. The next drive to the same goal is not blocked.
   - A timeout. With the probability P_TIMEOUT, a drive stops halfway along its path and returns `TIMED_OUT`. The car stays at the last cell centre at or before half the path length.
   - A miss. With the probability P_MISS, a look leaves out each thing of the target kind that it sees. The furniture stays in the look.
   - A phantom. With the probability P_PHANTOM, a look adds one thing of the target kind that is not in the house. It is at the position of a random piece of furniture that the same look returned.
2. **The rates.** P_BLOCK is 0.1, P_TIMEOUT is 0.1, P_MISS is 0.2, and P_PHANTOM is 0.05. These are guesses for a first measurement, not measurements of a real car.
3. **Off by default.** The failures are on only with the eval option `--faults`. Without it, every number is the same as before this change.
4. **The failures are in `car_sim`.** `Faults` in `packages/sim/src/car_sim/faults.py` holds the target kind, a seed, and the four probabilities. The eval runner gives it to `HouseWorld`. `car_agent` does not know about it.
5. **A seed for each trial.** The random numbers come from the seed `faults <task seed> <repeat>`. So a trial repeats, and each searcher meets the same failure rates in the same task and repeat.
6. **A phantom is never next to a real target.** A phantom goes only on furniture that is more than `PHANTOM_CLEARANCE_M` (1.0 m) from each thing of the target kind in the house. The grader accepts a report within `FOUND_TOLERANCE` (0.5 m) of a real target. So a report of a phantom is always a false find. A test checks that 0.5 m is less than 1.0 m.
7. **The output.** The first line says "Failures: off." or "Failures: on" with the four rates. With `--faults`, a line after the table gives the failures that each searcher met, summed over its trials. Each `--out` trial records its count of each failure, and the file records `faults`.
8. **The baselines do not change.** A baseline drives to each place one time, and it looks where the car stopped. So a failed drive counts as a visit, and each baseline ends. A baseline reports the first thing of the target kind in a look, so a phantom gives a false find.
9. **The agent designs do not change.** The first measurement is of both designs as they are. Each design reacts as its code is now:
   - The loop design gives the model the text of the drive result. For `BLOCKED`, the text in `packages/agent/src/car_agent/tools.py` is "The car cannot reach {place}: no free path goes there." So the model reads a temporary block as a permanent one. For `TIMED_OUT`, the text says that the car stopped on the way, and the model can drive again. After a miss, the model can look again. `report_found` accepts each thing that a look returned, so a report of a phantom is a false find.
   - The rated design does not read the drive result. It marks a place as checked before the drive. After a blocked or a timed out drive, the car looks from where it stopped, and the code does not drive to that place again. After a miss, the place is checked, and the code does not look there again. The code reports the first thing of the target kind in a look, so a phantom gives a false find.
10. **The sweep refuses a run with failures.** `scripts/sweep_rated_planner.py` replays each trial as repeat 0, so it cannot repeat the failures of repeats 1 and 2. It stops with an error for an `--out` file with `faults`.

## Options that lost

- **A permanently blocked door.** Of the first 200 training houses, 161 have two or more rooms. Of these, 160 are trees: they have one door fewer than rooms, so each door is the only way into the rooms behind it. One permanently blocked door then cuts off rooms, and a task can become impossible. A temporary block tests the recovery and keeps each task possible.
- **The failures in the agent package.** Then the agent knows the test. A real car does not tell the agent when its detector is wrong. The failures are a property of the world, so they are in the simulator.
- **A separate `inspect` tool now.** Decision 0016 plans `inspect`, a slower second check of one candidate. I first measure the two designs as they are. Then the measurement shows if a fix is necessary, and which fix.
- **A phantom at any furniture of the look.** In a look that returns the real target, its holder is within 0.5 m of it. A phantom there gets the grade success, so it is not a phantom.
- **A block that can happen again on each try.** For a searcher that tries again, it is close to a permanent block. With one block only, a second try always works, so the eval shows if a design tries again.

## What this costs

- `packages/sim/src/car_sim/house_world.py` grows from 85 to 150 lines, and the new `faults.py` has 38 lines. `packages/agent/src` does not change.
- Each failure is drawn from one random generator in a fixed order. When two searchers drive different paths, they use the numbers in a different order. So they meet the same rates, not the same failures.
- A drive inside the cell of the car draws no failure. A drive of one cell that times out does not move the car.
- The rates are guesses. A measurement on the real car can change them (stage 7 in `README.md`).

## What the tests show

- `uv run poe check` passes with 317 tests. No test calls a real model.
- With a fixed seed and 2000 tries each, in the two-room test house: 229 blocked drives (0.115), 190 timeouts (0.095), 399 misses (0.200), and 107 phantoms (0.053). The tests accept each rate within 0.03.
- A blocked drive leaves the car in place, and the second drive to the same goal arrives. A timeout leaves the car on a cell centre inside the path, after half the path length within one cell. A miss removes the mug and keeps the table. A phantom lands on the sofa, and never on the table that holds the real mug.
- For each of the 9 tasks of the sample file, a look from the nearest view of the target with P_PHANTOM 1.0 returns the real target. The grader calls each report of a phantom in these looks a false find. This test fails when the clearance of point 6 is removed.
- Each baseline ends on each sample task when all four probabilities are 1.0.
- Two searchers with the same code meet the same failures in the same task and repeat.
- With failures off, the baselines on the sample file (`uv run python -m car_evals packages/sim/tests/data/procthor_sample.jsonl`, with and without `--condition rooms`) and a scripted model run of each design in each condition give the same output as before this change. Only the first line has the new words "Failures: off." In the `--out` files, only the new failure counts (all 0) differ. The transcripts also differ in `tracking_id` and `timeToFirstByteMs`, which are a random id and a clock time of each message.
- Two runs with `--faults` give the same output.

The baselines on the sample file, 9 tasks in 3 houses, 1 trial for each task, the seed 1:

| Condition | Searcher | Success, off | Success, on | SPL, off | SPL, on | False find, on | Blocked, timeouts, misses, phantoms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Furniture | Random room order | 100.0% | 44.4% | 0.311 | 0.159 | 33.3% | 13, 10, 1, 3 |
| Furniture | Nearest room first | 100.0% | 66.7% | 0.333 | 0.238 | 11.1% | 13, 11, 1, 1 |
| Furniture | Perfect searcher | 100.0% | 66.7% | 1.000 | 0.667 | 0.0% | 3, 0, 0, 2 |
| Rooms only | Random room order | 100.0% | 66.7% | 0.229 | 0.178 | 33.3% | 11, 10, 0, 3 |
| Rooms only | Nearest room first | 100.0% | 66.7% | 0.224 | 0.167 | 33.3% | 11, 11, 0, 4 |
| Rooms only | Perfect searcher | 100.0% | 66.7% | 1.000 | 0.667 | 0.0% | 3, 0, 0, 2 |

- The perfect searcher drives one time. Its first drive is blocked in 3 of the 9 tasks. It does not try again, so it looks from the start and does not find the target. That gives 6 of 9, 66.7%. Its 2 phantoms come in looks that also return the real target first, so it reports the real target.
- With failures off, no searcher has a false find. With failures on, each false find of random room order in the furniture condition is a phantom: 3 phantoms and 3 false finds.

## How I explain it

A real car is not perfect. A person stands in the door, a drive stops early, and the detector misses a thing or sees a thing that is not there. The simulator now does these things at fixed rates. The agent gets no warning. The eval counts the failures and shows how much each design loses.

## Sources

- The plan for failures and recovery, and the `inspect` tool: decision 0016.
- The grader and its tolerance of 0.5 m: decision 0020.
- The repeats of each task and pass^k: decision 0025.
- The sight rule of a look: decision 0029.
- The rooms only condition: decision 0030.
- A tree is a connected graph with one edge fewer than its nodes: Wikipedia, "Tree (graph theory)", <https://en.wikipedia.org/wiki/Tree_(graph_theory)>.

## What the eval shows

Both designs ran with `--faults` on the first 20 training tasks, with 2 trials for each task and Claude Haiku 4.5, at commit c25d07c. I used 2 trials and not 3, because the cost bound of one task with 3 trials is US$6, and US$6.74 of the budget was left.

| Searcher | Found | pass^2 | False find | SPL | Blocked, timeouts, misses, phantoms met |
| --- | --- | --- | --- | --- | --- |
| Random room order | 26 of 40 | 45.0% | 25.0% | 0.247 | 31, 30, 1, 11 |
| Nearest room first | 24 of 40 | 35.0% | 27.5% | 0.178 | 40, 36, 4, 13 |
| Perfect searcher | 30 of 40 | 60.0% | 0.0% | 0.750 | 4, 2, 4, 2 |
| Loop design | 27 of 40 | 45.0% | 22.5% | 0.349 | 14, 9, 6, 10 |
| Rated design | 31 of 40 | 60.0% | 12.5% | 0.384 | 13, 17, 3, 6 |

- Neither design recovers. Each one reports a phantom when it sees one: the loop design made 9 false finds after 10 phantoms, and the rated design made 5 false finds after 6 phantoms. False finds are the largest cause of the failed trials.
- The loop design never tried a blocked drive again: 0 of 14 times. The tool result says "The car cannot reach {place}: no free path goes there.", which says that the block is permanent. The prompt says "call report_found with its name at once", so the model does not check a detection with a second look.
- The rated design does not use the drive status: a failed drive counts as a visit.
- The perfect searcher drives once, so each of its 4 blocked drives in 40 trials was a failure: 30 of 40.
- The difference between the two designs (31 and 27 of 40) is not clear with 40 trials.
- The two runs cost US$0.9224 and US$0.1374.
