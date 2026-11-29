# 0028 The model rates the furniture one time, and code chooses each drive

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

Does the search agent drive a shorter path when the model only says where the target is likely, and code chooses the order of the drives from the likelihood and the distance?

Decision 0016 put the belief in code and made the model an adviser. The agent of decision 0023 lets the model choose each drive. On the first 20 training tasks with 3 trials each, it has an SPL of 0.548 with Claude Haiku 4.5 (decision 0027). Decision 0027 gave the model the distances in each look result, and the SPL went down to 0.498: 65 of 156 drives went to the nearest place. That record says that code must combine the likelihood and the distance. This record is that try.

## Decision

I add a second design, the rated agent, next to the first one. `search()` does not change, and the evals compare the two designs.

1. **One model call for the ratings.** `rated_search()` in `packages/agent/src/car_agent/rated.py` sends the same first message as `search()`, with a second system prompt, `RATING_PROMPT`. The model has one tool, `give_ratings(ratings)`. It gives each piece of furniture a whole number from 0 to 10: how likely the target is on it or next to it. A piece that the model leaves out gets 0. An unknown name or a number outside 0 to 10 is a tool error, so the model can correct it. The call ends after a good `give_ratings`, in the same way as an end tool of `search()`. A model error, the turn limit, the token limit, and a turn with no ratings stop the search as in `search()`, and the car does not drive.
2. **Code chooses each drive.** `next_place()` is a pure function. Among the furniture that is not checked, it chooses the piece with the largest (rating + FLOOR) / (distance + K). The distance is the straight line from the car. FLOOR is 0.5 and K is 1.0 m. A tie goes to the nearer piece.
3. **Checked furniture.** A piece is checked when a look returned it, or when the car drove to it, also when the drive failed. So the car never drives to one piece two times.
4. **The search loop is code.** The car looks at the start. Then it chooses a piece, drives to it, and looks, until a look returns a thing of the target kind. That thing is the found detection, with the stop value `found`. When no unchecked furniture is left, the stop value is `gave_up`. The result has the same form as the result of `search()`, and its transcript is the rating call.
5. **The eval option.** `--design rated` makes `--agent` add the entrant `rated agent` in place of `model agent`. The default is `--design loop`. The cost bound and the cost guard do not change: the rating call has the same limits as a search.
6. **A sweep with no model.** `scripts/sweep_rated_planner.py` reads the `--out` file of a `--design rated` run. It takes the ratings of each trial from its transcript, and it replays the search in a new house world for 30 pairs of K and FLOOR: K 0.25, 0.5, 1, 2, 4, and 8 m, and FLOOR 0, 0.25, 0.5, 1, and 2. Two more rows are references: "ratings only" (K is 10^9 m) and "distance only" (each rating is 0). The replay calls `rated_search()` with a scripted model that gives the recorded ratings, so it uses the same names and the same `next_place()` as the run. `uv run poe sweep <house file> <out file>` runs it.

Why rating divided by distance: in classic search theory, an object is in one of several boxes, box i has the probability p_i, and a look in box i costs c_i. If a look always finds the object when it is there, the order by p_i / c_i, largest first, gives the smallest expected cost (Stone 1975). The proof is a swap of two neighbours i and j in the order. With i before j, the expected cost is p_j c_i − p_i c_j more than with j before i. So i goes first when p_i / c_i > p_j / c_j. Smith (1956) gives the same swap argument for jobs on one machine. In a house, the cost of a check is the drive, and each drive changes the distances to the other pieces. So the rule is not proved best here. It is a greedy rule, and the sweep and the eval must test it. FLOOR keeps a piece with the rating 0 in the order. K keeps a very near piece from winning only because it is near, and it prevents a division by zero.

## Options that lost

- **The model chooses each drive.** This is the agent of decision 0023 and the row `model agent`. Its SPL is 0.548 on the 20 training tasks. It stays as the comparison.
- **The distances in the tool result.** Decision 0027 measured it: the SPL went down to 0.498, and the model drove to the nearest places.
- **A plan of the full route.** The best order of n places with travel costs that depend on the order is a travelling-salesman kind of problem. It is too slow to solve exactly for a house with many pieces, and the gain over the greedy rule is not measured.
- **The model rates again after each look.** It needs one model call for each look. It is a later step, if the transcripts show that a look changes the likely places, for example when a look shows a kitchen where the model did not expect one.

