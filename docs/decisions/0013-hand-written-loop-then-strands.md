# 0013 A hand-written agent loop first, then Strands Agents

Status: accepted. Date: 2026-11-21. Area: agent.

## Question

Which software runs the agent loop? The agent loop is the code that sends the task to the model, runs the tool that the model picks, and sends the result back, until the model reports.

## Decision

Two steps. Neither is built yet.

1. I write a minimal loop of about 100 lines with no framework. It is a study. It calls the model, runs one tool in the house world, and repeats. Note of 23 November 2026: a coding agent writes this loop, by decision 0022. Second note of 23 November 2026: the loop study is not built. Decision 0023 removed it, and it uses the built-in `limits` of Strands in place of a hook for the step limit.
2. The real agent runs on Strands Agents, with Claude on Amazon Bedrock.

Decision 0006 named Strands Agents but did not compare it with other options. This record does.

## Options that lost

- **Strands Agents from the start, with no study.** It is faster. But the harness is the part that I must understand best, and a framework hides the loop. After the study I can say what the framework adds.
- **Only a hand-written loop.** I would own every line. But I would also build the tracing, the history management, and the test tools myself, and I would lose the AWS evidence on my resume.
- **LangGraph.** The guides that I found describe it as the choice for long workflows that must survive a crash. It adds graph concepts that a search of one home does not need.
- **Claude Agent SDK.** It is the Claude Code harness as a library, with file and shell tools built in. It is made for coding agents.
- **Pydantic AI.** Its strength is typed and validated output. It has no direct link to my AWS practice.

## What Strands gives, from its documentation

Read on 21 November 2026.

- Version 1.65.0 of `strands-agents` is from 13 November 2026. It needs Python 3.10 or later. This repository uses Python 3.12.
- The default model provider is Amazon Bedrock. The Anthropic API is also built in.
- Hooks run before and after each tool call. A hook can cancel a tool call or ask for a retry. The step limit and the cost limit of decision 0016 use this.
- Conversation managers keep the history inside the context of the model: a sliding window or a summary of old messages.
- It writes OpenTelemetry traces, and it reports tokens, latency, and the success rate of each tool. It has no cost metric, so the eval harness computes cost from tokens.
- A custom model class is possible. I expect that a scripted model can then give repeatable tests with no network. The documentation does not say this, so a test must show it.
- Strands Evals 1.11.0 has graders for the order of tool calls and for tool selection, and it can inject tool failures.

## What this costs

- Two loops exist for a time. The study is not production code and must not grow.
- Strands releases often: the change log shows versions 1.35 to 1.65 in 2026. I pin the version and update on purpose.
- The comparison with other frameworks rests on blog posts, some from vendors. I did not build the same agent on two frameworks.

## How I explain it

I build the loop by hand first, so that I know what a framework does inside. Then I move to Strands for the parts that are work but not insight: traces, history, hooks, and the link to Bedrock.

## Sources

- Strands Agents on PyPI: <https://pypi.org/project/strands-agents/>
- Strands change log and documentation: <https://strandsagents.com/changelog/> and <https://strandsagents.com/docs/>
- Strands Evals on PyPI: <https://pypi.org/project/strands-agents-evals/>
- Framework comparisons: <https://builder.aws.com/content/3AzsgG6TreTO3uLRqpWNxfEyUhe/picking-an-ai-agent-framework-in-2026> and <https://langfuse.com/blog/2025-03-19-ai-agent-comparison.md>
