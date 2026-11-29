# 0035 OWLv2 on my GPU, and how far it finds small objects

Status: accepted. Date: 2026-11-29. Area: perception.

## Question

Decision 0019 gives the house world a fixed sight rule: a look returns a small object when its centre is 1.5 m or nearer and no wall is on the line. That number is the default of AI2-THOR, not a measurement. Decision 0006 puts an object detector on the GPU of my PC. Which detector do I use, how far does it find the small target objects in a rendered house, and where does this code live?

## Decision

1. **The detector.** OWLv2, the model `google/owlv2-base-patch16-ensemble`, runs on the RTX 4070 in Ubuntu on WSL2. It takes object names as text, so it can look for each ProcTHOR kind by name. It makes no paid call.
2. **One score for each kind.** The detector gets the names of the small-object kinds of the house, for example "remote control" and "credit card". Each box gets a separate score for each name, as if the car asked for one kind at a time.
3. **The threshold.** I set the threshold so that 5% of the pairs of one look and one kind have a false detection. This is the phantom rate of decision 0031, `P_PHANTOM` 0.05. The threshold is 0.300 for a camera at 1 m and 0.236 for a camera at 0.3 m.
4. **The result for the house world is a curve, not one number.** With a camera at 1 m, one look finds 35% of the small objects at 1 to 1.5 m, 25% at 2 to 3 m, and 12% at 5 to 8 m. No distance separates "seen" from "not seen". So the house world must replace the 1.5 m rule with a chance to find an object for each distance band. That change comes in a later record, because it changes every eval number, and the camera height of the car is not known yet.
5. **Where the code lives.** The folder `perception/` has its own `pyproject.toml` and its own `uv.lock`. It is not a member of the uv workspace, so PyTorch, the detectors, and AI2-THOR never enter the main lock or the checks on Windows.
   - It runs only in WSL2. Its environment is `~/venvs/ai-car-perception`, and its frames and model weights are in `~/ai-car-perception`, outside the repository.
   - It installs `car-core` and `car-sim` from the repository as editable paths. So the measurement uses the same house loader and the same wall check as the house world.
   - `bash perception/run.sh render_views.py <train.jsonl.gz>` renders the frames, `bash perception/run.sh detect.py owlv2` runs one detector, and `bash perception/run.sh report.py owlv2 grounding-dino yolo-world` prints the tables and draws the picture. `run.sh` sets the two variables that put the renderer on the RTX 4070 (decision 0012).
   - On Windows, ruff formats and lints the three scripts, and shellcheck lints `run.sh`. Pyright does not check the scripts, because their packages are not installed on Windows.
   - `docs/stack.toml` has a `[perception]` section with a reason for each package. The new test `test_every_perception_dependency_has_a_reason` keeps it in sync with `perception/pyproject.toml`.
   - `render_views.py` refuses a house file whose name does not start with `train`, because the test houses are reserved.

## Options that lost

- **Grounding DINO**, the model `IDEA-Research/grounding-dino-tiny`. On the same 5 houses, its average precision with a camera at 1 m was 0.142, against 0.438 for OWLv2. Asked for one kind, it gives a high score to many objects of other kinds, so its threshold at the phantom rate is 0.776, and one look finds only 13% of the small objects within 1.5 m. It also needs one pass for each kind: 177 ms for each pass, so 2.7 s for a frame of a house with 15 kinds.
- **YOLO-World**, the model `yolov8l-worldv2.pt` of Ultralytics. Its average precision with a camera at 1 m was 0.259, and one look finds 23% of the small objects within 1.5 m, against 34% for OWLv2. One pass is fast, 26 ms, but each kind needs its own pass. The Ultralytics package has the AGPL-3.0 licence. OWLv2 and Grounding DINO have the Apache-2.0 licence.
- **Larger models**, such as OWLv2 large or Grounding DINO base. I did not measure them. The base OWLv2 already takes 160 ms for each frame, and the car must look many times in each search.
- **One label for each box.** The usual output of OWLv2 gives each box only the kind with the highest score. On the first 25 houses, the detector then called a wine bottle, a kettle, and an apple "soap bottle". The average precision with a camera at 1 m was 0.336, against 0.392 with one score for each kind. The share that one look finds within 1.5 m went from 30% to 32%.
- **A separate project in another folder or repository.** The code needs `car-sim` for the house loader and the wall check. In the same repository, an editable path dependency gives it the current code.
- **A member of the main uv workspace with an optional group.** The main lock would then hold PyTorch and the CUDA packages, and `uv lock` on Windows would resolve them. The lock of `perception/` has 101 packages, and the main lock has 73.
- **Scripts in `scripts/`.** Pyright checks `scripts/` in strict mode on Windows, and it cannot import torch, transformers, or ai2thor there.
- **The agent camera of AI2-THOR.** Its height is fixed: I measured 1.576 m in house 0, the eye of a person, and its body is in the frame of a second camera. Two extra cameras at 0.3 m and 1 m stand in for the car camera. The agent body moves 30 m out of the house.
- **The visibility flag of AI2-THOR as the ground truth.** It is true only within 1.5 m (decision 0012), so it cannot measure a range beyond 1.5 m. The instance masks give the visible pixels of each object at any distance.
- **A fixed number of pixels as the threshold for a find.** A threshold tied to the phantom rate of the house world gives numbers that the house world can use directly.

