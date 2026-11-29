# 0030 The rooms only condition: a point in each room, the baselines, and both agent designs

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

Decision 0021 plans a second eval condition, "rooms only". The car knows the rooms and the doors, and it does not know the furniture. How do the baselines and the two agent designs search in it?

## Decision

1. **The condition.** `--condition rooms` gives each searcher a known map with the rooms and the openings and no items. `--condition furniture` is the default, and it gives the known map of decision 0020. The perfect searcher always gets the full house. The first output line names the condition, and the `--out` file stores it.
2. **A point in each room.** `Room.inside_point()` in `packages/core/src/car_core/house.py` gives the centroid of the room outline when the centroid is inside the room. Else, it takes the horizontal line through the centroid and gives the middle of the widest part of that line inside the room. The car drives to this point to look into a room.
3. **The furniture kinds move to `car_core`.** `FURNITURE_KINDS` holds the 18 kinds of decision 0020. The baselines and the rated agent both need it, and `car_agent` must not import `car_evals`.
4. **The baselines.** In the furniture condition, they do not change. In the rooms condition, they take the rooms in the same order as before: nearest first by the path length to the room point, or a random order from the seed. In each room, the car drives to the room point and looks. Then it drives to each piece of furniture that the look returned in that room, the nearest first by path length, and looks there. Then it goes to the next room.
5. **The loop design.** One system prompt and one loop serve both conditions, as decision 0021 point 3 says. When the map has no items, the first message lists each room with "(furniture not known)" and then the doors. `go_to` also accepts a room name, and it drives to the room point. The system prompt says what a look shows (decision 0029). It has one new line: "When the furniture is not known, drive into the most likely room with go_to and the room name, and look. The look gives the names of the furniture of that room."
6. **The rated design.** When the map has no furniture, the model rates the rooms with `give_ratings`, with the room names of the first message. The rating prompt is one prompt for both conditions. It says that the model rates the rooms when the furniture is not known. Code chooses each room by (rating + FLOOR) / (distance to the room point + K), with FLOOR 0.5 and K 1.0 m of decision 0028. In each room, the car drives to the room point and looks. Then it visits each piece of furniture that the look returned in that room, the nearest first by straight line, and looks there. It stops when a look returns a thing of the target kind. A piece that a look returned from 1.5 m or less is checked, and the car does not drive to it (decision 0029). After the last room, the stop value is `gave_up`.
7. **The sweep.** `scripts/sweep_rated_planner.py` reads the condition from the `--out` file and replays the search in that condition. For a rooms run, K and FLOOR then apply to the rooms.

## Options that lost

- **The mean of the corners as the room point.** It is simpler, but for an outline that is not convex it can also be outside the room. It also moves to a wall that has more corners. The centroid depends only on the area.
- **The centre of the grid cell farthest from the walls.** The grid is in `car_sim`, and `car_agent` must not import it. The agent and the baselines must use the same room point.
- **Each floor thing is a place to visit.** In the sample file, 38 of the 109 floor things are not of a furniture kind, for example 12 paintings and 7 house plants. A stop at a painting finds no held object (decision 0020). So the baselines and the rated agent visit only the 18 furniture kinds. The loop model gets each name and chooses.
- **The rated agent rates the furniture after each room look.** It needs one model call for each room. Decision 0028 keeps one model call for each search. It is a later step, if the eval shows that the order inside a room is the problem.
- **A system prompt for each condition.** Then the difference between the two conditions also includes a change of the prompt. Decision 0021 point 3 asks for one loop.
- **A condition flag for each searcher.** Each searcher reads the known map, and a map with no items means rooms only. So the same function serves both conditions, and no flag goes through the code.

## What this costs

- `packages/agent/src` grows from 616 to 689 lines: `rated.py` from 127 to 180, `prompt.py` from 74 to 86, and `tools.py` from 115 to 123.
- The rated agent orders the furniture of a room by distance only. The model cannot say which furniture of the room is likely. In house 2 of the sample file, with the rating 10 for `Kitchen_1`, the car looks at 4 other kitchen places before the counter top with the coffee machine: 7 looks and 18.5 m.
- The baselines and the rated agent stop at each chair and each fridge of a room. Decision 0020 names this low bar.
- The room point can be under furniture. The house world has no furniture obstacles, so the car gets there. A real car can be blocked.
- A detection has no holder. So a box on a table near the room point is also a "piece of furniture" to visit, because `Box` is a furniture kind.
- The straight-line distance to a room point goes through walls, as in decision 0028.

## What the tests show

