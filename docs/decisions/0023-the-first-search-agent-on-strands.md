# 0023 The first search agent on Strands Agents, with no loop study

Status: accepted. Date: 2026-11-23. Area: agent.

## Question

How is the first model agent built? Which tools does the model get, how does a search end, what enforces the limits, and does the loop study of decision 0013 come first?

## Decision

The agent is built in `packages/agent`, and its tests use a scripted model. No real model has run it: on 23 November 2026 this PC has no AWS credentials.

1. **No loop study.** On 23 November 2026 I stopped the loop assignment and asked for the Strands agent directly: "the assignment didnt work and we scratched it. build the strands agent harness". This replaces step 1 of decision 0013 and point 4 of decision 0022. The assignment file is removed.
2. **Four tools.** `go_to(place)`, `look_around()`, `report_found(name)`, and `give_up(reason)`. The tools `inspect`, `recall`, and `say` of decision 0016 come with the parts that need them.
3. **Names, not coordinates.** The model never writes a coordinate. One table in code, `PlaceNames`, gives each piece of furniture and each thing that a look returns a name such as `Sofa_1`. The same kind at the same position always gets the same name.
4. **A report is a detection that the car made.** `report_found` accepts only a name whose detection, a kind and a position, a look returned in this search. The result of a search holds that detection, and the grader checks its kind and its position. The tool result is the same text for a correct and a wrong report, so the verdict of the grader does not reach the model.
5. **Six ways to stop.** `found`, `gave_up`, `no_report` (the model ended its turn and called no end tool), `turn_limit`, `token_limit`, and `error` (a model call failed). An end tool sets the outcome, and a hook on the Strands event `AfterToolsEvent` ends the loop with no more model call. After the end, each tool refuses.
6. **The limits are the `limits` of Strands.** A search stops at 60 turns or at 400,000 total tokens. Code enforces the limits, and the prompt does not name them.
7. **One tool at a time.** Strands runs the tools of one turn at the same time by default. The car is one object, so the agent uses `SequentialToolExecutor`.
8. **The full history stays.** The default history manager of Strands keeps the last 40 messages. The agent uses `NullConversationManager`, so the model and the transcript keep each message. The token limit is the guard against a long history.
9. **No belief in code yet.** This first agent plans from the conversation. Decision 0016 rejected that as the final design. It is the row "belief off" in the ablations of decision 0017, and stage 3 adds the belief.
10. **The scripted model is part of the package.** `ScriptedModel` plays a list of turns with no network and records each request. The tests, the eval tests, and the learning page use it.
11. **The eval link.** The eval runner gets the agent as a fourth entrant, `model agent`, with the same known map as the two normal baselines. Each trial stores the model calls, the tokens, the latency, a cost estimate, the stop value, and the transcript. Before a model run, the command computes a cost bound: the tasks, times the token limit, times the output price. It stops when the bound is above `--max-cost`, which is US$10 by default.

The default model id is `global.anthropic.claude-haiku-5-5`. I took its form from the default id in the Strands source, `global.anthropic.claude-sonnet-4-6`. No call has tested it.

## Options that lost

