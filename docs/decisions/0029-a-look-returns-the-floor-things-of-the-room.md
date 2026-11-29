# 0029 A look returns the floor things of the room at any distance

Status: accepted. Date: 2026-11-28. Area: perception.

## Question

Decision 0021 asks for a second eval condition, "rooms only". In it, the car finds the furniture with its looks. With the rule of decision 0019, a look returns an object only when its centre is within 1.5 m. So the car in a room does not get the bed on the other side of the room. What must a look return, so that the car can find the furniture of a room?

## Decision

1. **The floor things of the room.** A look returns each thing that stands on the floor in the room where the car is, at any distance in that room. A thing stands on the floor when no furniture holds it. The look does no line check for these things.
2. **Small things keep the rule of decision 0019.** A look returns a thing on furniture, or a floor thing of another room, only when its centre is within 1.5 m and no wall is on the line.
3. **One rule for the look and the grader.** `is_in_sight()` in `packages/sim/src/car_sim/sight.py` holds the rule. The look, the task check, the shortest path, and the grader all use it. Before, `car_evals` had its own copy of the 1.5 m rule.
4. **Targets on the floor.** A task target is a kind that furniture holds (decision 0020). But each object of that kind counts, and some kinds also stand on the floor. A look now returns such an object from each point of its room, and the grader agrees.
5. **The checked furniture of the rated agent.** Decision 0028 marks a piece of furniture as checked when a look returns it. With the new rule, one look would mark all the furniture of a room. Now a piece is checked when a look returns it and the car is 1.5 m or less from it (`CLOSE_LOOK_M` in `rated.py`), or when the car drove to it.

## Options that lost

- **A longer fixed range for large furniture.** It needs a range for each kind and a line check for each item. I have no measurement for these ranges. Decision 0019 names the same gap for small objects.
- **A separate perception call for each room.** A tool such as `survey_room` would list the furniture of a room. It adds one tool and one model turn for each room. Decision 0021 point 3 says that one loop serves both conditions. With the room rule, `look_around` does this work.
- **Keep the 1.5 m rule.** Then the rooms only condition cannot work. Decision 0021 names this gap.
- **Only the targets on furniture count.** Then a television on the floor in front of the car is a false find. Decision 0020 counts each object of the target kind, because a person asks for "the television" too.

## What I measured

All on 28 November 2026, with scripts that I did not keep in the repository.

| Check | Result |
| --- | --- |
| The three baselines on the sample file, furniture condition, before and after | The same: SPL 0.311, 0.333, and 1.000, mean path 51.9 m, 31.9 m, and 8.8 m. |
| Things that one look returns, 1,000 looks from random cells of the first 200 validation houses | Before: 2 at the median, 3.4 at the mean, 24 at the most. After: 10 at the median, 10.3 at the mean, 29 at the most. |
| The things that the new rule adds to one look | 6.9 at the mean. 4.5 of them are of the 18 furniture kinds of decision 0020. |
| Time for one look | 0.10 ms at the median, 1.56 ms at the most. |
| Floor things of a target kind of their house, first 200 training houses | 197: 90 house plants, 79 televisions, 13 basketballs, 12 baseball bats, and 3 safes. 15 of the 600 tasks have one. |
| Tasks that changed, first 200 training houses, 3 for each house, seed 1 | 4 of 600 have a new target kind. The start room held a floor thing of the old kind, so the look at the start now returns a target, and the task is not valid. The first 20 tasks, which decisions 0027 and 0028 used, are the same. |
| Tasks that changed, first 200 validation houses | 3 of 597. The first 30 tasks, which the first eval of the dev log used, are the same. The 9 tasks of the sample file are the same. |
| The rated agent in the furniture condition, 60 training tasks, scripted ratings: all 0, and a number from a hash of each name | 118 searches had the same task before and after. 116 drove the same trail. The 2 others are the task "find the television" in house 11. One television stands on the floor of another room, and the new rule returns it as soon as the car is in that room. The trails became shorter: 34 and 55 cells in place of 76 and 97. |
| The look at the counter top in house 2 of the sample file | 26 things, before 17. |

## What this costs

- Each look result is longer. In the furniture condition, the model agent of decision 0023 now also gets the names of the furniture of the room in each look. So its numbers in decisions 0027 and 0028 do not compare directly with a new run. I must run the furniture condition again before I compare the two conditions.
- The look does no line check for the floor things of the room. In an L-shaped room, it returns a sofa round the corner. A real camera does not see it.
- A floor thing far away comes back with its exact position. A real detector makes more errors at a distance.
- A floor thing is not always furniture. In the sample file, 38 of the 109 floor things are not of a furniture kind, for example 12 paintings and 7 house plants. Decision 0030 says which floor things the searchers visit.
- The rated agent now holds the number 1.5 m of the house world. A different car needs a different number, as for the system prompt in decision 0023.

## How I explain it

When I walk into a room, I see the bed and the table at once. From the door, I do not see the keys on the table. The car now works the same way. The floor things of its room come back from each point of the room, and the small things come back only from near.

## Sources

- The 1.5 m rule and the comparison with AI2-THOR: decision 0019. AI2-THOR saw 213 pairs that the rule did not return, and most of them were large furniture, such as a bed.
- The gap in the sight rule and the plan for two conditions: decision 0021.
- The 18 furniture kinds and the rule that each object of the target kind counts: decision 0020.