- `uv run poe check` passes with 287 tests. No test calls a real model.
- `Room.inside_point()`: a square kitchen gives its centre (2, 2). An L-shaped living room gives its centroid (6.33, 1.67). A thin L-shaped room has its centroid (1.36, 1.36) outside, and the point is (0.5, 1.36), inside.
- All 749 rooms of the first 200 training houses and all 726 rooms of the first 200 validation houses have a room point inside the room that snaps to a grid cell of the same room. In 3 rooms of each file, the centroid is outside and the second rule gives the point.
- A scripted search of the loop design in house 2 of the sample file, rooms only: `go_to("Kitchen_1")` arrives in 17 s. The look returns 19 things with `CounterTop_1` and no coffee machine. Then `go_to("CounterTop_1")`, a look, and `report_found("CoffeeMachine_1")`. The grader calls it a success, with 7.8 m.
- A scripted search of the rated design in the same house: the rating 10 for `Kitchen_1` finds the coffee machine with 1 model call. Each look after the first is in the kitchen.
- A rated search for a kind that is not in the house drives to each of the 7 room points one time, and it stops only at room points and at furniture of the 18 kinds.
- A sweep replay of a scripted rated run in the rooms condition drives the same trails and gives the same SPL as the run.
- Each of these changes fails a test: no furniture-kind filter in the rated agent, no room filter in the rated agent, and no condition in the sweep.

The baselines, with the first 200 training houses, 3 tasks for each house, and the seed 1:

| Tasks | Searcher | SPL, furniture | SPL, rooms only | Mean path, furniture | Mean path, rooms only |
| --- | --- | --- | --- | --- | --- |
| The first 20 | Random room order | 0.366 | 0.299 | 19.5 m | 23.1 m |
| The first 20 | Nearest room first | 0.297 | 0.213 | 26.2 m | 37.4 m |
| The first 20 | Perfect searcher | 1.000 | 1.000 | 6.4 m | 6.4 m |
| All 600 | Random room order | 0.296 | 0.274 | 29.7 m | 33.4 m |
| All 600 | Nearest room first | 0.300 | 0.265 | 22.6 m | 26.9 m |
| All 600 | Perfect searcher | 1.000 | 1.000 | 5.3 m | 5.3 m |

- In the 600 tasks, the rooms only path of random room order is longer in 462 tasks and shorter in 131. For nearest room first, it is longer in 444 and shorter in 152.
- Success is 99.3% with the furniture and 99.5% with rooms only, for both baselines. The difference is one task: the wine bottle in house 188. It lies 1.72 m from the centre of its counter top, so the nearest look of the furniture condition is 1.77 m from it. The room point of its kitchen is 0.48 m from it, so the first look in that room returns it.
- The nearest room first SPL of 0.297 on the first 20 tasks is the same number as in decision 0027, so the baselines did not change in the furniture condition.

## How I explain it

A guest in a home knows only the rooms. The guest walks into a likely room, looks around, and then checks the furniture there. Both agents now do the same. The model chooses the rooms, or rates them, and code drives the car to the middle of a room and then to the furniture that the look showed.

## Sources

- The plan for two conditions and one loop: decision 0021.
- The furniture kinds, the baselines, and the low bar: decision 0020.
- FLOOR, K, and the planner rule: decision 0028.
- The new sight rule and the checked furniture: decision 0029.
- The centroid of a polygon from its corners: Wikipedia, "Centroid", section "Of a polygon", <https://en.wikipedia.org/wiki/Centroid#Of_a_polygon>.

## What the eval shows

Both designs ran in both conditions on the first 20 training tasks, with 3 trials for each task and Claude Haiku 4.5, at commit a5ef598.

| Searcher | Furniture: success | Furniture: SPL | Rooms only: success | Rooms only: SPL | Cost for each trial, furniture / rooms |
| --- | --- | --- | --- | --- | --- |
| Random room order | 60 of 60 | 0.363 | 60 of 60 | 0.291 | none |
| Nearest room first | 60 of 60 | 0.297 | 60 of 60 | 0.213 | none |
| Loop design | 59 of 60 | 0.508 | 58 of 60 | 0.491 | US$0.0200 / US$0.0199 |
| Rated design | 60 of 60 | 0.551 | 60 of 60 | 0.422 | US$0.0034 / US$0.0021 |

- Without the furniture list, the loop design kept its SPL: −0.016 task by task, with a 95% bootstrap interval of −0.054 to +0.023. The rated design lost: −0.129, with an interval of −0.219 to −0.041. It rates only rooms, and in a room it visits the furniture nearest first, with no sense of where the object is likely.
- With rooms only, the rated design minus the loop design is −0.070 (interval −0.192 to +0.054). With the furniture list, it is +0.043 (interval −0.006 to +0.096).
- The loop design failed on one task: find the paper towel roll in house 1. In 2 of 3 trials with rooms only and in 1 of 3 trials with the furniture list, it drove to each room by name, looked from the room point, never drove to the furniture, and gave up after 20 model calls and 86.7 m. A look from the room point sees small things only within 1.5 m. With the furniture list, this happened because `go_to` now accepts a room name.
- The loop design with the furniture list fell from 0.548 before this change to 0.508 (−0.040, interval −0.094 to +0.003). Its looks are longer, and it can now drive to rooms. The rated design with the furniture list did not change: 0.538 before and 0.551 now (+0.013, interval −0.005 to +0.036).
- The four runs cost US$2.73: US$1.1944, US$1.1989, US$0.1273, and US$0.2059.
