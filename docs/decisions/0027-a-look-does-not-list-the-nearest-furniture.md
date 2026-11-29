# 0027 A look does not list the nearest furniture that no look has returned

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

Does the search agent drive a shorter path when each look result lists the nearest furniture that no look has returned yet, with distances?

In the first eval with a real model on 28 November 2026, Claude Haiku 4.5 found the target in 90 of 90 trials, with an SPL of 0.505. 13 of the 90 trials went back into a room that they had left, and these 13 trials hold 75% of the extra path. The worst trial searched by kind of furniture across the whole house. It drove 329.6 m, and 24.8 m was enough. It left Bathroom_3 at the sink, and the target was at the toilet, 4.8 m away. The first message gives the position of each piece of furniture, but the model did not compute the distances. So I tried to give it the distances.

## Decision

No. The look result stays as it was: the names of the things that the car sees, and nothing more. I built the list, measured it with a real model, and removed it, because it made the path longer.

The change that I tried, in commit 32cef5e:

1. A piece of furniture was checked when a look returned it.
2. Each look result ended with one more sentence: the 8 nearest pieces of furniture that were not checked, each with its straight-line distance from the car. For example: `Nearest furniture that no look has returned yet: GarbageCan_5 2.4 m, Toilet_3 4.8 m, Bed_3 6.1 m.`
3. The prompt said: "After each look, the result lists the nearest furniture that no look has returned yet, with distances. When two places are about equally likely, go to the nearer one."

The measurement, on the first 20 tasks of the ProcTHOR-10K training houses (`--houses 200 --tasks-per-house 3 --seed 1 --max-tasks 20`), with 3 trials for each task and Claude Haiku 4.5:

| | Before | With the list |
| --- | --- | --- |
| Success | 60 of 60 | 60 of 60 |
| SPL | 0.548 | 0.498 |
| Mean path | 13.6 m | 16.3 m |
| Mean looks | 2.98 | 3.58 |
| Mean model calls | 6.07 | 7.20 |
| Mean input tokens | 12,175 | 16,887 |
| Cost for each trial | US$0.0141 | US$0.0187 |
| Tasks with the same path in all 3 trials | 11 of 20 | 7 of 20 |

Task by task, the SPL with the list was lower on 11 tasks, higher on 3, and the same on 6. The mean change was −0.049. A bootstrap over the 20 tasks, with 10,000 samples, gives a 95% interval of −0.079 to −0.022, so the drop is not only noise.

Why it was worse: the model followed the list. 65 of its 156 drives went to the first place on the list, the nearest one. In the second trial of the task "find the statue", it drove first to Bed_2, the first place on the list at 1.8 m, and then to 9 more places: 51.9 m in total. Without the list, the same trial took 16.7 m: the model went to the sofa and the dining table of the living room, and the statue was on the dining table. The list made the agent more like the baseline "nearest room first", which has an SPL of 0.297 on these tasks. The numbers pulled the model away from its common sense.

## Options that lost

- **Keep the list.** It made the SPL lower and each trial 33% more expensive.
- **A prompt rule "search room by room".** It is a rule, not information, and the most likely place can be in another room. I did not measure it.
- **The path distance through a new port method.** A path around the walls is a better number than a straight line. But I think that any list of distances would pull the model toward the near places in the same way. That is an inference from the measurement above, not a measurement.
- **The full belief of decision 0016, with a probability for each place.** It stays the plan for stage 3. This result says that code must combine the likelihood and the distance, and not give the model the distance alone.

## What this costs

- The worst trials stay: one trial in the first eval drove 329.6 m.
- Two real runs measured this change: US$0.85 before and US$1.12 with the list.
- The measurement has only 20 tasks. A smaller effect than −0.049 in either direction would need more tasks to see.

## What the tests show

- With the list, `uv run poe check` passed with 254 tests. The tests showed the list text and the order of the places.
- After the revert, the code of `packages/agent` is the code of commit 3e8eff8 again, and `uv run poe check` passes.

## How I explain it

I gave the model the distances, and it used them too much. It drove to the nearest places and not to the likely places. A number in the tool result is a strong hint, and the model took it as an order. So the distance alone is the wrong help: the next try must weigh the distance against the likelihood in code.

## Sources

- The first eval with a real model, 28 November 2026: the top entries of `docs/devlog.md`.
- The two runs of this measurement, 28 November 2026: the dev log entry "An agent change that made the path longer".
- The code that I tried: commit 32cef5e. The revert: the commit after this record.