- **The loop study first, as decision 0013 said.** I stopped it on 23 November 2026. The scripted model and the transcript show what the study was for: each request, each tool call, and each tool result. `docs/learn/search-agent.html` shows them with the code.
- **The model gives coordinates to `go_to`.** A wrong digit is a wrong place, and no error tells the model. A wrong name gives an error result that lists the known names.
- **A report is only a position.** The first version stored the position of the reported thing, and the grader checked that a target was within 0.5 m. A review subagent reported the sofa under the remote control and got a success. In the 9 tasks of the sample file, another kind of thing lies within 0.5 m of the target in 9 tasks. The baselines cannot make this error, so the comparison would favour the agent.
- **`report_found` takes a position or free text.** Then the false-find rate also counts typing errors. With a name, a false find means one thing: the model chose the wrong object.
- **The search ends with the last text of the model.** Code would have to read a sentence to find the answer. A tool call has a fixed form, and the tool can refuse a name that no look returned, so the model can correct the report in the same search.
- **A hook that counts the steps and the tokens.** Decision 0013 expected this. Strands 1.65.0 has `limits` for a call, with the stop reasons `limit_turns` and `limit_total_tokens`. A prototype on 23 November 2026 stopped a scripted loop with each of the two.
- **The grader verdict as the result of the end tool.** A model that gets "false find" can report again until it gets a success. Decision 0022 has this case.
- **An error from the model stops the eval run.** The first version did this. The trials before the error are paid for, and the run printed no table. Now such a search ends with the stop value `error`, and the run continues.
- **A short list of exception types in `search()`.** Strands does not wrap an error of the first model call, and Amazon Bedrock can raise many types there. With a list of four Strands types, 3 tests failed. So the code catches each exception of the model call and stores its text.
- **A second request when the model ends its turn with no end tool.** It is not built. The eval first counts how often `no_report` occurs.
- **The cost guard at the input price.** An output token costs 5 times more than an input token, so that number was not a bound. The guard uses the output price.
- **The scripted model only in the tests.** The tests of `car_evals` cannot import a file from the tests of `car_agent`, and the learning page shows it as code that I can run.

## What the tests show

- `uv run poe check` passes. All agent tests call `search()` with the scripted model and a real house world.
- One scripted search on house 2 of the sample file: find the coffee machine from the bed in bedroom 1. The script drives to the dining table, looks, drives to the counter top, looks, and reports `CoffeeMachine_1`. The grader calls it a success. The car drove 9.2 m in 43.4 s of simulated time, with 5 model calls.
- The three baselines print the same numbers on the sample file before and after the change.
- A test connects to the address 192.0.2.1 and gets a block. The tests may connect only to 127.0.0.1, because asyncio joins two local sockets to start its event loop. Without that exception, 21 tests failed on Ubuntu and each Strands test failed on Windows.
- The review ran three mutations that the first tests did not catch: no end check in `give_up`, no end check in `look_around`, and the default tool executor. Each one now fails a test.

## What this costs

- I did not build the loop by hand. To explain the loop in an interview, I must learn it from the learning page and from the Strands source.
- `packages/agent/src` has 435 lines. About 55 of them are the system prompt and the tool descriptions.
- A name matches only an exact position. That is true in the house world. A real detector gives a position that changes a little between two looks, so the real car needs a rule for "the same thing". Decision 0021 names this gap.
- `search()` catches each exception of the model call, so a defect in the harness can also show as the stop value `error`. The command prints the number of such trials and the first error text.
- A search with an error is not tried again.
- The cost is an estimate. It uses the list prices of decision 0017 and a cache-read price for each model. Amazon Bedrock has its own prices, which I did not check. A model id with no price in `car_evals/cost.py` is an error.
- A search can go above the token limit by one model call, because Strands checks the limit before a turn. So the cost bound is not exact.
- The socket guard of the tests now blocks only a connect to another host. It does not block a DNS lookup or a UDP packet. No code in the project does either.
- The system prompt names a sight range of about 1.5 m. That number belongs to the house world of decision 0019, so a different car needs a different prompt.

## How I explain it

The model decides where to go, and it speaks in names. Code owns each fact that must be exact: the position behind a name, what the car saw, when the search ended, and how many turns are left. The model cannot report a thing that the car did not see, and it never learns if its answer was correct.

## Sources

- Strands Agents 1.65.0, the installed source: `strands/types/agent.py` for `Limits`, `strands/hooks/events.py` for `AfterToolsEvent`, `strands/event_loop/event_loop.py` for the errors of a model call, and `strands/models/bedrock.py` for the default model id.
- The prototype, the demo run, and the review of 23 November 2026 ran on this PC with the scripted model.
