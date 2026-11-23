# 0024 The eval command shows each message of a search while it runs

Status: accepted. Date: 2026-11-23. Area: agent.

## Question

How do I see what the model decides while a search runs: its text, each tool call with its input, and each tool result?

## Decision

On 23 November 2026 a real model ran the agent for the first time, and the terminal showed only the results table. I asked: "it worked but I dont see model output of its decisions etc... can we turn on the callback handler to stream the output to my terminal".

1. `search()` has a sixth parameter, `on_message`. A second hook, on the Strands event `MessageAddedEvent`, gives each new message to that function. The event fires for the first message, for each answer of the model, and for each message with tool results. The hook only reports. It cannot end the loop.
2. The eval command has the option `--show`. It prints each message when it arrives, with one entry for each block: `[user]` for the first message, `[model]` for text of the model, `[model calls]` for a tool call with its input, and `[tool returns]` for a tool result. A tool result with an error has the label `[tool returns, error]`.
3. The function that makes the lines, `message_lines`, is in `packages/evals/src/car_evals/show.py`. It is not in `packages/agent`, because it is a display choice of the command.
4. The command also prints the AWS Region that the model calls. Point 2 of the costs below gives the reason.

`packages/agent/src` now has 446 lines.

## Options that lost

- **The printing handler of Strands, `PrintingCallbackHandler`.** I asked for this one. It prints the text of the model and the name of each tool. It does not print the input of a tool, which is the place that the car drives to, and it does not print the result of a tool. Those two are the decisions that I want to see. The source is `strands/handlers/callback_handler.py` of Strands 1.65.0.
- **Print the transcript after the search.** The file from `--out` already holds the full transcript. But a search with 60 turns can take minutes, and I want to stop a run that goes wrong.
- **A custom callback handler that collects the stream.** The handler gets each piece of text as it arrives, so code would have to join the pieces. The message event gives a complete message.
- **The line format in `packages/agent`.** That package must stay small enough for me to read all of it. A change of the labels is then a change in the eval command only.

## What this costs

- The text of the model shows when the full answer has arrived, not word by word. I have not measured how long one answer takes.
- The first run failed three times before it worked, and each failure was outside the code. A short-term Amazon Bedrock API key works only in the Region where it was made. Strands takes the Region from boto3 first, which reads `AWS_DEFAULT_REGION` or the AWS config file, then from `AWS_REGION`, then it uses `us-west-2`. My PC had a config file with `us-east-2`, and the error text did not name the Region. So the command now prints it.
- `search()` has six parameters, and the lint rule allows five. The line has a mark that turns the rule off for this function.
- With `--show`, a model run with many tasks prints many lines. The option is for a run with a few tasks.

## What the tests show

- A scripted search gives `on_message` the same messages as the transcript, in the same order, and the first messages arrive before the first look.
- The command with `--show` and a scripted model prints a `[model calls]` line and a `[tool returns]` line before the table. With no `--show` it prints no such line.
- On an output that cannot encode a character, the command prints "?" and continues.
- `uv run poe check` passes.

## How I explain it

Strands tells my code each time the conversation gets a new message. My code prints that message. So I see the same list that the model sees, one message at a time, while the car drives.

## Sources

- Strands Agents 1.65.0, the installed source: `strands/hooks/events.py` for `MessageAddedEvent`, `strands/handlers/callback_handler.py` for the printing handler, and `strands/models/bedrock.py` line 330 for the order of the Region sources.
- The first run with a real model, 23 November 2026: the entry of that date in `docs/devlog.md`.
