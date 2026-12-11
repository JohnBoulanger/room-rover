# 0045 A dog under a table for a demo search

Status: accepted. Date: 2026-12-11. Area: agent.

## Question

The owner wants a short video of one real Claude run: the car searches a large home that it has never seen for a dog, a Cavalier King Charles Spaniel in blenheim colours (chestnut and white, long ears), hidden in a closet or under a table. The house world has no dog, and AI2-THOR draws no dog. Where does the dog hide, how does a look find it, and how is it drawn into the rendered frames without a false claim?

## Decision

1. **A dog is an added item of the kind `Dog`.** `car_evals/dog.py` puts it under a table: at the centre of the table, with its centre 0.2 m above the floor, and with the table as its holder. `--dog` makes one row of one find for each house: the start is a random free cell, and the table is a coffee table, a dining table, or a side table in another room than the start, with a stop that a path reaches. The task and the result file hold the dog in `added`, and the export puts it back into the house.
2. **Under a table, not in a closet.** The 20 validation houses have only four room types: 28 bedrooms, 26 bathrooms, 22 living rooms, and 14 kitchens. The 1,934 assets of AI2-THOR 5.0.0 hold no closet and no wardrobe. So no hiding place in these houses is a closet.
3. **The sight rule of a small held item finds the dog.** The dog has a holder, so a look returns it only within 1.5 m of its centre with no wall in the line, and never through a door. The table blocks the cells under it (decision 0043), so the car cannot stand at the dog. The stop beside each of the 57 reachable tables of the 20 houses is 0.80 m (median) to 1.03 m (at most) from the table centre, so a look from the stop beside the table always returns the dog. A test checks that the dog is in view from each free cell beside its table in a sample house.
4. **The dog in the frames is an original drawing.** `car_sim/dog_model.py` builds a low-poly Cavalier from 16 ellipsoids in code: a white body with a chestnut saddle, a white chest and blaze, chestnut ears that hang below the head, and dark eyes and nose. It has 960 faces and is 0.66 m long, 0.20 m wide, and 0.41 m high. `perception/drive_views.py` draws it at the dog's true position with the depth image of AI2-THOR, like the car, so the table legs hide parts of it. It faces along the long side of the table. It is drawn in the chase view and in the car camera.
5. **Honesty of the video.** The search found the dog by the sight rule of the house world. OWLv2 did not run, and the model saw no image. The model is Claude Haiku 4.5 on Amazon Bedrock, not the scripted model. The frames are the rendered replay of that one run.

## Options that lost

- **A closet.** These houses have none, so the claim would be false.
- **A dog asset in AI2-THOR.** The assets with "dog" in the name are dog beds and dog statues. The statues are 0.27 by 0.21 by 0.13 m, a figure for a shelf, not a dog. I found no action in the Python package of AI2-THOR 5.0.0 that loads a new mesh while it runs, so a custom asset would need a new Unity build.
- **A free 3D model or a photo of a Cavalier.** It could look better, but it needs a licence check for each file, and a photo cannot turn with the camera. A model made in code has no third-party licence.
- **The dog on the floor of a room.** A floor item is seen from anywhere in its room and through doors up to 6 m, so the search would end at the first look into that room. Under a table, the car must come within 1.5 m.
- **A dog that moves.** A real dog moves, but the house world has no moving things, and the grader needs one true position.

## What I measured

On 11 December 2026, on the first 20 houses of the ProcTHOR-10K validation file, with `--dog --seed 1`: 14 rows, and "nearest place first" found the dog in 14 of 14 with an SPL of 0.268.

The demo: house 12 (10 rooms: a kitchen, 3 living rooms, 3 bedrooms, 3 bathrooms), seed 4. The car starts in a bedroom. The dog is under a dining table in a living room. The shortest path to a cell that sees the dog is 17.2 m.

| Searcher | Found | Path | Looks | Model calls | Cost |
| --- | --- | --- | --- | --- | --- |
| Nearest place first, run first to check the task | yes | 64.7 m | 33 | 0 | US$0 |
| Model agent, Claude Haiku 4.5 | yes | 70.6 m | 12 | 23 | US$0.0528 |

The model looked at the start, then drove to 10 frontiers and looked after each. Its 11th look stood 1.39 m from the dog, and the look returned it. The look before stood 1.76 m from it and did not. The model then looked once more and reported `Dog_1`. On the way it saw a dog bed and said that the dog might be near. One run was made, and it is the one in the video.

The video: 971 shots rendered in 4,835 s on 4 CPU cores, an MP4 of 1280 by 720, 57.2 s, at 3 times the speed with a "3x" label. It ends during the last look, at 165.4 s of the 173.9 s replay, when both cameras show the dog, and holds that frame for 2 s. The rest of that look and the report message are not in the video. No frame is edited.

![The last frame of the dog video: the drawn dog under a glass dining table in both views, the map, and Claude's message that it found Dog_1](../images/dog-under-table.jpg)

## What this costs

- The dog is a drawing. It has no shadow, and its shape is simple.
- The sight rule, not a camera, finds the dog. The video shows what a search with a working detector could look like, not a detector result.
- The dog stands at the table centre. Under a long table the stop can be up to 1.03 m away, so the drawn dog can be hard to see behind the legs.

## How I explain it

There is no dog in the simulator, so I add one to the house record under a table and draw a small dog model into the video at that spot. The search finds it the same way it finds a cup on a table: by a rule for what a camera at that distance could see, not by a detector.

## Sources

- Decision 0043 for the furniture footprints and the stop, and decision 0019 for the sight rule.
- The room types and assets: the 20 validation houses and `car_sim/asset_sizes.json`.
- The owner's description of the dog: blenheim, chestnut and white, with long ears.
