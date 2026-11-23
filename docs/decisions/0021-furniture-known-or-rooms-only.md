# 0021 The furniture list: known first, rooms only as a second eval condition

Status: accepted. Date: 2026-11-23. Area: agent.

## Question

Does the car get the list of the furniture before a search, or does it find the furniture with its own looks?

## Decision

This is a plan. Nothing of it is built or measured yet.

1. **Stage 2.** The car gets the rooms, the openings, and the furniture before a search. This is the known map of decision 0020. The agent loop is built and measured with it.
2. **Stage 3.** A second eval condition, "rooms only", gives the car the rooms and the openings and no furniture. The car finds the furniture with `look_around`. The eval reports both conditions side by side.
3. **One tool for both.** `go_to` accepts a name that the model was told, from the first message or from the result of a look. The loop does not change between the two conditions.
4. **The real car.** I decide in stage 7, with the numbers of both conditions, if the car gets a furniture list that I make by hand or builds the list from its looks.

I proposed the rooms-only condition on 23 November 2026. My reasons: it is nearer to a real search, and a furniture list for my home is work by hand.

## Options that lost

- **Rooms only as the only design, now.** The house world cannot do it yet. A look returns an object only when its centre is within 1.5 m (decision 0019), so the car in a doorway does not get the bed back. The sight rule first needs a longer range for large furniture, and the three baselines of decision 0020 read the furniture list. The agent loop is the same in both designs, so the loop comes first.
- **The furniture known as the only design.** Then I have no number for the value of that knowledge. With both conditions, the eval can say how much path the furniture list saves.
- **A home with no map at all.** Decision 0016 rejected it: Nav2 needs a map before it can plan a path. Rooms only keeps the floor plan, so Nav2 still works.

## What this costs

- Stage 3 gets more work: a sight range that depends on the size of the object, baselines that do not read the furniture list, and one more column in the results table.
- On the real car, a list from looks needs the distance to a piece of furniture, which the camera alone does not give, and a rule that decides if two detections are one piece of furniture. I have no design for either.

## How I explain it

A person who lives in a home knows where the sofa is and does not know where the keys are. A guest knows only the rooms. I measure the car as both, and the difference between the two numbers is what the knowledge of the furniture is worth.
