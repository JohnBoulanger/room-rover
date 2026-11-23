# 0020 Search tasks, the grader, and the baselines with no model

Status: accepted. Date: 2026-11-22. Area: agent.

## Question

What is one search task, how does code judge a search, and which simple programs give the reference numbers?

## Decision

Decision 0017 gives the design of the eval harness. This record has the choices that the code needed. The code is the package `packages/evals`, `car_evals`. It imports the simulator. The simulator and the agent must not import it, and a check enforces that.

A coding agent wrote all of it, also the task type and the grader, which decision 0015 gives to me. I chose this on 22 November 2026 to finish stage 1. The learning page `docs/learn/house-world.html` shows the task type and the grader, so that I can read them and change them.

1. **Task.** A `SearchTask` has five fields: the number of the house in the house file, the start position, the kind of the target, the task kind, and a seed. Only the task kind "find one object" exists.
2. **Valid task.** The target is a small object: furniture holds it in the open, and its kind is not a furniture kind. The car can reach a cell from which a look returns a target. No look returns a target at the start.
3. **Known map.** The searcher gets the rooms, the openings, and each object on the floor of a furniture kind. The furniture kinds are the 18 kinds that hold an object in the 1,000 validation houses. The searcher does not get the small objects.
4. **Report.** A searcher returns one position, or nothing.
5. **Grader.** A report is a success when an object of the target kind in the open is within 0.5 m of the reported position, and that object was in view from a cell where the car looked around. Each other position is a false find. No position is "not found". The grader reads the house data, which the searcher never sees.
6. **Baselines.** Random room order and nearest room first search room by room. In a room, they drive to each piece of furniture, the nearest first by path length, and they look around one time at each. They differ only in the order of the rooms. The perfect searcher gets each object on its map. It drives the shortest path to a cell that sees a target, and it looks one time.
7. **SPL.** The shortest path of a task is the path from the start to the nearest cell from which a look returns a target. The perfect searcher drives this path, so its SPL is 1.
8. **Runner.** Each searcher gets a new house world. Its random number generator starts from the text "searcher" and the seed of the task, so its numbers do not repeat the numbers that made the task. The runner rejects a task that is not valid. The runner reads the driven path, the simulated time, and the looks from the house world.

## Options that lost

- **The target is one object, named by its id.** A detection has a kind and a position, and no id. So a searcher cannot tell two remote controls apart, and a person asks for "the remote control" too. Each object of the kind counts.
- **The grader trusts the detection of the searcher.** Stage 3 gives the look false detections. A grader that trusts a detection would score a false detection as a success.
- **A report must match the position exactly.** Stage 3 also adds an error to the position of a detection. The 0.5 m is my choice, and I have no measurement for it.
- **A correct position is a success, also with no look.** A review found this defect in my first grader. A searcher that reported the centre of a dining table from its map, with no drive and no look, got a success and an SPL of 1.0. In the 3 sample houses, 121 of 183 small objects in the open are within 0.5 m of the centre of their furniture. So a report counts only when the car looked from a cell that has the target in view. The same rule removes an object in a fridge.
- **The searcher gets the random numbers of the seed of the task.** A review found that the start cell and the room order of the random baseline then came from the same numbers. In one house, one band of start cells put the same room last in 2,612 of 2,612 seeds.
- **Each object on the floor is on the known map.** In the 1,000 validation houses, 36 kinds of objects are on the floor or on a wall, and 18 of them never hold an object. Examples are 4,164 paintings and 588 floor lamps. A stop at a painting or a floor lamp finds no held object. A target kind that is on the map would also need no search.
- **A baseline looks from each cell of the floor.** Decision 0019 measured that 99.6% of the held objects in the open are in view from the cell of their furniture. So one look at each piece of furniture is enough.
- **"Nearest" by straight-line distance.** A straight line goes through walls. The car has the floor map, so the baselines use the path length.
- **The baselines are in `packages/agent`.** I must be able to read all of that package, so it stays small. The baselines are reference programs for the evals.

## Measurements

The run of 22 November 2026 used the first 200 houses of `val.jsonl.gz`, with 3 tasks for each house and the seed 1. The command was `uv run python -m car_evals val.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1`. It took 175 seconds on my PC.

| What I measured | Result |
| --- | --- |
| Tasks | 597 tasks with 60 target kinds. One house has 1 room and no small object, so it gave no task. |
| The 200 houses | 3.6 rooms and 18.4 pieces of furniture on the known map, at the mean. |
| Shortest path of a task | 3.9 m at the median. |

| Searcher | Success | SPL | False finds | Mean path | Mean simulated time | Mean looks |
| --- | --- | --- | --- | --- | --- | --- |
| Random room order | 594 of 597, 99.5% | 0.310 | 0 | 32.2 m | 159.7 s | 8.3 |
| Nearest room first | 594 of 597, 99.5% | 0.316 | 0 | 23.3 m | 129.4 s | 8.2 |
| Perfect searcher | 597 of 597, 100% | 1.000 | 0 | 5.3 m | 23.8 s | 1.0 |

- Nearest room first drove a shorter path than random room order in 223 tasks, the same path in 234 tasks, and a longer path in 140 tasks.
- The two baselines failed in the same 3 tasks. The targets were a loaf of bread, two times in one house, and an egg. Each lies on a counter top, 1.46 m and 1.35 m from the centre of the counter top. The car stops at a cell near that centre, and the target is not in view from that cell.
- The mean path of nearest room first is 4.4 times the mean path of the perfect searcher. The model agent of stage 2 must use this room.

![A floor plan with the paths of three searchers to a laptop, and a bar chart of the mean path of each searcher](../images/baselines-first-results.png)

Left: one task in a house of 7 rooms. The car starts at the kitchen table and must find the laptop. Right: the mean path of each searcher in the 597 tasks.

## Not built yet

- Decision 0017 asks for 3 to 5 trials for each task and for pass^k. The baselines give the same result for the same seed, so each task ran one time.
- Decision 0017 asks for numbers from the test houses only. This run used the validation file, because it is the only house file that I downloaded. The baselines have no part that is tuned.
- No step budget and no cost budget exist. A baseline stops when it has no furniture left.
- A trial stores the trail of the car and the steps where it looked. It stores no transcript, because a baseline has no conversation.

## What this costs

- A searcher is Python code in the same process as the house world. Nothing stops such code from reading the private house data of the simulator. The baselines do not do this. The model agent of stage 2 reaches the car only through tools.
- The baselines stop at each chair and each fridge, and no small object in the open is in a fridge. A better baseline would skip those places. So "better than nearest room first" is a low bar.
- The furniture kinds come from the validation houses. A house file with a new kind of furniture needs a new list.
- All valid targets are held by furniture. A plunger on the floor is never a target.

## How I explain it

A task is one exam question: a house, a start, and a thing to find. The grader has the answer key, which is the house data. Two simple programs give the low mark, and a program that reads the answer key gives the top mark. The agent must land between them, and well above the low mark.
