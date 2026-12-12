# 0011 Poteto mode in every session

Status: superseded. Date: 2026-11-21. Area: tooling.

Removed on 12 December 2026, by the owner: the session start hook, its test, and the pstack plugin setting are gone. The rules for the coding agent now live only in `CLAUDE.md`. The skill text was outside the repository, and the plugin was not installed in the cloud container, so the agent worked by different rules on the PC and in the cloud. Option that lost: keep the hook and install the plugin in the cloud environment.

Revised on 21 November 2026, later the same day: the hook offered poteto mode and did not require it. In one session the coding agent skipped several playbook steps and proposed a check to force them. I declined. My words: "only use skills or tools when you think you need them". The hook text said that the skill and its playbooks were available, and the agent read them when they helped the task. The numbers under "The result" are from the first version of the hook text.

Revised on 23 November 2026: I turned poteto mode on again for every task. My words: "i thought the session start hook was to launch a session with poteto mode enabled, thats it". The hook text again tells the agent to read the skill and to follow it for every task. The test `tests/test_claude_session_start.py` runs the hook and checks this text.

## Question

How do I make each new Claude Code session in this repository start in poteto mode, without a command that I must type?

## Decision

A SessionStart hook in `.claude/settings.json` runs `scripts/claude_session_start.py` when a session starts. The script prints an instruction that names two files of the pstack plugin. Claude Code adds the instruction to the context of the model. The model then reads the two files before it starts a task.

Poteto mode is a skill in the pstack plugin. A skill is a file of instructions that the coding agent loads for one kind of work. Poteto mode tells the agent to restate the goal, to follow a playbook for the type of task, and to prove the result.

## Options that lost

- **Type `/pstack:poteto-mode` in each session.** I can forget the command, and nothing reports it.
- **Let the model start the skill.** The skill file has the line `disable-model-invocation: true`. With that line, only a typed command can start the skill.
- **Print the full text of the skill from the hook.** The skill file has 11,500 characters. Claude Code keeps at most 10,000 characters of hook output. Above that limit, the model gets only a preview of 2,000 characters.
- **Write the instruction in CLAUDE.md with a fixed path.** The path contains the plugin version, which is `0.15.46` today. The line becomes wrong when the plugin updates.

## How it works

1. Claude Code runs the hook command on each session start. That includes a new session, a resumed session, `/clear`, and a compaction of the context.
2. The script reads `~/.claude/plugins/installed_plugins.json` and finds the folder where pstack is installed for this repository.
3. The script prints the paths of two files: `docs/harness/claude-code.md`, which maps the Cursor names in pstack to Claude Code tools, and `skills/poteto-mode/SKILL.md`.
4. If the plugin or one of the two files is missing, the script exits with code 2. Claude Code then shows the error message to me, and the session continues without poteto mode.

## The result

- On 21 November 2026, the hook command ran in 0.18 seconds on my Windows PC, measured with `time`.
- The hook output has 675 characters, measured with `wc -m`.
- With an empty home folder, the script printed the error message and exited with code 2.
- One new session, started with `claude -p` and a one-word prompt, ran the hook. The model read both files before it replied. The session reported a cost of US$0.34 on the model `claude-fable-5-2`. This is one run, so it does not prove that every session obeys.

## What this costs

- The hook does not force the model. It supplies an instruction, and the model decides to read the two files. Decision 0008 explains the difference between a check and a written rule.
- Each session reads 17,588 characters before the first task: 11,500 for the skill and 6,088 for the adapter.
- The rules in the CLAUDE.md files rank above the skill. The hook output says so, because poteto mode lets the agent do external actions without a question.

## How I explain it

A hook is a command that Claude Code runs at a fixed event. This hook runs at the start of a session and tells the agent which instructions to read first. I do not type the command.

## Sources

- Claude Code hooks reference: <https://code.claude.com/docs/en/hooks>, for the SessionStart event, the limit of 10,000 characters, and exit code 2.
- The pstack plugin: <https://github.com/cursor/plugins/tree/main/pstack>.
