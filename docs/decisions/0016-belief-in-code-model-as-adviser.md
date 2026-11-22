# 0016 The search agent: belief in code, the model as adviser

Status: accepted. Date: 2026-11-21. Area: agent.

## Question

How does the agent search a home for an object, and which part of that work does the model do?

## Decision

This is the design to build. Nothing of it is built or measured yet.

1. **Tools.** `go_to` a place, `look_around` (returns detections, each with a confidence), `inspect` (a slower second check of one candidate), `recall` (earlier sightings from memory), `say`, and `report_found` or `give_up`.
2. **Belief.** Code holds a probability for each room and each piece of furniture. The model gives the first numbers from common sense, such as "a remote control is usually near a television". Code lowers the number of a place after a look that found nothing, and raises it after a weak detection.
3. **Memory.** The agent stores what it saw, where, and when. A later search starts from the last sighting.
4. **Recovery.** The simulator injects blocked doors, navigation timeouts, and false detections. The agent must take a different route, try again, or confirm with `inspect`.
5. **Limits.** Each task has a step budget and a cost budget. Code enforces them in a hook. The prompt does not.

The task kinds, in the order that I build them: find one object, find several objects, answer from memory, and follow a target that moves.

## Options that lost

- **The model plans the whole search from the conversation, with no belief in code.** A paper from 2025 tested language-model navigation again with the detector held equal. A search by geometry only "matches or exceeds" the language-model pipeline with no API calls, and the paper finds language "most reliable as a light heuristic rather than an end-to-end planner". So the model advises, and code keeps the numbers.
- **Fixed rules only, with no model.** Rules such as "nearest room first" cannot use common sense about where objects are, and they cannot answer a question from memory. They stay in the project as baselines.
- **A vision-language model scores each direction from camera images at each step.** The VLFM method does this and reports 52.5% success on the HM3D houses. It needs an image at each step. The house world has no images. I look at this again at the rendered 3D level.

- **The car searches a home that it does not know.** Research methods such as VLFM do this: the car explores toward the border of the area that it has seen. It is a harder task, and it does not match a home robot, which lives in one home and makes its map once. Nav2 also needs a map before it can plan a path. So the car knows the floor map, the named areas, and the large furniture before a search, and it does not know where the small objects are. An unknown home can come back later as one more task kind.

## What follows from the data

- The car has no arm. An object inside closed furniture is not a valid target.
- The ProcTHOR houses have no objects that move. The house world gets a simulated target that moves between rooms. It stands in for my dog.

## What this costs

- The belief update is code that I must get right and test. A wrong update makes the agent worse than no belief.
- The ablations of decision 0017 can show that a part adds nothing. Then I remove the part and report that.

## How I explain it

The model is good at common sense and bad at arithmetic over many steps. So the model says where a thing probably is, and code does the counting. The model also decides what to do when something fails.

## Sources

- "When Engineering Outruns Intelligence: Rethinking Instruction-Guided Navigation", Aghaei and others, 2025: <https://arxiv.org/abs/2507.20021>
- "VLFM: Vision-Language Frontier Maps for Zero-Shot Semantic Navigation", Yokoyama and others, 2023: <https://arxiv.org/abs/2312.03275>
- Belief with priors from a language model: "Tru-POMDP", 2025: <https://arxiv.org/abs/2506.02860>
- Memory of sightings with place and time: "ReMEmbR", 2024: <https://arxiv.org/abs/2409.13682>
- Planning over a graph of rooms and objects: "SayPlan", 2023: <https://arxiv.org/abs/2307.06135>
