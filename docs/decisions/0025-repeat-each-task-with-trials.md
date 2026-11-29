# 0025 The eval runner repeats each task with trials

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

How does the eval runner run each task 3 to 5 times, and how does it report pass^k?

## Decision

Decision 0017 asks for 3 to 5 trials for each task and the metric pass^k. Until now the runner ran each task one time.

1. The command has the option `--trials N`. The default is 1. A value below 1 is an error.
2. For each searcher, the runner makes one random number generator from the seed of the task. Each repeat gets the same generator, in order, and a new house world. So repeat 0 is the trial of the runner before this change. The repeats of the random baseline take the next numbers from the same generator.
3. Each trial has the field `repeat`, the index of that trial for its task and its searcher. The index starts at 0. The file from `--out` writes it with each trial.
4. The table has the column `pass^k` after `success`. For one searcher, the runner groups the trials by task. pass^k is the share of the tasks where each trial is a success. Here k is the number of trials.
5. The cost bound before a model run multiplies by the number of trials, and its line names it: `Cost bound: 2 tasks x 3 trials x 400000 tokens ...`.

## Options that lost

- **A new seed for each repeat.** Each repeat would be independent of the other repeats. But repeat 0 would change, and so would the published baseline numbers: the SPL of 0.311, 0.333, and 1.000 on the 9 sample tasks, the run of 597 tasks in the dev log, and the replay on `docs/learn/house-world.html`.
- **Run the two baselines with no random numbers only one time.** Nearest room first and the perfect searcher give the same trial each time, so this would save runs. But it is a special case in the runner, and the table would show different trial counts for different searchers.
- **The pass^k estimator of tau-bench for k below the number of trials.** tau-bench runs n trials and estimates pass^k for each k from 1 to n. I report pass^k only for k equal to the number of trials, so a count is sufficient.

## What this costs

- A run with 3 trials takes more time. On the 9 sample tasks, the command took 4.2 s with 1 trial and 8.7 s with 3 trials, on this PC.
- A model run with 3 trials costs 3 times more, and the cost bound shows this before the first model call.
- The three repeats of the random baseline are not independent of each other. They take one stream of numbers. I think that this is not a problem, because the stream gives different room orders: on the sample, the repeats drove different paths in 6 of 9 tasks.
- With all trials a success, pass^k equals the success rate, and it tells nothing new. It tells something new only when a searcher fails some trials of a task.

## What the tests show

- `run_task` with 3 trials gives 3 trials for each searcher with the repeats 0, 1, and 2. The first trial of each searcher is equal to the trial of a run with 1 trial.
- A searcher that records its random numbers gets a different number in each repeat, and the first number is the first number of the generator of the task.
- A searcher with the outcomes success, success, and false find on one task, and three successes on a second task, has a pass^k of 0.5 and a success rate of 5/6.
- `--trials 2` doubles the trial count in the table and the cost bound. `--trials 0` is an error. Each trial in the file from `--out` has `repeat`.
- `uv run poe check` passes with 246 tests.

## How I explain it

A model can find the dog on Monday and miss it on Tuesday. So each task runs 3 times. pass^k asks: on how many tasks did the searcher succeed each time? That is the reliability that a user of the car sees.

## Sources

- pass^k: "tau-bench", Yao and others, 2024: <https://arxiv.org/abs/2406.12045>. The paper also gives the estimator for k below n.
- The 3 to 5 trials and the metric: decision 0017.
- The run with 3 trials on the sample file, 28 November 2026: the entry of that date in `docs/devlog.md`.
