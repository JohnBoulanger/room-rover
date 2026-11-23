# Assignment: the agent loop in pseudocode

Stage 2, step 1. You write, and I review. No code runs, and nothing costs money.

Send each answer in the chat, and I copy it below the line "Your answer". Plain words are correct. Python is not necessary. I review each part.

Your answers are for learning only. They do not decide the design of the agent. A coding agent writes the agent, by decision 0022.

## Three facts that you need

The model cannot call Python. Your code calls the model. The model answers with text and with requests for tools. Your code runs the tools and sends the results back. That is the agent loop, and three facts are enough to write it.

**Fact 1. One request has four parts.**

```python
response = client.messages.create(
    model=...,  # which model
    system=...,  # the system prompt: the job and the rules, the same in each turn
    tools=...,  # the tools: a name, a description, and the inputs of each
    messages=...,  # the conversation so far, the oldest message first
    max_tokens=...,  # the limit for the length of one answer
)
```

The model has no memory. In each turn it knows only what is in that one request.

**Fact 2. One response has a stop reason and a list of content blocks.**

```python
response.stop_reason  # "tool_use": the model wants a tool. "end_turn": the model is done.
response.content  # a list of blocks, for example:
#   type="text",     text="The remote control is probably near the television."
#   type="tool_use", id="toolu_01", name="look_around", input={}
```

One response can hold more than one `tool_use` block.

**Fact 3. A tool result goes back as a user message.**

```python
{"role": "assistant", "content": response.content}  # first, the response of the model, not changed
{
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": "toolu_01",
            "content": "3 objects: Sofa, Pillow, Laptop",
        },
    ],
}
```

Each `tool_use` block must get one `tool_result` with the same id, in the next user message. A tool that failed also gets a result. That result has `"is_error": True` and a text that says what went wrong.

## Part 1. The tools

The agent searches a home in the house world. The house world has three methods: `go_to`, `pose`, and `look_around`. The agent knows the rooms and the furniture, but not the small objects. The eval runner wants one answer at the end: a position, or "not found".

List the tools that you give the model. For each tool, write four things: its name, its inputs, the text that it returns, and one sentence that tells the model when to use it.

Think about these points:

- Does the model give `go_to` a pair of coordinates, or the name of a piece of furniture? Which one can the model get wrong more easily?
- How does the model end the search?

Your answer:

pose tool: same as the method pose(), where there is no input, the model just requests what is my position in the world by calling pose and gets a response in world coordinates. The model would use this information of its real world coordinates to verify its location and determine where it needs to go next to get to its desired location.

go_to tool: its name can be the same as the method, go_to, its input would be a location in the house that it wants to travel to - the only thing I am confused about is how this is then converted to positional coordinates for nav2, and also how the model would even know that certain pieces of furniture even exist? The text that it returns would either be "success, blocked, or timed out" depending on what happens when the model tries moving to a new location, it can act on this info next to determine which tool to call after.

look_around tool, its input would also be nothing, it would then recieve a list of detected objects nearby that it can act on to A, better understand whats available to it in the room and B, determine if it actually found the item which ends the search.

Other tool calls could be to external devices like take picture or listen() for user input and speak() for outputting something to the speaker? or would those not be additional tools. Am I missing any?

the end tool inputs the object that it thinks it found and its position or that it timed out and is stuck, its response is either a success, false fail, or timed out.

the model can fit the format of the input to whatever go_to needs, it looks up the item in memory and allows it to ft the format, so likely the first option. the name of the end too; can be finished or something

## Part 2. One turn

Write the pseudocode for one turn. Start at "send the request". Stop when the list of messages is ready for the next request. Use the three facts.

Your answer:

model.get_tools()
model.use_tool("go_to", input)
model.process_response(message_history)

add response to message

## Part 3. The full search

Write the pseudocode for one full search. It must show three things:

- What is in the first message.
- Each way that the loop can stop.
- What the function returns to the eval runner.

Your answer:



## Part 4. Four questions

Answer each question in one or two sentences.

1. The model asks for a tool that does not exist, or for a place that is not on the map. What does your loop do?
2. The model never ends the search. What stops the loop, and what does the loop report?
3. After 20 turns, what is in the list of messages? Why does each turn cost more than the turn before?
4. One look returns 30 objects. Do you send all 30 to the model? Give one reason for it and one reason against it.

Your answers:



## What comes after this

1. I review your answers.
2. I write the loop, about 100 lines of Python in `packages/agent`, with tests that use a scripted model. A scripted model needs no network and costs nothing. You read the loop and compare it with your pseudocode.
3. The loop does one real search with a model.