## How I measured

- **Frames.** `render_views.py` loaded the first 50 houses of `train.jsonl.gz` in AI2-THOR 5.0.0. In each house it chose 12 reachable positions with the seed 1. At each position it turned 4 times by 90 degrees, from a random first heading. At each heading, two cameras took a frame: one at 0.3 m and one at 1 m above the floor. That is 600 looks and 4,800 frames of 1280 by 720 pixels.
- **Camera.** The vertical field of view is 67 degrees, as for the Raspberry Pi Camera Module 3 Wide of the old parts list. At 16 by 9, the horizontal field of view is 99 degrees, so four frames cover the full circle.
- **Ground truth.** For each frame, the instance mask gives the pixels and the box of each object. An object is a small object as in decision 0020: furniture holds it, and its kind is not a furniture kind. A small object is in view when its mask has 20 pixels or more.
- **The objects of a look.** For each look, I took each small object that is not shut in (decision 0019) and that has no wall on the straight line from the camera, at any distance. This is the rule of the house world without the 1.5 m limit. The distance is from the camera to the centre of the box of the object, on the floor plan.
- **A find.** A detection box of the asked kind with an overlap of 0.5 or more (intersection over union) with the box of the mask finds the object. A look finds an object when one of its 4 frames finds it. A box with an overlap of 0.5 or more with any object of the asked kind is not a false detection. Thus a second box on a found object is not a false detection, and the AP50 below is higher than the standard AP50, which counts that box as false. A box with an overlap of 0.5 or more with a tracked object that does not count, of any kind, is not a false detection either: for example a small object under 20 pixels, or a box on the floor. Each other box is a false detection.
- **The box of an object.** It is the box of the visible pixels of the mask. When furniture hides part of an object, a detection box around the whole object can have an overlap under 0.5. That counts as a miss.

## What I measured

All on 29 November 2026, on my PC with an RTX 4070, in Ubuntu 24.04 on WSL2.

The three detectors on the first 5 houses: 60 looks and 480 frames. Within 1.5 m, each camera has 83 small objects with no wall on the line. From 1.5 to 3 m, it has 239. "AP50" is the average precision of the frames, with an overlap of 0.5 or more for a find. "Found" is the share that one look finds at the threshold of the phantom rate.

| Detector | AP50, 1 m | Found within 1.5 m, 1 m | Found 1.5 to 3 m, 1 m | AP50, 0.3 m | Found within 1.5 m, 0.3 m | Found 1.5 to 3 m, 0.3 m |
| --- | --- | --- | --- | --- | --- | --- |
| OWLv2 base | 0.438 | 34% | 33% | 0.349 | 13% | 16% |
| Grounding DINO tiny | 0.142 | 13% | 10% | 0.068 | 1% | 5% |
| YOLO-World v2 large | 0.259 | 23% | 19% | 0.185 | 2% | 7% |

OWLv2 on all 50 houses. "Items" are the small objects with no wall on the line. "Found" is the share that one look finds. "Found, in view" is the share of the objects in view that the look finds.

| Distance | Items | Camera at 1 m: in view | Camera at 1 m: found | Camera at 1 m: found, in view | Camera at 0.3 m: in view | Camera at 0.3 m: found |
| --- | --- | --- | --- | --- | --- | --- |
| 0 to 1 m | 244 | 75% | 33% | 44% | 20% | 9% |
| 1 to 1.5 m | 597 | 82% | 35% | 43% | 30% | 10% |
| 1.5 to 2 m | 888 | 83% | 32% | 38% | 35% | 14% |
| 2 to 3 m | 1,794 | 79% | 25% | 32% | 41% | 15% |
| 3 to 5 m | 2,841 | 67% | 18% | 26% | 43% | 14% |
| 5 to 8 m | 1,911 | 54% | 12% | 23% | 39% | 12% |
| 8 m or more | 562 | 31% | 8% | 24% | 24% | 7% |

