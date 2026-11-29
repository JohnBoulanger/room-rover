# 0032 Check a detection and try a drive again

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

Decision 0031 measured the two agent designs with failures on. Neither design recovers. The loop design found 27 of 40 and made 9 false finds after 10 phantoms. The rated design found 31 of 40 and made 5 false finds after 6 phantoms. The loop design tried a blocked drive again 0 of 14 times. How do the two designs recover from a phantom, a miss, a blocked drive, and a timeout?

## Decision

1. **A report needs two looks.** A detection is confirmed when two different looks returned it, with the same kind and the same position. The house world draws a phantom again for each look, at a random piece of furniture of that look (decision 0031, point 1). So two looks seldom return the same phantom.
2. **The loop design: the rule is in the tool.** `report_found` counts the looks that returned each thing. For a thing that one look returned, it gives the tool error "Only one look returned {name}. A look can show a thing that is not there. Look again, and report it only when a second look also returns it." The system prompt no longer says "call report_found with its name at once". It says that a look can miss a thing or show a thing that is not there, and that the model must look again before it reports. The `report_found` description says the same.
3. **The rated design: up to three looks in one place.** When a look returns a thing of the target kind, the car looks again from the same place. It makes up to 3 looks there in total. It reports a thing as soon as two of these looks returned it. If no thing gets two looks, the things count as not there, and the search goes on. The third look gives a real target a second chance after a miss.
4. **One more try after a failed drive.** In the loop design, the text for `BLOCKED` is now "The car could not reach {place}. Something blocks the way, and it can be gone on a second try." The prompt says that the model can try a failed drive one more time, and that it goes on to the next place when the drive fails again. In the rated design, after `BLOCKED` or `TIMED_OUT`, the code drives to the same goal one more time. If that drive fails too, the place counts as checked. The car looks from where it stopped, as before, and the search goes on.
5. **`car_agent` does not know the failure settings.** The rules use only what the port `Car` returns: the drive status and the looks. `LOOKS_TO_REPORT` (2) is in `packages/agent/src/car_agent/tools.py`. `DRIVE_TRIES` (2) and `LOOKS_IN_ONE_PLACE` (3) are in `packages/agent/src/car_agent/rated.py`.

## Options that lost

- **A separate `inspect` tool.** Decision 0016 plans `inspect`, a slower second check of one candidate. A second call of the existing `look_around` does the same check in the simulator, and the model learns no new tool. A real detector can need a closer check later. Then a new decision can add `inspect`.
- **A rule in the prompt only, for the loop design.** The model can forget a rule in the prompt. It cannot forget a rule in the tool, because the tool refuses the report. The prompt also gives the rule, so that the model does not use a model call on a refused report.
- **A retry with no limit.** The house world blocks a drive to a goal only one time in a row (decision 0031, point 1). A real block can be permanent. `HouseWorld.go_to` also returns `BLOCKED` when no path goes to the goal. With no limit, the code drives to such a goal again and again.
- **A report after one look.** This is the old rule. With it, decision 0031 measured 9 false finds for the loop design after 10 phantoms, and 5 false finds for the rated design after 6 phantoms.

## What this costs

- One more look for each search that finds its target, also with no failures. A look is one full turn of the car: 2π / 1.0 rad/s, about 6.3 s of simulated time (`DEFAULT_TURN_RATE_RADPS` in `packages/sim/src/car_sim/house_world.py`).
- For the loop design, about one more model call for each search, also with no failures, because the second look is one more turn of the loop. In the scripted search of `docs/learn/search-agent.html`, the model calls go from 5 to 6. Each request holds all messages so far, so this last call is the most expensive call of the search.
- The rated design makes its extra looks in code, with no model call.
- A failed drive costs up to one more drive.
- A real target can count as not there. After one look returned it, the next two looks both miss it with the probability 0.2 × 0.2 = 0.04 at P_MISS 0.2.
- `packages/agent/src` grows from 707 to 736 lines.

## What the tests show

