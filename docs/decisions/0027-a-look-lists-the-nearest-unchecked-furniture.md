# 0027 A look lists the nearest furniture that no look has returned yet

Status: accepted. Date: 2026-11-28. Area: agent.

## Question

How does the search agent get the distances that it needs to drive a short path?

In the first eval with a real model on 28 November 2026, Claude Haiku 4.5 found the target in 90 of 90 trials, with an SPL of 0.505. An analysis of those 90 trials found that 13 trials went back into a room that they had left, and that these 13 trials hold 75% of the extra path. The worst trial searched by kind of furniture across the whole house. It drove 329.6 m, and 24.8 m was enough. It left Bathroom_3 at the sink, and the target was at the toilet, 4.8 m away. The first message gives the position of each piece of furniture, but the model did not compute the distances.

## Decision

1. **A piece of furniture is checked when a look returned it.** The furniture is the list of items in the known map that `search()` gets. `SearchTools` already keeps each detection that a look returned. A piece of furniture is checked when a detection with its kind and its position is in that set. In the house world, a look makes each detection from an item of the house with `Detection(item.kind, item.position)`, so the two compare equal.
2. **Each look result ends with one more sentence.** It lists the furniture that is not checked, nearest first, at most 8, each with its straight-line distance from the car in metres with one decimal. The position of the car comes from `pose()` of the port. The names come from `PlaceNames`, as in the first message. An example from the lesson page: `Nearest furniture that no look has returned yet: ShelvingUnit_1 2.5 m, GarbageCan_1 2.6 m, Dresser_1 3.1 m, CounterTop_1 3.2 m, Fridge_1 3.2 m, DiningTable_2 3.3 m, Sink_1 3.4 m, Bed_1 3.6 m.`
3. **When each piece is checked**, the sentence is `Each piece of furniture has been returned by a look.`
4. **The prompt points at the list.** The old line was "When two places are equally likely, take the nearer one." The new text is "After each look, the result lists the nearest furniture that no look has returned yet, with distances. When two places are about equally likely, go to the nearer one." The description of `look_around` has one more sentence about the list.

## Options that lost

- **A prompt rule "search room by room".** It is a rule, not information. The most likely place for the object can be in another room, and then the rule makes the path longer. The list gives the model the numbers, and the model still decides.
- **The path distance through a new port method.** A path around the walls is a better number than a straight line. But it needs a new method in the port `Car` of `car_core`, in the house world, and later in Nav2. So the straight-line distance comes first. A straight line through a wall is shorter than the real path.
- **The full belief of decision 0016, with a probability for each place.** It is a larger change. This list is its first step: code keeps what is checked, and the model gives the common sense.
- **The full list of each piece of furniture that is not checked, after each look.** Each look would add each name to the context, and each later request sends the full history again. House 1 of the sample file has 37 pieces of furniture. Its full list is 620 characters, and a list of 8 is 131 characters. So a search with 10 looks would add about 6,200 characters to the history, and not 1,310. That is an estimate, not a measurement.

## What this costs

- `packages/agent/src` had 446 lines, and it has 468 lines now.
- Each look result is longer by up to 8 names and distances. This adds input tokens to each later request.
- A piece of furniture stays on the list until a look returns it, also when the car drove past it.
- The match is an exact kind and position. That is true in the house world. A real detector gives a position that changes a little between two looks, so the real car needs a rule for "the same thing". Decision 0023 names this gap.

## What the tests show

- A look from the start of the test house, with no detection, lists 8 of the 10 pieces of furniture, nearest first: `Bed_1 0.1 m, Dresser_1 1.4 m, Dresser_3 2.6 m, DiningTable_1 3.5 m, Dresser_2 4.0 m, Bed_3 4.4 m, CounterTop_1 4.5 m, DiningTable_2 6.5 m`. I checked the first distance by hand: Bed_1 is at (9.43, 6.52) and the car at (9.38, 6.62), so 0.116 m.
- In a real house world, the first look returns Bed_1 and Dresser_1, and the list does not hold them. After a drive to CounterTop_1 and a second look, the list holds 7 pieces, and none of Bed_1, Dresser_1, and CounterTop_1.
- A look that returns each piece of furniture ends with `Each piece of furniture has been returned by a look.`
- The scripted search to the coffee machine still ends with `found`, with 3 model calls.
- `uv run poe check` passes with 254 tests.
- No real model ran for this change.

## How I explain it

The model knows where people keep things, but it does not do the arithmetic of distances. So after each look, code tells it which furniture it has not seen yet, and how far each one is. The model still picks the place. Code only gives it the numbers.

## Sources

- The first eval with a real model, 28 November 2026: the top entry of `docs/devlog.md`. The 13 trials that went back into a room, and their 75% of the extra path, come from an analysis of the trials of that run.
- The match of a detection and an item: `look_around` in `packages/sim/src/car_sim/house_world.py`.
- The character counts: measured on house 1 of `packages/sim/tests/data/procthor_sample.jsonl`, with the placeholder distance `9.9 m` for each piece.

## What the eval shows

The coordinator adds the measurement after the run.