By the largest side of the object, camera at 1 m:

| Size | Items | In view | Found | Found, in view |
| --- | --- | --- | --- | --- |
| under 0.1 m | 732 | 42% | 3% | 7% |
| 0.1 to 0.2 m | 2,671 | 57% | 11% | 19% |
| 0.2 to 0.4 m | 4,089 | 71% | 20% | 28% |
| 0.4 m or more | 1,345 | 89% | 49% | 55% |

- With the threshold at the phantom rate, 672 of 13,452 pairs of one look and one kind have a false detection, for each camera.
- Of the false detections with a score of 0.3 or more in the first 20 houses, camera at 1 m, 124 were on no tracked object, 72 were on an object of the asked kind with an overlap from 0.1 to 0.5, and at least 138 were on an object of another kind. The most common other kind was a spray bottle, 40 times.
- Time with nothing else on the GPU, for the 96 frames of house 0, which has 15 kinds, at the median: OWLv2 160 ms for a frame, with all 15 kinds in one pass. Grounding DINO 177 ms for each pass and 2,660 ms for a frame. YOLO-World 26 ms for each pass and 388 ms for a frame. The time includes the preparation of the image.
- From the first frame to the last, the 50 houses took 537 s to render: 4.5 headings each second, with two cameras and the masks.

![A rendered frame with OWLv2 boxes, and the share of small objects that one look finds by distance](../images/detector-range-owlv2.png)

The top part is one frame from the camera at 1 m. The green boxes are OWLv2 detections at the threshold. The dashed orange boxes are small objects in view that it missed. The lower part is the share of the small objects that one look finds, for each 0.5 m of distance. The grey dashed line is the rule of the house world.

## What this costs

- One look finds about a third of the small objects near the car, not all of them. The house world finds all of them within 1.5 m. Its `P_MISS` of 0.2 (decision 0031) is a guess, and this measurement gives a miss rate of about 0.65 within 1.5 m.
- Objects under 0.1 m, such as a watch or a credit card, are almost never found: 23 of 732 with the camera at 1 m.
- A camera at 0.3 m sees few small objects on furniture. Within 1.5 m, only 20% to 30% are in view, because the top of a table or a counter hides them. Within 1.5 m, the camera at 1 m finds 289 of 841 objects, and the camera at 0.3 m finds 84. So the height of the camera on the car matters as much as the choice of the detector.
- The frames are rendered. AI2-THOR has simple textures and light. The real camera can give better or worse numbers.
- The threshold depends on the vocabulary. Each frame asks for all small-object kinds of its house, 23 at the median and from 4 to 43. When the car asks for only one kind, I expect fewer false detections in each look, so a lower threshold can find more. I did not measure this.
- AI2-THOR 5.0.0 needs a window on the X display of WSLg. After a run, the display reports 640 by 480 pixels for a short time, and AI2-THOR refuses to start. `render_views.py` waits for the display to grow.

## How I explain it

I put a camera in 50 simulated houses and took pictures all around from 600 places. The simulator tells me exactly which object is in which pixel. Then I asked a detector to find each kind of small object by its name, and I counted what it found. Near objects are found more often, but even at 1 m it finds only about a third, and far objects are not zero. So the simple rule "everything within 1.5 m" is too good near the car and too strict far away.

## Sources

- OWLv2: Minderer, Gritsenko, and Houlsby, "Scaling Open-Vocabulary Object Detection", 2023: <https://arxiv.org/abs/2306.09683>. Model card: <https://huggingface.co/google/owlv2-base-patch16-ensemble>
- Grounding DINO: Liu and others, 2023: <https://arxiv.org/abs/2303.05499>. Model card: <https://huggingface.co/IDEA-Research/grounding-dino-tiny>
- YOLO-World: Cheng and others, 2024: <https://arxiv.org/abs/2401.17270>. Ultralytics documentation: <https://docs.ultralytics.com/models/yolo-world/>
- Raspberry Pi Camera Module 3 Wide, 102 degrees horizontal and 67 degrees vertical: <https://www.raspberrypi.com/documentation/accessories/camera.html>
- AI2-THOR third-party cameras and instance masks: <https://ai2thor.allenai.org/ithor/documentation/>
- The phantom rate and the miss rate of the house world: decision 0031. The 1.5 m rule: decision 0019.
