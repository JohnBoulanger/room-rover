# 0015 I write the parts where the behaviour of the agent lives

Status: accepted. Date: 2026-11-21. Area: agent.

Note of 22 November 2026: for stage 1, a coding agent wrote the task type and the grader, on my instruction. Decision 0020 records them. Parts 1 to 3 of the list below stay with me.

Note of 23 November 2026: decision 0022 gives parts 1 to 3 of the list to a coding agent.

## Question

Which code do I write myself, and which code do coding agents write?

## Decision

I write the small parts that decide how the agent behaves and how it is judged:

1. The hand-written loop study of decision 0013.
2. The system prompt.
3. The tool descriptions that the model reads.
4. The eval task definitions.
5. The grader functions.

I also read the transcripts of failed searches and label the type of each failure.

Coding agents write all other code: the simulators, the adapters, the replay viewer, and the tooling. I review that code at a high level. The agent package, `packages/agent`, stays small and plain, so that I can read all of it.

## Options that lost

- **I write no code, as the first project rules said.** Interviews for software and agent roles ask a candidate to write and change code. The five parts above are the ones that an interviewer asks about, and they are small.
- **I write all the code.** The simulators and the tooling are most of the lines, and they teach little about agents. They would take the time that the agent needs.

## What this costs

- The work is slower in the five parts, because I write them and a coding agent only reviews them.
- My code must pass the same checks as all other code: `uv run poe check`.

## How I explain it

I write the prompt, the tools, and the graders, because those are the decisions. I direct coding agents for the rest, and I must be able to read what they write.
