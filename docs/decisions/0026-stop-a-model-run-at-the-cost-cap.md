# 0026 A model run stops before the task that can pass the cost cap

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

How does the eval command keep a model run below `--max-cost`, and still let me run 30 tasks with 3 trials for US$10?

## Decision

Until now, the command refused a model run when its worst case was above `--max-cost`. The worst case was the tasks, times the trials, times the token limit of 400,000, times the output price. For Claude Haiku 4.5 at US$5 for each million output tokens, that is US$2 for each trial. So 30 tasks with 3 trials had a worst case of US$180, and the command refused them. One real trial with Claude Haiku 4.5 on 28 November 2026 measured US$0.0152: 6 model calls, 13,072 input tokens, and 418 output tokens.

1. The cost bound of one task is the trials, times 400,000 tokens, times the output price. With 3 trials of Claude Haiku 4.5 it is US$6.00.
2. After each task, the command adds the measured cost of the model trials so far to the bound of one task. If the sum is above `--max-cost`, the run stops before the next task. So the next task can start only when its worst case fits below the cap.
3. If the bound of one task alone is above `--max-cost`, the command stops with an error before the first model call, as before.
4. `run_tasks` has the argument `stop_before`. It is a function that gets the trials so far after each task and returns True to stop before the next task. The default never stops. `run_tasks` returns the trials that ran.
5. The line before the run states the bound of one task and the rule: `Cost bound of one task: 3 trials x 400000 tokens at the output price of US$5.0 for each million tokens = US$6.00. The run stops before a task when the measured cost plus this bound is above --max-cost US$10.00.`
6. After each task, the command writes a progress line to stderr, for example `task 3 of 30 done, measured model cost so far US$0.0456`. So I can watch a long run.
7. After the table, the command writes the measured cost, for example `Measured model cost: US$0.0456.`. If the run stopped early, it also writes a stop line, for example `Stopped before task 4 of 30: the measured cost US$4.0123 plus the bound of one task US$6.00 is above --max-cost US$10.00.`. The line above the table counts only the tasks that ran.
8. A run with only the baselines has no cost lines and no progress lines.

## Options that lost

- **The old refusal by the worst case of the full run.** It is simple and it never starts a run that can pass the cap. But it refused 90 trials at a worst case of US$180, although one trial measured US$0.0152. The worst case of one trial is about 130 times the measured trial, so the old rule blocked each useful run with a real model.
- **A lower token limit in `packages/agent`.** A limit of 40,000 tokens would make the worst case of 90 trials US$18. But the limit is part of the agent: a search that needs more tokens would stop with a failure. The eval must measure the agent as it is, so a cost rule of the eval must not change it.
- **A guard inside each search.** The search could stop when the cost so far reaches the cap. But a search cannot stop cleanly in the middle of a model call, and a search that stops in the middle is not a trial. It would count as a failure of the agent, and the cause would be the budget.

## What this costs

- A run can stop before the last task. Then the table has fewer tasks than I asked for. The stop line says this, so I cannot miss it.
- A run that stops early leaves some of the cap unused. With 3 trials of Claude Haiku 4.5 and `--max-cost` 10, the run stops when the measured cost is above US$4.00, and up to US$6.00 of the cap stays unused.
- The rule is only as safe as the bound of one task. Decision 0023 says that a search can go above the token limit by one model call, because Strands checks the limit before a turn. So the measured cost can pass `--max-cost` by the cost of that one call in each trial of the last task. The bound counts each token at the output price. That is the highest price of each model in `car_evals/cost.py`, so the bound is never below the cost of 400,000 tokens.
- With the measured trial, 90 trials cost about 90 x US$0.0152 = US$1.37. This is an estimate from one trial, not a measurement of the run.

## What the tests show

- A scripted run of 3 tasks with Claude Haiku 4.5 prices and `--max-cost` 2.002 stops after 2 tasks. The bound of one task is US$2.00, and each scripted trial costs US$0.0015. The table counts 2 tasks, and the last line is the stop line.
- The same run with `--max-cost` 2.01 runs all 3 tasks. It writes `Measured model cost: US$0.0045.` and no stop line.
- A run where the bound of one task is above `--max-cost` is an error, and the scripted model gets no call.
- The command writes one progress line for each task to stderr, and none to stdout.
- `run_tasks` with a `stop_before` that is True after two tasks returns the trials of those two tasks only.
- `uv run poe check` passes with 251 tests.

## How I explain it

Before each task, I ask one question: if this task uses the most tokens that the agent can use, does the total stay below my cap? If yes, the task runs. If no, the run stops. So I pay for the real cost of each trial, and I keep the worst case of only one task in reserve.

## Sources

- The token limit of 400,000: `MAX_TOTAL_TOKENS` in `packages/agent/src/car_agent/search.py`.
- The price of Claude Haiku 4.5: decision 0017.
- The search that can go above the token limit by one model call: decision 0023.
- The trial of US$0.0152 with Claude Haiku 4.5, 28 November 2026: measured by me on that day. An earlier trial with Claude Haiku 4.5 on 23 November 2026 cost US$0.0074: the entry of that date in `docs/devlog.md`.
