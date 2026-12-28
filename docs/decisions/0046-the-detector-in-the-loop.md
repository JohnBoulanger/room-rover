# 0046 The detector in the loop: a chance to find each small object by distance

Status: accepted. Date: 2026-12-12. Area: perception.

## Question

Decision 0035, point 4, measured OWLv2 in rendered training houses: one look finds about a third of the small objects near the car, fewer far away, and no distance separates "seen" from "not seen". It said that the house world must replace the fixed 1.5 m sight rule of decision 0019 with a chance for each distance band, in a later record. How does a look use that chance, for which camera height, how does it relate to the guessed misses and phantoms of decision 0031, and what must the agent know?

## Decision

1. **A chance for each distance band.** With the eval option `--detector owlv2`, a look returns a small object with the chance of its distance band, at any distance. A small object is a thing that furniture holds and whose kind is not a furniture kind (decision 0020). It must not be shut in (decision 0019), and no wall may be on the line. The distance is on the floor plan, from the centre of the cell of the car to the centre of the object, as in decision 0019. The code is `car_sim/detector.py`.

| Distance | 0 to 1 m | 1 to 1.5 m | 1.5 to 2 m | 2 to 3 m | 3 to 5 m | 5 to 8 m | 8 m or more |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Chance that one look finds it | 0.33 | 0.35 | 0.32 | 0.25 | 0.18 | 0.12 | 0.08 |

2. **The camera is at 1 m.** The chances are the "found" column of decision 0035 for the camera 1 m above the floor.
3. **The same place gives the same answer.** The draw for an object depends only on the seed of the trial, the object, and the grid cell of the car. A second look from the same cell returns the same small objects. A look from another cell draws again.
4. **Furniture and floor things stay as before.** A look still returns the floor things of its room at any distance (decision 0029), the floor things of other areas up to 6 m in an unknown home (decision 0038), and a held thing of a furniture kind by the 1.5 m rule.
5. **The detector brings its phantoms.** Each look adds one phantom target with the probability 0.05, by the rule of decision 0031, point 1: on a piece of furniture of that look, more than 1.0 m from each real target. A phantom is drawn again for each look. The 0.05 is now a measurement: decision 0035 set the threshold so that 672 of 13,452 pairs of one look and one kind (0.050) had a false detection.
6. **The detector replaces the guesses of `--faults`.** With both options, a look draws no miss with P_MISS 0.2 and no second phantom. Blocked drives and timeouts stay.
7. **An option, not the default.** Without `--detector`, each number is the same as before. The option works for single finds and for rows (`--row`). `--dog` refuses it, because decision 0035 measured small objects, not a dog.
8. **The grader trusts the looks, not the 1.5 m rule.** With the detector, a report is a success when a look of that search returned a real target within 0.5 m. `HouseWorld.returned_ids` holds the ids of the real things that each look returned. The tasks and the shortest path still use the 1.5 m rule, so the tasks are the same with and without the detector.
9. **The loop and explore agents learn that a look finds by chance.** `with_detector()` in `car_agent/prompt.py` changes their system prompt in two places. The sentence "It shows the small things only within about 1.5 m" becomes: "The camera finds a small thing only by chance, when no wall hides it: one look finds about one small thing in three within 2 m, one in four at 2 to 3 m, and fewer from farther. A second look from the same place misses the same small things again, but a look from another place gives a new chance." The check of decision 0032 now says "look again from the same place before you report it". The runner passes `detector=True` to `search` and `explore` only with `--detector`. The tool descriptions do not change.
10. **The rated design does not change.** Its code already looks up to 3 times in one place before a report, and its second round drives to each piece of furniture again (decision 0037).
11. **The output.** The first line ends with "Detector: ...". With the detector, the line after the table counts the misses and the phantoms. A miss counts only when the 1.5 m rule would have returned the target. `--out` writes `detector`.

## Options that lost

