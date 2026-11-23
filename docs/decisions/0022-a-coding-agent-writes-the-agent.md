# 0022 A coding agent writes the agent, and my assignment answers do not steer it

Status: accepted. Date: 2026-11-23. Area: agent.

Note of 23 November 2026: decision 0023 removed the loop study of point 4 and the assignment file of point 3.

## Question

Who writes the code of the agent, and do my answers in a learning assignment decide its design?

## Decision

1. A coding agent writes all of `packages/agent`: the loop study of decision 0013, the agent on Strands Agents, the system prompt, and the tool descriptions. These were parts 1 to 3 of the list in decision 0015.
2. The coding agent chooses the design that it judges best for the Strands agent. It does not take my assignment answers as requirements.
3. An assignment, such as `docs/learn/agent-loop-assignment.md`, is for my learning only. The review tells me if an answer is correct and why.
4. The order of decision 0013 stays: the loop with no framework first, then Strands.
5. The other rules of decision 0015 stay. `packages/agent` stays small and plain, so that I can read all of it. I read the transcripts of failed searches and label the type of each failure.

I said this on 23 November 2026, after Part 1 of the assignment: "my answers to these questions DO NOT dictate how the agent will be written at all."

## Options that lost

- **My assignment answers are the design.** They are the answers of a learner. In Part 1, my first end tool returned "success" or "false find" to the model. That is the verdict of the grader, and a model that gets it can report again until it gets a success.
- **I write the loop study, the system prompt, and the tool descriptions, as decision 0015 said.** I chose against it on 23 November 2026. Decision 0007 and decision 0020 show the same choice two times before: a coding agent writes, and I learn from a page or an assignment.

## What this costs

- Decision 0015 gave a reason for my own code: interviews ask a candidate to write and change code. With this record I write no code of the agent. The assignments and the learning pages are now the only places where I practise that.
- I must still be able to explain each line of `packages/agent`. Each part of it needs a learning page or an assignment before I can claim that.

## How I explain it

I direct the coding agent and I check that I understand what it built. My exercises are separate from the product, so a wrong answer of mine cannot become a defect in the agent.
