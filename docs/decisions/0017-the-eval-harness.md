# 0017 The eval harness

Status: accepted. Date: 2026-11-21. Area: agent.

## Question

How do I measure whether the agent is good, and whether a change made it better?

## Decision

This is the design to build. Nothing of it is built yet.

- **Task.** One task is a house, a start position, a target, a task kind, and a seed. A seed is a number that makes a run repeatable.
- **Split.** I tune the agent on the training houses of ProcTHOR-10K. I report numbers only from the test houses.
- **Trials.** Each task runs 3 to 5 times for each agent version, because the output of a model changes from run to run.
- **Graders.** Code checks the outcome: the agent reported the correct object at the correct place. A wrong "found it" is a false find.
- **Baselines with no model.** Random room order, nearest room first, and a perfect searcher that reads the answer from the simulator. The perfect searcher gives the upper limit.
- **Ablations.** The evals run again with one part turned off: belief, memory, the larger model, low perception noise, or the injected failures.
- **Traces.** Each trial stores its full transcript. The 2D replay shows it.

The metrics:

| Metric | Meaning |
| --- | --- |
| Success rate | The share of trials with the correct object at the correct place. |
| SPL | Success weighted by path length. For one trial it is 0 on a failure. On a success it is the shortest path length divided by the longer of the shortest path and the path that the agent drove. |
| pass^k | The chance that all k trials of a task succeed. It measures reliability. |
| False-find rate | The share of trials where the agent said "found" and was wrong. |
| Cost | US dollars for each task, computed from the tokens. |
| Latency | Time in model calls and simulated drive time, for each task. |

The cap for model calls is US$50 for each month. The eval runner prints a cost estimate before a run and stops at a hard limit. I approve each single run that can cost more than US$10. My estimate for one full run on Claude Sonnet 5.5 is about US$90, which is above the cap. So the larger model runs on a sample of the tasks, unless I raise the cap for one month. The estimate is not a measurement: it assumes 600 searches at 60,000 input tokens each.

## Options that lost

- **One run for each task.** The tau-bench paper measured an agent that passed 61% of retail tasks in one trial but passed below 25% when all 8 trials had to succeed. One run hides this.
- **A model as the grader of the search outcome.** The simulator knows where the object is, so code can check the outcome exactly, at no cost. A model grader is for answers in free text only, such as the answers from memory.
- **Success rate as the only metric.** A searcher that drives through all rooms always succeeds. SPL and cost show what the success took.
- **Grade the path that the agent took.** The guide from Anthropic says that it is often better to grade what the agent produced. A different route that finds the object is not a failure.
- **A published benchmark in the Habitat simulator.** Decision 0012 gives the reasons.

## What this costs

- Each change to the agent needs a new eval run, and runs with a model cost money.
- My numbers do not stand next to published numbers, because the tasks are my own. I say this where I report the numbers.
- A result where the model does not beat the nearest-first baseline is possible. I report it as it is.

## How I explain it

A success rate means nothing alone. I compare the agent with simple programs that have no model, I run each task several times, and I turn off one part at a time to see what that part is worth.

## Sources

- "Demystifying evals for AI agents", Anthropic, 9 January 2026: <https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents>
- SPL: "On Evaluation of Embodied Navigation Agents", Anderson and others, 2018: <https://arxiv.org/abs/1807.06757>
- pass^k: "tau-bench", Yao and others, 2024: <https://arxiv.org/abs/2406.12045>
- Model prices used for the cost estimate, checked on 21 November 2026 from Anthropic's price list: Claude Haiku 5.5 at US$0.10 input and US$0.50 output for each million tokens, Claude Sonnet 5.5 at US$2 and US$10. Claude Haiku 4.5 at US$1 and US$5, checked on 23 November 2026 from the same list. It was added for a first run with a real model, because on that day the account quota for Claude Haiku 5.5 on Amazon Bedrock was 0 tokens for each minute. Amazon Bedrock has its own prices: <https://aws.amazon.com/bedrock/pricing/>