- **The camera at 0.3 m, the car camera of decisions 0042 and 0044.** Within 1.5 m, only 20% to 30% of the small objects are in view from 0.3 m, because the top of the furniture hides them (decision 0035). For an object on a table top, that is true from every place. A chance for each place would let a car at 0.3 m find an object that it can never see, after enough looks. A model for 0.3 m needs a rule by the height of the holder, and decision 0035 did not measure by holder. From 1 m, 75% to 83% of the objects within 1.5 m are in view, so most misses come from the detector itself. A car that must find keys on a table also needs its camera above the table top. The kit, and with it the real height, comes in stage 6 (decision 0014).
- **A new draw for each look, like P_MISS of decision 0031.** Then 4 looks from one place find an object at 1.2 m with 1 − 0.65^4 = 82%, and SPL does not count looks. Each look of decision 0035 was 4 frames from one place. A second look from that place sees almost the same frames, and OWLv2 gives the same boxes for the same frame.
- **One draw for each block of 1 m.** I have no measurement of how the finds of two near places relate. The grid cell is the unit of position of the house world, and a block of 1 m adds edges that the house does not have.
- **A phantom that repeats from the same place.** Decision 0035 did not measure whether a false detection comes back from the same place. If it did, two looks from one place would confirm it, and the check of decision 0032 would need two places. A phantom for each look keeps that check as it is. The real car must measure this.
- **The detector on top of P_MISS 0.2.** That counts the misses twice. The curve already holds every miss of OWLv2 in the rendered frames: about 0.65 within 1.5 m, against the guess of 0.2.
- **The detector as the default.** It changes each number in `README.md` and the dev log, the camera height of the car is not known, and no model has run with it yet. A later record can make it the default after a model run.
- **The grader keeps the 1.5 m rule.** Then a report of a target that a look found from 4 m is a false find.
- **A shortest path from the detector.** A chance gives no single shortest path. With the 1.5 m path, the task set does not change, and a run with and a run without the detector compare task by task.
- **A tool to look from another side of a piece of furniture.** `go_to` stops at one cell beside each piece (decision 0043), so the model cannot choose a second side of the same piece. A new tool or a goal in metres would change the tools of both designs. The model can look from the next piece of furniture or the room point. I first measure the agent as it is.
- **New tool descriptions for the detector.** The description of `look_around` says "the small things within about 1.5 m". A change would also change the prompt of each run without the detector. The system prompt carries the chances.

## What I measured

All on 12 December 2026, in a cloud container with no GPU, on the first 100 houses of the ProcTHOR-10K training file, seed 1, with no model call. Before is commit `c458552`; after is commit `0d84a0d`.

Single finds, 300 tasks, map known:

| Searcher | Success, rule | Success, detector | SPL, rule | SPL, detector | False find, detector |
| --- | --- | --- | --- | --- | --- |
| Random room order | 95.3% | 58.7% | 0.280 | 0.252 | 25.3% |
| Nearest room first | 95.3% | 59.7% | 0.316 | 0.293 | 24.3% |
| Perfect searcher | 100.0% | 39.0% | 1.000 | 0.390 | 3.3% |

Rows of 4 in an unknown home, 97 rows, nearest place first:

| Find | Success, rule | Success, detector | SPL, rule | SPL, detector |
| --- | --- | --- | --- | --- |
| 1 | 95.9% | 68.0% | 0.287 | 0.366 |
| 2 | 95.9% | 63.9% | 0.636 | 0.362 |
| 3 | 95.9% | 58.8% | 0.715 | 0.390 |
| 4 | 99.0% | 67.0% | 0.727 | 0.395 |