- `uv run poe check` passes with 323 tests. No test calls a real model.
- The loop design: `report_found` refuses a coffee machine that one look returned, with the error text of point 2. After a second look, it accepts the same name.
- The rated design: a target that two looks returned is reported after 2 looks. A target that the second look missed and the third look returned is reported after 3 looks. A phantom that the second and the third look do not return is not reported, and the car drives on to the next piece and finds the real target.
- The rated design drives to the same goal again after one `BLOCKED`. With a house world that blocks each first drive, it finds the coffee machine with 2 drives to the counter top. With a car that always returns `BLOCKED` or `TIMED_OUT`, it drives to each of the 10 pieces two times and then gives up.
- The loop design gives the new `BLOCKED` text in the drive result.
- These existing expectations changed:
  - The scripted loop searches now look two times before `report_found`. In `packages/agent/tests/test_search.py`, the first search test has 4 model calls, 4000 input tokens, and 400 output tokens, not 3, 3000, and 300. The message test has 10 messages, not 8. The test of a late tool call has 4 requests and 2 looks, not 3 and 1. In `packages/evals/tests/test_model_agent.py`, a scripted search costs 4 model calls, not 3, and the mean cost is US$0.0006, not US$0.00045.
  - The first rated search test makes 3 looks, not 2, because it looks again at the counter top.
  - The rated test with a `BLOCKED` car drives to each piece two times, not one time. A `TIMED_OUT` case is new.
  - `scripts/fill_search_agent_page.py` adds a second look, and the trace on `docs/learn/search-agent.html` has 6 model calls, not 5.

A scripted measurement of the rated design, without a model: the script gives all ratings as 0, so the code chooses each drive by the distance only. It ran on the 9 tasks of `packages/sim/tests/data/procthor_sample.jsonl` (3 tasks for each house, the seed 1), with `run_tasks` and failures on, 20 trials for each task. Before is commit 2bcc922, and after is this change.

| Condition | Code | Success | False find | Not found | SPL | Mean looks | Mean path |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Furniture | Before | 77 of 180 | 81 of 180 | 22 of 180 | 0.167 | 8.77 | 40.1 m |
| Furniture | After | 138 of 180 | 2 of 180 | 40 of 180 | 0.204 | 16.57 | 80.6 m |
| Rooms only | Before | 82 of 180 | 79 of 180 | 19 of 180 | 0.140 | 8.57 | 26.5 m |
| Rooms only | After | 148 of 180 | 1 of 180 | 31 of 180 | 0.221 | 13.36 | 41.1 m |

- Before, a phantom ended the search with a false find. After, the search goes on, so it drives further and meets more failures. The phantoms met go from 86 to 149 in the furniture condition.
- 3 false finds remain in 360 trials. In each one, two looks from one place returned the same thing of the target kind, and the grader calls it a false find.
- With failures off, the same script gives 9 of 9 successes before and after, with the same path (81.0 m and 33.4 m) and the same SPL (0.271 and 0.270). Each search makes exactly 1 more look.
- The loop design needs a model, so this measurement does not include it.

## How I explain it

A detector can be wrong. So the car does what a person does: it looks a second time before it says "found". A blocked door can be a person who walks past. So the car tries the drive once more, and after a second failure it goes on. Code enforces both rules, so the model cannot forget them.

## Sources

- The plan for recovery and the `inspect` tool: decision 0016.
- The two designs: decisions 0023 and 0028.
- The four failures, their rates, and the first measurement: decision 0031.

## What the eval shows

Both designs ran again with `--faults` on the first 20 training tasks, 2 trials each, Claude Haiku 4.5, at commit e8eb241. The runs before this change are the end of decision 0031.

| | Loop before | Loop after | Rated before | Rated after |
| --- | --- | --- | --- | --- |
| Found | 27 of 40 | 37 of 40 | 31 of 40 | 36 of 40 |
| pass^2 | 45.0% | 85.0% | 60.0% | 85.0% |
| False finds | 9 | 1 | 5 | 0 |
| SPL | 0.349 | 0.404 | 0.384 | 0.467 |
| Model calls for each trial | 9.2 | 13.8 | 1.0 | 1.0 |
| Cost for each trial | US$0.0231 | US$0.0345 | US$0.0034 | US$0.0035 |

- Task by task, the found rate of the loop design rose by 0.250 (95% bootstrap interval +0.100 to +0.425), and its SPL by 0.055 (−0.023 to +0.129). The found rate of the rated design rose by 0.125 (0.000 to +0.250), and its SPL by 0.083 (0.000 to +0.175).
- The loop design now tried a blocked drive again 9 of 14 times. Before, it did 0 of 14 times.
- With failures off, 1 trial on the same 20 tasks: the loop design found 20 of 20 with an SPL of 0.483, against 0.508 before (−0.025, interval −0.087 to +0.031). The rated design found 20 of 20 with 0.538, against 0.551 (−0.013, interval −0.047 to +0.017). So I see no loss with failures off. The loop design costs US$0.0229 for each trial with failures off, against US$0.0200 before.
- The four runs cost US$2.05: US$1.3792 and US$0.1414 with failures, US$0.4571 and US$0.0719 without.