## What this costs

- `packages/agent/src` grows from 446 to 616 lines. `rated.py` has 127 lines, and the rating prompt has 12 lines. `search.py` now shares three helpers with `rated.py`: `make_agent`, `run_agent`, and `search_result`.
- The rated agent cannot use what a look shows, except the furniture that the look returned. If the model rates the wrong room high, the car checks that room first.
- The distance is a straight line, not the path around the walls. A piece behind a wall can look near.
- FLOOR and K are guesses. The sweep can tune them on the training tasks, and then the test houses must confirm them.

## What the tests show

- `uv run poe check` passes with 268 tests. No test calls a real model.
- `next_place()`: the rating 6 at 8 m beats the rating 1 at 1.8 m with FLOOR 0 and K 0 (0.75 against 0.56). The rating 2 at 8 m loses to the rating 1 at 1.8 m (0.25 against 0.56). A tie of 4 at 2 m and 2 at 1 m goes to the piece at 1 m.
- A scripted rated search in house 2 of the sample file rates `Bed_1` 10 and `CounterTop_1` 9. The look at the start returns `Bed_1`, so the car drives to the counter top first, and it finds the coffee machine with 2 looks and 1 model call.
- A car that sees nothing drives to each of the 10 pieces one time and gives up, also when each drive is blocked.
- A sweep replay of a scripted rated run with K 1 m and FLOOR 0.5 drives the same trail as the run in each of 3 trials, and it gives the same SPL.

## How I explain it

The model knows where people keep things, and code knows the distances. So the model rates each place one time, and code chooses the next drive by "how likely, divided by how far". This order is best when each check costs the same no matter where the car is. In a house the car moves, so the rule is only a good guess, and the eval tells if it is better than the model alone.

## Sources

- The ratio rule for search with a cost for each box: L. D. Stone, "Theory of Optimal Search", Academic Press, 1975.
- The same swap argument for jobs on one machine: W. E. Smith, "Various optimizers for single-stage production", Naval Research Logistics Quarterly 3, 1956.
- The SPL of 0.548 and 0.498: decision 0027 and the dev log entry "An agent change that made the path longer".

## What the eval shows

Both designs ran with Claude Haiku 4.5, 3 trials for each task. The training tasks are the 20 of decision 0027. The validation tasks are the 30 of the first eval in `docs/devlog.md`.

| | Training: model chooses | Training: rated | Validation: model chooses | Validation: rated |
| --- | --- | --- | --- | --- |
| Success | 60 of 60 | 60 of 60 | 90 of 90 | 90 of 90 |
| SPL | 0.548 | 0.538 | 0.505 | 0.514 |
| Mean path | 13.6 m | 14.6 m | 20.6 m | 13.7 m |
| Longest path | 67.6 m | 95.2 m | 329.6 m | 114.3 m |
| Model calls for each trial | 6.07 | 1.0 | 7.0 | 1.0 |
| Cost for each trial | US$0.0141 | US$0.0034 | US$0.0171 | US$0.0036 |

- The SPL is the same within the noise. Task by task, the rated agent minus the first design is −0.010 on the training tasks (95% bootstrap interval −0.056 to +0.037) and +0.009 on the validation tasks (−0.041 to +0.057).
- The rated agent costs about a quarter: US$0.2039 for the 60 training trials and US$0.3250 for the 90 validation trials.
- The sweep on the training ratings gave an SPL from 0.520 to 0.563 over the 30 pairs. "Ratings only" was the best there, with 0.563. On the validation ratings it was 0.481, below K 1 m with 0.514. So the best pair on 20 tasks did not hold on 30 other tasks, and I keep K 1 m and FLOOR 0.5. "Distance only" gave 0.337 and 0.381.
- The rule rating ÷ (distance + K) adds little over the ratings alone on these tasks. Most of the gain over the baselines comes from the ratings: the common sense of the model.

So I keep both designs. The rated agent gives the same SPL for a quarter of the cost and with one model call. The first design stays, because it can use what a look shows, and the later task kinds need that: memory, recovery, and a moving target. The next eval condition, "rooms only" of decision 0021, will show if the two designs differ when the furniture list is gone.