- Without `--detector`, both runs and a run with `--faults` give the same tables as commit `c458552`. Two runs with `--detector` give the same table.
- The phantoms cause most of the lost finds. Nearest room first made 73 false finds, 48 not found, and 179 finds in 300 tasks. The program reports the first target that a look returns, as decision 0031 point 8 says. A script that set the phantom rate to 0 gave 76.3% success and SPL 0.331 for nearest room first, 76.3% and 0.282 for random room order, and, for the rows, 91.8%, 76.3%, 62.9%, and 66.0% success, all with 0 false finds.
- The perfect searcher looks one time from the nearest cell of the 1.5 m rule. It found the target in 117 of 300 tasks (39.0%), near the chance of 0.33 to 0.35 for that distance.
- With `--faults` and `--detector`: random room order 59.0% and SPL 0.243, nearest room first 60.0% and 0.298, the perfect searcher 34.0% and 0.340.
- SPL rose on find 1 of the rows (0.287 to 0.366), because a look can now find a target from farther than 1.5 m. 19 of the 66 finds had a path shorter than the shortest path of the 1.5 m rule, and SPL counts that as 1. For nearest room first in single finds, it was 33 of 179 finds.
- Time: 18.8 s for the 300 single finds (16.2 s with the rule) and 52.0 s for the 97 rows (72.3 s with the rule; the rows end sooner, after 2,277 looks against 2,652).

## What this costs

- SPL with the detector is not the same measure as SPL with the rule. A find from far beats the 1.5 m path. Success and the false finds are the clearer numbers.
- The perfect searcher is no longer a ceiling. It looks once, and one look finds about a third of the objects.
- The baselines report each phantom. A program that checks with a second look, as the agents do, would score higher. The baselines stay as they are, so old and new numbers compare.
- One curve for each size. Decision 0035 found 3% of the objects under 0.1 m and 49% of the objects of 0.4 m or more. The house world gives a key chain and a laptop the same chance.
- The curve comes from rendered frames of 50 training houses with simple light. A real camera in my home can give better or worse numbers.
- The rendered replay of decision 0042 still films from 0.3 m. Its frames do not show what the detector model assumes.
- A move of one cell, 0.25 m, gives a new draw. A model that learns this can look again after a short drive.
- The bands have steps: an object at 0.99 m has the chance 0.33, and one at 1.01 m has 0.35.

## What the tests show

- `car_sim`: 26 new tests in `packages/sim/tests/test_detector.py`. With a fixed seed and 2,000 tries for each band, each find rate is within 0.03 of its chance, in a hall of 12 m. A second look from the same cell gives the same answer. Looks from two cells both find the object with 0.35², within 0.03. The table and the sofa come back from each look. A wall and a fridge hide; a door does not. The phantom rate is 0.05 within 0.03, and with `--faults` at P_MISS 1.0 and P_PHANTOM 1.0 the rates are still the detector's.
- `car_evals`: 10 new tests. A report of a target that a look found from beyond 1.5 m is a success, and a report of a target that no look returned is a false find. A floor target that a look returned is a success; the first version of `returned_ids` held only the small objects, and the baselines got 1.0% to 1.7% false finds with no phantom, until the ids of each real thing went in. Twin searchers meet the same finds in each task and repeat, also in rows. The loop agent gets the detector prompt only with the option, and the rated agent keeps its prompt. The option names itself, counts the failures, and goes into `--out`. `--dog` refuses it.
- `car_agent`: 4 new tests of `with_detector`: each change lands, "1.5 m" is gone, and the rating prompt does not change.

## How I explain it

Before, the car saw every small thing within 1.5 m and nothing farther. Now it sees each small thing with a chance from a real measurement of a detector, about one in three near the car and fewer far away. If it looks again from the same spot it sees the same things, as a real camera would. The agent is told this, so it knows that to find a missed object it must look from somewhere else.

## Sources

- The measured curve, the threshold, and the 0.3 m and 1 m cameras: decision 0035.
- The misses, the phantoms, and their seeds: decision 0031. The check with two looks: decision 0032. The second round of the rated design: decision 0037.
- The sight rule and the floor things: decisions 0019, 0029, and 0038. The stop beside furniture: decision 0043. Small objects: decision 0020.
- The car camera at 0.3 m in the replay: decisions 0042 and 0044.
