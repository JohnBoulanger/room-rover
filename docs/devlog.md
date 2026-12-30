# Dev log

Short entries: the date, what happened, the numbers, and what failed. The newest entry is first. Each entry shows its result with a picture from `docs/images/`, or has a line "No picture:" with the reason.

## 2026-12-30 "How it works" does not promise a real car

- Change: stop 1 says only that Room Rover runs in simulation. The part about a later car is gone, because it is not certain that I build one.

No picture: only one sentence changed.

## 2026-12-30 The race demo plays only the 4 searches that find the dog

- Change: the race and the ride play the 4 of 16 recordings in which Claude finds the dog (beside the TV, under the den table, behind the bath tub, and beside the desk). The home page says so. The other 12 files stay in the repository and are not in the build.
- Why: in the other 12, Claude drives for 115 to 170 s of the race and never finds the dog.
- Limit: a visitor now meets 4 hiding places and not 16. The result of the agent in this house is still 4 of 16.

No picture: only the sentence on the home page changed.

## 2026-12-30 New words for "How it works"

- Change: all four stops have shorter and plainer text. Stop 3 is now about the notes of Claude and stop 4 about Claude against "nearest room first". The stops about a mistake and about wrong finds are gone (decision 0048).
- The 28% in stop 3: on the test houses, the mean SPL of finds 2 to 4 is 0.608 with notes and 0.476 with no notes.
- The 62% in stop 4: with only the rooms known, the SPL is 0.446 for Claude (loop design) and 0.275 for "nearest room first". It is the largest of the gaps. With the furniture known, it is 0.435 to 0.362. On later finds in an unknown home, "nearest place first" is better than Claude (README table).

No picture: the camera, the house, and the panels did not change.

## 2026-12-30 The ride with Claude opens on a search that works

- Change: "Ride with Claude" opened on a random search, and 12 of the 16 end without the dog. It now opens on the search for the dog beside the TV: 8 steps, 4 looks, and 17.5 m. "Other search" and the race still use all 16.
- Why some searches seem to stop next to the dog: two of the 12 end in the room of the dog, 3.2 m (bedroom sofa) and 5.0 m (den sofa) from him. The search ended at the token limit after a look, and furniture hid the dog from that look.

No picture: the pages did not change, only the search that opens.

## 2026-12-30 Claude searches the house of the race demo

- Change: the 16 searches in the race are now recordings of the real agent (Claude Haiku 4.5) and not of the simple program. The home page says that it is a recording.
- Result: Claude found the dog in 4 of 16 searches (beside the TV, under the den table, behind the bath tub, and beside the desk), after 17 m to 110 m of driving. The simple program finds 14 of 16 in the same house with the same tools.
- Failure: the other 12 searches ended at the limit of 600,000 tokens, after 18 to 21 looks and 133 m to 228 m of driving. They stay in the race.
- What I see in the records: Claude chooses an open edge of the map more often than a piece of furniture (202 of 282 drives). Each answer of `go_to` lists all open edges, more than 30 near the end and many only 0.5 m wide, and the model reads that text again at each step. I did not test if a shorter list finds more dogs.
- Failure: the demo prompt asks for no names such as Frontier_30, and Claude still says them in some steps. The words stay as the model wrote them.
- Failure: the note "a simple program stands in" also showed over Claude's searches until a visitor started a race. It is now hidden from the start.
- Cost: US$1.68 for all 16 searches, from the token counts and the prices in `car_evals/cost.py`.
- Tests: I played all 16 searches to the end in the race and in the ride, in a browser with no graphics card.

No picture: the pages look as in the entry below, and only the searches are new.

## 2026-12-30 A closer camera and a new dog in the race demo

- Change: in a race, 5.8 m of the home fit in the height of a wide screen, and it was 10.4 m. The camera looks from 40 degrees above the floor in place of 30, so the furniture hides less floor (decision 0048).
- Failure: the dog appeared only when the car of the visitor saw him, and that looked like a dog that loads too late. He now sits in his place from the start, and the "!" above him is gone.
- This makes the race easier: in most places a part of the dog shows, and behind the den sofa he is almost in plain view. The shorter view makes it harder again. I did not measure the sum of both.
- Failure: a new dog made of boxes, like the cars, looked bad. I compared him with 16 photos of the breed: the round white forehead, the large eyes, the short muzzle, and the wide ears were missing. The dog is now a smooth model with these parts.
- Tests: 169 in `demo/tests/`. I looked at each page at 1440 x 900 or 1280 x 800 pixels and at five at 390 x 844 pixels, not on a real phone.

![The new dog from three sides, behind the den sofa during a race, and next to the car after the win](images/race-demo-dog.jpg)

## 2026-12-30 The race demo gets the angled view of my website

- Change: the demo now has the same fixed camera, light, edges, and panels as the town of my website, so the house looks like a part of it. The house, the furniture, and the garden are drawn again, with about 600 rows of pixels in place of 240 (decision 0048).
- Change: "About this project" with its 11 rooms is now "How it works" with 4 stops. Signs in the scene show the point, and a short text says it.
- Failure: the dressers in the hall stopped cars. In a simulation of a visitor who holds a push toward the upper right, 43 drives ended at one dresser, and 34 toward the upper left ended at another. Both dressers and the hall shelf are gone.
- Failure: the first new start was behind the shelf of the study, and the second was only 3.9 m from the nearest dog. From the start now, the shortest way to a dog is 4.5 m to 15.9 m. It was 6.0 m to 19.6 m before.
- The searches are recorded again for the changed home, still by the simple program and not by Claude. It finds 14 of the 16 dogs and gives up on 2.
- Tests: 170 in `demo/tests/`. I looked at each page at 1280 x 800, 390 x 844, and 844 x 390 pixels in a browser with no graphics card. The speed on a real phone is not measured.

![Four views of the demo: the home page, a race, the second stop of the explanation, and a ride along with a search](images/race-demo-angled.jpg)

## 2026-12-29 A garden around the house of the race demo

- Change: the house stood on plain blue. It now stands on its own land, with a front porch and path, a driveway with a parked car, a street, flower beds, and a back garden with a patio, vegetables, and a dog house. All of it is in `demo/src/garden.ts` and only for the eye.
- Why a garden: I compared it with a night sky and a blueprint in a preview, and it makes the house look like a home.
- Tests: 200 in `demo/tests/`. New ones check that nothing in the garden has a car colour, stands in the house, or blocks the path. I looked at the race, the end card, the ride, and the project page at 1280 x 800 pixels, and at three of them at 390 x 844 pixels, not on a real phone.

![The end card of a race, with the house in its garden next to a street](images/race-demo-garden.png)

## 2026-12-29 CI in 38 s

- Change: a CI run takes 38 s, and it took 103 s before. The same 562 tests run. The 50 longest run with no coverage, in their own job (decision 0008).
- Reason: coverage made one search test take 47 s, and it takes 9 s without.
- Failure: the first try used the `no_cover` mark of `pytest-cov`. It paused the coverage, but the tests stayed as slow.
- No picture: the change is in the checks only.

## 2026-12-29 Pixel maps and stronger colours in the race demo

- Change: the small map in the corner and the map on the end card are now drawn in whole squares of 0.4 m: the walls, both ways, the crosses, the dog, and the cars. Before, they had smooth lines.
- Change: the furniture, the rugs, and the floors have stronger colours. No furniture is close to the red or the yellow of a car.
- Failure: the first stronger brown, orange, and pink were too close to the car colours, and the colour test found all three.
- Tests: 196 in `demo/tests/`, with new ones for the map. I looked at the race, the end card, the ride, and the project page in a browser at 1280 x 800 pixels, and at the race, the end card, and the ride at 390 x 844 pixels.
- No picture: the entry about the garden shows the new map and colours.

## 2026-12-28 Easier pages about the project and about a search

- Change: "House tour" is now "About this project". Back and Next move the car and the dog from room to room, and on a phone nobody has to push the car.
- Change: "Watch Claude think" is now "Ride with Claude". The camera follows the car, the page says in plain words what Claude does, and the raw text is behind a click.
- Failure: at the end of a ride, the camera turned on until furniture hid the dog, because the clear view was only checked for 3 s. It now stops after 3 s, and the test also checks 60 s.
- Failure: in 3 of the 14 searches that find the dog, the close-up showed the back of his head. He now looks at the camera.
- Tests: 177 in `demo/tests/`. I looked at four screen sizes in a browser, from 360 x 640 to 1280 x 800 pixels, and not at a real phone.
- No picture: the picture of the first entry about the race demo shows the new ride.

## 2026-12-28 Coloured rooms in the race demo

- Change: the furniture has colours again, and each of the 11 rooms has its own accent, a rug, a floor of boards or tiles, and small things. The home file did not change, so the search files stay valid.
- Failure: the close-up at the end of a race showed only the desk top when the dog was under the spare desk. The camera now also tries low places, and a test checks the close-up of all 16 spots.
- Failure: the first places of the dog bowls, the shoes, and the spare paper were on floor where a car drives. A new test found them.
- Tests: 174 in `demo/tests/`.
- No picture: the picture of the first entry about the race demo shows the new rooms.

## 2026-12-28 A race against Claude that runs in the browser

- Why: the real car is not planned for now, and a visitor should be able to try the project. Decision 0047 has the design.
- New: `demo/`, a race through a house of 11 rooms for a dog at one of 16 hiding spots, and three more views of the same house: a tour with the results, the search step by step, and the view of the laser scanner.
- New: `scripts/record_demo_runs.py` records one search for each hiding spot with the `explore` agent, and `--stand-in` lets a simple program search with the same tools for free.
- State: the 16 searches in `demo/src/runs/` are from the simple program, and the page says so. It found the dog 14 times and gave up 2 times. The searches of Claude are not recorded for this home.
- First trial, in an older and smaller version of the home: 6 searches with Claude Haiku 4.5 cost US$0.256 together. One of them ended after it saw the dog and before the second look, at the 400,000 token limit of the evals, so the demo has a higher limit. Three more searches were cut off, and their cost was not measured. All of them are deleted, because the home changed.
- Failure: the first rules were not fair. Claude saw the dog from anywhere in his room, and furniture hid nothing from it. In `DemoWorld`, furniture now hides the dog from both cars.
- Failure: the first hiding spots were too easy. The new ones show from 34% of the free floor of their room on average, and from 52% at most.
- Tests: 152 in `demo/tests/`. They win a race to each spot with a scripted driver, and they check that the numbers of the tour are in `README.md` or in this log.

![Four views of the demo: the home page with the dog between two cars, a race seen from above, a ride along with a search, and the view of the laser scanner](images/race-demo.png)

## 2026-12-13 Claude with the measured detector: fewer false finds than the program

- Run: `--row 4 --seed 1 --detector owlv2` on the first 20 training houses, 19 rows, one trial each, Claude Haiku 4.5 on Amazon Bedrock in the loop design. Cost: US$2.5396, against an estimate of US$2 to 4.
- Result, success at finds 1 to 4: Claude 78.9, 89.5, 73.7, 89.5%; "nearest place first" 63.2, 57.9, 68.4, 84.2%. Over all 76 finds: Claude 63 found, 3 false finds, 10 not found; the program 52 found, 21 false finds, 3 not found.
- Result, SPL at finds 1 to 4: Claude 0.425, 0.292, 0.412, 0.471; the program 0.386, 0.307, 0.479, 0.370. Claude drove 2.0 to 4.3 times as far (41.6, 36.2, 31.0, 20.2 m against 12.8, 8.4, 9.0, 10.0 m). SPL with the detector is not the measure of the runs without it (decision 0046).
- Finding: the program reports the first target that a look returns, so 21 of its 76 finds were phantoms. Claude made 3 false finds. With the 1.5 m sight rule, there is no phantom, and the program beat Claude on later finds (README table).
- The model named 19 of 79 areas, all 19 right. Model calls per find: 18.7, 16.6, 11.5, 9.1. Mean cost per find: 3.3 US cents.
- Limit: 19 rows and one trial each; the training houses were used for tuning before.
- No picture: the result is a table.

## 2026-12-13 Claude finds the dog in 11 of 14 homes

- Why: the dog video of 11 December was lost with its cloud container, and the owner wanted a new, smoother one.
- Failure: the demo task again (validation house 12, `--dog --seed 4`) with Claude Haiku 4.5 failed 4 times of 4, for US$0.36. Each run stopped at the token limit of 400,000 input tokens after 40 to 42 model calls and 20 or 21 looks, with 156 to 194 m driven. Each run reached the living room of the dog and saw `DiningTable_4`, but drove to `DogBed_1`; the nearest look was 2.23 m from the dog, and the sight rule finds it within 1.5 m. The program "nearest place first" found it after 64.7 m, as on 11 December.
- Check: the run on 11 December found the dog with the same code. The free run at commit `477b1c8` and now gives the same trail, scans, and areas, and the agent code differs only in docstrings. So that find was the lucky one of 5 runs, not a change of the code.
- Result, first 20 validation houses, `--dog --seed 1`, 14 rows, one run each: Claude Haiku 4.5 found the dog in 11 of 14 (78.6%) with an SPL of 0.180, a mean of 88.0 m and 14.7 looks. "Nearest place first" found it in 14 of 14 with an SPL of 0.268 and 46.6 m. The model named 4 of 78 areas. Model cost: US$0.8555.
- Best row: house 0, a find after 12.2 m against a shortest path of 11.1 m (SPL 0.91) and 5 looks. The 3 rows without a find (houses 9, 12, 18) drove 144 to 182 m.
- Cost of the day: US$1.21 for model calls.
- No picture: the result is a table; the new video stays outside the repository.

## 2026-12-12 The detector in the loop of the house world

- Why: decision 0035 measured that OWLv2 finds about a third of the small objects near the car and fewer far away, but the house world still found every small object within 1.5 m and none farther. Decision 0046 has the design.
- New: `--detector owlv2` gives each small object a chance to be found for its distance band, from the camera at 1 m of decision 0035: 0.33 at 0 to 1 m, 0.35 at 1 to 1.5 m, 0.32, 0.25, 0.18, 0.12, and 0.08 at 8 m or more. The draw depends on the seed, the object, and the cell of the car, so a second look from the same cell gives the same answer. Each look adds a phantom with 0.05. With `--faults`, the detector replaces the guessed miss of 0.2 and the phantom. The furniture comes back as before.
- New: the loop and explore agents get a system prompt that says a look finds a small thing by chance, and that a look from another place gives a new chance. The prompt without the option does not change. The grader accepts a target that a look returned, also from beyond 1.5 m.
- Result, first 100 training houses, seed 1, no model, commits `c458552` and `0d84a0d`: single finds (300 tasks), success and SPL before and after. Random room order 95.3% and 0.280, then 58.7% and 0.252. Nearest room first 95.3% and 0.316, then 59.7% and 0.293. The perfect searcher 100% and 1.000, then 39.0% and 0.390, because it looks one time.
- Result, rows of 4 (97 rows), nearest place first: success 95.9, 95.9, 95.9, 99.0% before and 68.0, 63.9, 58.8, 67.0% after. SPL 0.287, 0.636, 0.715, 0.727 before and 0.366, 0.362, 0.390, 0.395 after. SPL of find 1 rose, because 19 of its 66 finds came from farther than 1.5 m on a path shorter than the shortest path of the rule.
- Cause of most lost finds: phantoms. The baselines report the first target that a look returns, so nearest room first made 73 false finds in 300 tasks. With the phantom rate set to 0 in a script, it found 76.3%, and the rows found 91.8, 76.3, 62.9, and 66.0%.
- Without the option, the single finds, the rows, and a run with `--faults` give the same tables as before. Two runs with the option give the same table.
- Failure: my first grader with the detector knew only the small objects that a look returned, so a target that stands on the floor counted as a false find. With no phantoms, the baselines still had 1.0% to 1.7% false finds. A test now holds this, and the false finds with no phantoms are 0.
- Not done: a model run with the detector. It costs money, so the owner decides.
- Tests: 26 new tests in `car_sim`, 10 in `car_evals`, and 4 in `car_agent`. The quick check passes.
- No model was called. Cost: US$0.
- No picture: the results are tables from the eval runner; no image was rendered in this container, which has no GPU.

## 2026-12-12 A recorder speed for the looks

- Why: the owner found the dog video not smooth. At `--speed 3`, a look of 1.4 s in the replay plays in 0.47 s of video, so its 24 camera shots of 15 degrees go by in 14 frames, 12 times in the dog run.
- New: `--look-speed <n>` of the recorder plays each look at that speed and the rest at `--speed`. The speed changes along a ramp of 0.4 replay seconds before and after each look. The label in the corner shows the speed, 3x or 1x. `src/pace.ts` gives the replay time of each frame.
- Result on the demo row, model trial, no camera views: `--speed 3` gave 932 frames (31.1 s), and `--speed 3 --look-speed 1` gave 1,197 frames (39.9 s). The video of the dog run is not made again here, because its camera views are on the PC.
- Tests: 7 Vitest tests of the pace. The app check passes with 37 tests.
- No picture: the change is in the timing of a video, and the frames look the same as before.

## 2026-12-11 Furniture in the grid, a lower chase camera, and a dog to find

- Why: in the rendered replay the car stood inside furniture, and the owner wanted a lower chase view and a short video of a real search for a dog. Decisions 0043, 0044, and 0045 have the designs.
- New: each floor item of a ProcTHOR house has a footprint from `car_sim/asset_sizes.json`, and a grid cell less than 0.15 m from one is blocked. A goal on a blocked cell stops at the nearest reachable open cell of its room, and the car faces the goal. `perception/asset_sizes.py` measured the 1,934 assets of AI2-THOR 5.0.0 by spawning each one; 0 failed. The boxes of `GetAssetDatabase` were wrong for some assets: a chair of 0.86 m against 0.46 m spawned.
- Result, grid, first 20 validation houses: median 28.1% of the floor cells are blocked (at most 39.3%), and 0 of 90 rooms are cut off. The stop beside the 57 reachable coffee, dining, and side tables is 0.80 m (median) to 1.03 m (at most) from the table centre.
- Result, evals, seed 1, before (commit `4aee384`) and after (commit `24cd0f3`): single finds of random room order 100% and SPL 0.322 before, 98.3% and 0.314 after. Rows of 4 with "nearest place first": SPL 0.320, 0.587, 0.652, 0.772 before and 0.355, 0.536, 0.747, 0.613 after. Rows of 4 with the model agent (Claude Haiku 4.5): 100% at each find and SPL 0.335, 0.504, 0.742, 0.744 before; 89.5, 94.7, 100, 100% and 0.346, 0.544, 0.671, 0.757 after. The model cost US$1.9016 before and US$1.9166 after. The start points changed, so the tasks are not the same.
- Failure: 3 finds of "nearest place first" now fail, all small things on a counter top (a soap bottle, a fork, a spatula). The nearest look was 2.06, 1.50, and 1.53 m away, because the one stop is beside the middle of a long counter. The model agent missed the same fork and spatula, and a tissue box on a TV stand, where it stopped at the token limit after 22 looks and 178.7 m.
- New: the chase camera stands 1.0 m back and 0.75 m high, follows the heading of the car a little late, eases each move, and tries a place to the side, closer, or higher when a wall or a furniture box is in its line to the car. Result: the car is mostly hidden in 10 of 533 chase frames of row 7 (1.9%) and 63 of 2,276 of row 3 (2.8%), against 48% and 67% before. The rows are the rows of "nearest place first" after the grid change, so both changes count, and the trails differ. The render took 6,229 s for both rows, at 0.44 and 0.62 shots each second.
- Failure: in the first test the camera stood at exactly the height of a table top and showed the inside of the top. The check now asks for 0.05 m above the top.
- New: `--dog` hides a dog under a coffee, dining, or side table in another room than the start. The 20 validation houses have no closet: their rooms are 28 bedrooms, 26 bathrooms, 22 living rooms, and 14 kitchens, and no asset is a closet or a wardrobe. So the dog is under a table. AI2-THOR has no dog, only dog beds and dog statues of 0.27 m, so `car_sim/dog_model.py` builds an original low-poly Cavalier of 16 ellipsoids in code, and `perception/drive_views.py` draws it with the depth image.
- Result, dog: "nearest place first" found the dog in 14 of 14 rows (SPL 0.268). In house 12 (10 rooms), seed 4, the car starts in a bedroom and the dog lies under a dining table in a living room, 17.2 m away. The program with no model found it after 64.7 m and 33 looks. Then one real run of Claude Haiku 4.5 found it after 70.6 m, 12 looks, and 23 model calls, for US$0.0528. Its 11th look stood 1.39 m from the dog. The sight rule of the house world found the dog; no detector ran and the model saw no image.
- Video: `perception/drive_views.py` rendered the 971 shots of the Claude run in 4,835 s (0.2 shots each second, 49 MB); the car is mostly hidden in 22 of 971 chase frames. The recorder made an MP4 at 1280 by 720 of 57.2 s and 8.5 MB, at 3 times the speed with a "3x" label. The replay is 173.9 s long. The video ends at 165.4 s, during the last look, when both cameras show the dog, and holds that frame for 2 s. The rest of that look and the last message (the report) are not in it. The frames are not edited. The replay header says "house 0" because the run used a file with house 12 alone. The video stays outside the repository.
- Not done: a new OWLv2 curve by distance. Decision 0035 has one already, and `render_views.py` takes only training houses, which are not in this container.
- Cost of the night: US$3.87 for model calls (two row evals and the dog run). The cap was US$10.
- Failure: the first full check failed one test, because the views fixture of the demo row still held the chase height of 1.3 m and the field of view of 50 degrees. `uv run poe demo-replay` made it again.
- Tests: 14 tests of the footprints and the stop, 16 of the chase camera, 5 of the dog model, and 8 of the dog task. The full check passes.

![Six looks of row 7 after the change, the chase view above and the car camera below: the car stands beside a desk, two beds, and a toilet](images/rendered-drive-beside-furniture.jpg)

![The last frame of the dog video: the drawn dog under a glass dining table in the chase view and the car camera, the map of validation house 12, and the message of Claude Haiku 4.5 that it found Dog_1](images/dog-under-table.jpg)

## 2026-12-11 The car drives in a rendered house

- Why: stage 4 needs the rendered level of decision 0012, and I wanted to watch a run as a car in a 3D house. Decision 0042 has the design.
- New: `perception/drive_views.py` drives the trail of a replay file again in AI2-THOR. Each 0.1 m and each 15 degrees of a look, it saves a view from a car camera at 0.3 m and a view from a chase camera behind the car, with a drawn box car. `car_sim/camera_path.py` places the shots. The replay app shows both views next to the map, and the recorder takes `--views <folder>`. No model is called, so the cost is US$0.
- Result in a stand-in house, in a cloud container with no GPU: the model row of the demo, 289 shots, rendered in 460 s (0.66 shots each second), 7.4 MB. The recorder made an MP4 of 2,794 frames with the views in 278 s. The stand-in has the rooms, walls, and doors of sample house 2 and no furniture, because the full house files were not available there. The speed on the RTX 4070 is not measured.
- Failure: the LoCoBot agent of AI2-THOR 5.0.0 did not load a ProcTHOR house, so the car body is a drawing.
- Failure: a chase camera at 1.0 m stood inside a counter top in the first test. At 1.5 m the car was 30 to 40 pixels wide. Then near a wall the camera moved in but kept its aim, and the car left the frame. The camera now stands at 1.3 m, 0.8 m back, and its aim moves in with it. A test holds the last case.
- Result in real houses: the owner uploaded the first 20 houses of the ProcTHOR-10K validation file, which hold their furniture. The free row "nearest place first" ran on them with 1 task for each house and the seed 1. It gave 19 rows, because house 8 gave none, and it found each target. Row 7 (house 7, 2 rooms, 11 looks) gave 611 shots in 935 s (0.74 shots each second), 35 MB. The recorder made an MP4 of 1,619 frames (54.0 s) with the views in 229 s, 9.0 MB. Row 3 (house 3, 5 rooms, 23 looks) gave 1,065 shots in 2,326 s, 58 MB. It was slower because the recorder and other scripts ran at the same time.
- Failure: the car drives into furniture. In row 7, less than half of the drawn car shows in 292 of 611 chase frames (48%). In the stand-in, with no furniture, the count was 0 of 289. A second count from the saved images gave 293 and splits them: 110 of 347 drive frames and 183 of 264 look frames. In row 3 the count is 715 of 1,065 (67%): 250 of 513 drive frames and 465 of 552 look frames, and the second count gave the same 715.
- Cause: the searcher drives to the centre point of a piece of furniture, and the grid of the house world has no furniture. 8 of the 11 looks in row 7 stood within 0.14 m of the centre of a toilet, a sink, a waste bin, a desk (twice), an arm chair, a dresser, or a bed. These 8 looks hid the car in 154 of 192 frames, and the car camera shows the inside of the furniture. A look 0.33 m from a toilet hid it in 24 of 24 frames. The two looks on open floor hid it in 0 and 5 of 24 frames. In row 3, 20 of the 23 looks stood within 0.17 m of the centre of a piece of furniture, and they hid the car in 419 of 480 frames. The start point of row 3 lies under the edge of a bed, 0.9 m from its centre, because a start point is also a cell of the grid with no furniture.
- Not measured: how much longer the paths would be, and how the SPL would change, if the car stopped beside each piece of furniture. An item of the house world has a position and a height, but no footprint.
- Also: the Stop hook of Claude Code now runs `uv run poe check-quick`, the lint and the type checks with no test, in 7 s. The full check took about 24 minutes and passed the hook limit of 10 minutes. CI and the commit hook still run the full check (decision 0008).
- Failure: a fresh reviewer found three defects. The faces of the drawn car used another corner order than the corners, so the top and the back of the car were never drawn. The local server of the recorder served `/views/..%2f..%2fetc%2fpasswd` from outside the views folder. After a change to a row with no views, the images of the row before stayed. Each is corrected, and the corner order was checked by a script.
- Tests: 13 Python tests of the camera path and 5 Vitest tests of the views. The quick check passes.

![The replay app at 44 s of the demo row: the chase view and the car camera in the stand-in house, the map, and the conversation](images/rendered-drive.png)

![Four looks of row 7 in validation house 7, the chase view above and the car camera below: on open floor the car shows, and at a toilet, a dresser, and a bed the car stands inside the furniture](images/rendered-drive-furniture.jpg)

## 2026-11-30 A Claude image check against OWLv2, in rendered houses

- Why: stage 4 needs a measured answer before the agent gets a Claude image check. Decision 0041 has the details and is only proposed.
- Frames: the 4,800 rendered frames of 29 November in 50 training houses. No new frame was rendered. Model: Claude Haiku 4.5 on Amazon Bedrock, one yes or no question for each pair of a frame and an object kind, temperature 0.
- Checks: 210 pairs with the object in the frame (30 in each distance band, half at each camera height), 90 pairs with no object, and 60 false detections of OWLv2. 360 calls cost US$0.4567, with a median of 0.77 s for each call. Each answer was yes or no.

| Says yes | Claude Haiku 4.5 | OWLv2, threshold of 29 November | OWLv2, threshold matched to Claude | The same, with a box on the object |
|---|---|---|---|---|
| Object in the frame (210) | 65.2% | 41.9% | 80.0% | 71.9% |
| No object | 13.3% of 90 | 0.9% of 95,703 | 13.4% of 95,703 | |

- Result: the matched threshold makes OWLv2 say yes as often as Claude in frames with no object. Then OWLv2 puts a box on the object 6.7 points more often than Claude says yes, but the 95% interval runs from −0.5 to +13.8 points, and from −6.2 to +14.3 when the threshold is set again in each draw. So the two are level as detectors. Claude beats OWLv2 at the threshold of 29 November only because it says yes much more often, also when nothing is there.
- Failure first: my first report compared Claude with any OWLv2 box of the kind in the frame, also boxes not on the object, and gave +14.8 points. A fresh reviewer found it, and the report now gives the box on the object too.
- As a second check after OWLv2, the plan of decision 0006, Claude said yes for 76 of 88 true detections and for 36 of 61 false ones. So it would remove about 4 of 10 false detections and lose about 1 of 7 true ones. 10 of the 36 were "television", and in one of them the thing is a framed picture.
- By eye, 9 of the 12 frames where Claude said yes with no object show no such thing, and 3 show a thing that could be one. The masks also miss some things: one "no object" frame for "faucet" shows a bathtub faucet, and both models said yes.
- Proposal: no Claude image check in the agent for now. The owner decides.
- Limit: rendered frames, not photos of my home. 30 pairs in each distance band give intervals of about ±17 points.

![The share of yes answers by distance for Claude Haiku 4.5, OWLv2 at its threshold, and OWLv2 at the false-yes rate of Claude with a box on the object](images/claude-image-check.png)

## 2026-11-30 Thing names give way to the chip, the car, and the target

- Why: in the replay app, a furniture name could lie under the action chip, under the car, or against the name of the target. In training house 18, find 4, "Dresser" was under the car and next to "Fourth look", and "TV stand" touched "Key chain".
- Cause: the map placed the thing names first and the target marker, the car, and the chip after them. The chip took the side that covered the fewest labels, but when each side covered one, it covered one.
- Test first: a new Vitest test renders each frame of both demo trials every 0.25 s, and each frame again with 91 extra furniture pieces around the car. It fails when a thing name overlaps the chip, the car, or the target name. Before the fix it failed in 1,107 frames, 336 of them real frames of the demo row with no extra furniture.
- Fix: `renderMap` now places the area names, the target markers, the car, and the chip first, and holds their space. A thing name shows only where it is free. The drawing order did not change. The space held for the target name was 1 pixel too short at the top, and the test found that too.
- Check: 25 of 25 Vitest tests pass, with the test of the area names. The README GIF is recorded again with the fix.
- Still open: in the footer, the label of the current find can cover the end of the label before it, for example "Spray bottle found" and "Key chain" in house 18.
- No model was called. Cost: US$0.

![House 18 at 150 s of the replay, before and after: the names Dresser and TV stand give way to the car, the chip, and the Key chain marker](images/replay-labels-give-way.png)

## 2026-11-30 The map of an unknown home comes from the scans only

- Why: two parts of `MappingWorld` read the house file where a real car has no data. A frontier cell needed the house file to say that the car could step to its unseen neighbour, and the point of an area was the seen cell nearest the middle of the true room. Decision 0040 has the new rules.
- New: a scan records each wall that a ray hit, as the side between two cells. A seen cell is a frontier cell when a side neighbour is not seen and no ray hit a wall on that side. The point of an area is its seen cell nearest the middle of its seen cells. `frontier_groups` and `SeenMap` no longer get the house. The `--out` file holds the walls of each scan, and the export reads them.
- Nearest place first, no model, SPL of finds 1 to 4, before and after:

| Rows | Before | After |
|---|---|---|
| Train, 20 rows | 0.300, 0.666, 0.685, 0.744 | 0.303, 0.666, 0.684, 0.728 |
| Validation, 29 rows | 0.293, 0.671, 0.651, 0.701 | 0.294, 0.663, 0.651, 0.701 |
| Train, 99 rows | 0.303, 0.657, 0.725, 0.708 | 0.295, 0.658, 0.724, 0.710 |

- Result: the largest move is 0.016 SPL (find 4 of the 20 training rows), and the found share did not change. On the same seen cells of the 99 rows, 6.2% of the frontier groups are wall sides that no ray hit (10.0% on validation), and the area points moved 0.20 m on average (0.15 m on validation). 360 rays over cells of 0.25 m hit almost each wall side near the car, so the shortcut was small.
- Known limit: each seen cell still gets its room from the room borders of the house file, and so do `area_at` and the drive. A real car must cut its map into rooms itself, for example at the doors. The lesson `docs/learn/unknown-home.html` now says this.
- Tests: a scan records the wall that it hit, each recorded wall is a side that the car cannot cross, a side that no scan hit stays a frontier where the house has a wall, and the map does not change when a part of the house that no scan saw changes. A fresh reviewer found no bug. It drove to the nearest frontier until none was left in 300 training houses: each search ended, after at most 17 drives, and no recorded wall was a side that the car can cross. A result file from before has no walls, and the export now refuses it with a message. The scripted demo row drives to Frontier_6 instead of Frontier_5, with the same grades.
- No model was called. Cost: US$0.

![SPL of nearest place first for each find, before and after the change, on 20 and 99 training rows and 29 validation rows](images/map-from-scans-only.png)

## 2026-11-30 The plain list is not better from the same state

- Why: the entry below gives a hypothesis. On a long later find, the model drives first to a place in its notes, and a drive to the nearest unchecked place is better. I tested it with no new model call.
- Method: a script feeds the saved tool calls of each model row back through the scripted model in a new `MappingWorld`. The replay gave the same trail and the same SPL for all 29 test rows and all 20 training rows. At the start of each later find, a copy of the world goes to nearest place first, with the things in the model's notes as its list. A thing that the model drove to by name counts as checked. With no thing checked, each result below changes by 0.012 SPL or less.
- First drive on the 17 test finds with model SPL below 0.3: 11 to a thing in the notes, 2 to an area, 1 to the known target, and 3 to a frontier. In 14 of the 17, the target was not in the notes. So the first part of the hypothesis is true.
- Second part, on the same 17 finds: nearest place first from the same state gets 0.366, and the model got 0.120. But these finds were picked because the model did badly on them. On the other 70 later finds, nearest place first is 0.059 worse (95% interval −0.101 to −0.021). On the 16 test finds where nearest place first gets below 0.3, the model gets 0.314 and the list 0.158. A pick by a bad result favours the other searcher in both directions.
- Result on all later finds, with no pick by result:

| Later finds | n | Model | Nearest place first, from the model's state | Difference (95% interval) |
|---|---|---|---|---|
| Test, all | 87 | 0.608 | 0.608 | +0.000 (−0.050 to +0.053) |
| Test, target not in the notes | 32 | 0.405 | 0.343 | −0.062 (−0.164 to +0.040) |
| Train, all | 60 | 0.636 | 0.666 | +0.030 (−0.035 to +0.101) |
| Train, target not in the notes | 16 | 0.430 | 0.415 | −0.014 (−0.198 to +0.162) |

- So the second part is false. From the same state, a drive to the nearest unchecked place is not better than the model's choice. When the target is not in the notes, the case of the hypothesis, the model is 0.062 better on test.
- The gap comes from the state. On test, nearest place first gets 0.669 on later finds from its own state, and 0.608 from the model's state. At the start of a later find, its list holds the target in 65 of 87 finds, and the model's notes in 55 of 87. Its list holds 38.9 things and the notes 36.8, but the model has seen more floor: 1,189 cells against 1,078. On train: target known in 50 against 44 of 60, 62.2 things against 52.0. The model drives more and looks less, so it knows fewer targets when a later find starts.
- The planned hybrid, where code keeps the plain list and the model only rates, is skipped for now: its reason was the false part of the hypothesis.
- No model was called. Cost: US$0.

![Nearest place first from the model's state minus the model, for each group of later finds, with 95% intervals](images/plain-list-from-model-state.png)

## 2026-11-30 Where the plain list beats the model's notes

- Why: on the test rows of 29 November, nearest place first is 0.061 SPL better than the model agent on finds 2 to 4. I read the result file of that run again, with no new model call.
- Data: the 29 test rows, 87 later finds for each searcher.

| | Nearest place first | Model agent | Model agent, no notes |
|---|---|---|---|
| Looks in find 1, mean | 9.8 | 7.0 | 6.1 |
| Path in find 1, mean | 21.2 m | 26.4 m | 22.0 m |
| Later finds with SPL 0.9 or more | 19 | 18 | 19 |
| Later finds with SPL below 0.3 | 9 | 17 | 38 |
| Extra path over the shortest path, later finds found | 3.5 m | 5.3 m | 14.8 m |

- Result: when a later find is almost straight, the model and the list are level (18 and 19 finds). The gap is in the long finds: the model has 17 later finds below SPL 0.3, and nearest place first has 9.
- In find 1, nearest place first looks 40% more often than the model on a path that is 5.2 m shorter. So its list can hold more things for the later finds. I did not count the things in each list, so this is not measured.
- Hypothesis, not tested: when the target is not in its notes, the model guesses that the target is near places it has already seen, and a drive to the nearest unchecked place is better. A test: count, for each long later find, whether the model's first drive went to a place in its notes or to a frontier.
- No picture: a table from a result file that already exists.

## 2026-11-29 The first model runs in an unknown home

- Why: decision 0038 needs real model numbers against nearest place first. Model: Claude Haiku 4.5 (`global.anthropic.claude-haiku-4-5-20251001-v1:0`), 1 trial for each row.
- Train, 20 rows of 4 (`train.jsonl.gz --houses 20 --tasks-per-house 1 --row 4 --seed 1`). Nearest place first: SPL 0.300, 0.666, 0.685, and 0.744. The model with the first prompt: 0.359, 0.551, 0.599, and 0.521, US$1.95.
- Failure: in 8 of the 60 later finds, the model drove 0.5 to 1.5 m to a target in its notes before its first look or between its two looks, but the target was already in sight. When the shortest path is 0 m, any drive gives SPL 0. Nearest place first always looks first.
- Change 1, "look before the first drive": the later finds that start with a look went from 21 to 50 of 60. SPL 0.441, 0.456, 0.639, and 0.583, US$1.92. 7 finds still had SPL 0, because the model drove nearer between its two looks.
- Change 2, "look again from the same place": 0 finds with SPL 0. SPL 0.382, 0.660, 0.583, and 0.625, US$1.96. But 5 finds failed: 2 reached the token limit of a find, and 3 gave up after looks from the middle of each area only.
- Change 3, "before give_up, look next to each piece of furniture where the object can be": 80 of 80 found. SPL 0.392, 0.589, 0.675, and 0.644, US$1.93. The prompt stays at this version for the runs below.
- Ablation on the same 20 rows (`--no-notes`, US$4.46): with notes 0.354, 0.700, 0.602, and 0.597; with no notes 0.395, 0.510, 0.453, and 0.511. On finds 2 to 4, the notes add 0.142 SPL for each row (95% interval 0.050 to 0.234).
- Test, `test.jsonl.gz --houses 30 --tasks-per-house 1 --row 4 --seed 1 --no-notes`: 30 houses gave 29 rows. The run took 45 min and cost US$6.52.

| Searcher | Find 1 | Find 2 | Find 3 | Find 4 | Found |
|---|---|---|---|---|---|
| Nearest place first | 0.331 | 0.686 | 0.614 | 0.708 | 113 of 116 |
| Model agent | 0.350 | 0.599 | 0.612 | 0.612 | 112 of 116 |
| Model agent, no notes | 0.360 | 0.502 | 0.413 | 0.513 | 111 of 116 |

- Result: on finds 2 to 4, the notes add 0.131 SPL (95% interval 0.055 to 0.208). On find 1, the model and nearest place first are level: +0.019 (95% interval −0.091 to 0.129). On finds 2 to 4, nearest place first is 0.061 SPL better (95% interval 0.002 to 0.120). Its plain list holds each thing at its exact position.
- Limit: the spread from run to run is large. The same prompt on the same 20 rows gave 0.589 and 0.700 for find 2.
- Videos: `npm run record` made a good row (training house 18, SPL 0.09, 1.00, 1.00, 0.76) and a bad row (house 15, no room named, 136.6 m in find 4).
- Cost: US$18.74 measured for 6 runs. One more run stopped in its first row before it printed a cost, because I started it before a prompt edit had succeeded.

![The replay app at the end of training house 18: four targets found, the kitchen and the bedroom named, and the last messages of the model](images/unknown-home-model-row.png)

## 2026-11-29 A replay app that starts with an empty map

- Why: the replay of an unknown home drew the true house under a fog, so it showed rooms and walls that the car had not seen. Decision 0039 has the design.
- New: replay format 3. `scripts/export_replay.py` now writes no room outline and no furniture list: the new cells of each scan with their area, the wall pieces with the scan that first shows each one, the things that each look returned, each room name with the message that gave it, and the steps. The file still holds the whole trail and the true targets of each find, so the app keeps each part back until its time. Format 2 is gone, and `viewer/replay.html` reads format 1 again, as before decision 0038.
- New: `items_in_a_look` in `packages/sim` is the one look rule. `MappingWorld.look_around` and the export both call it. Check: the `--out` file of 20 baseline rows is byte for byte the same before and after.
- New: `viewer/home-replay/`, a TypeScript app with Vite and Vitest and no other package. It starts with only the car. A lidar ring shows each scan, furniture shows after a look returns it, and an area gets the colour of its room kind when the message with its `name_area` call shows. The agent with no notes shows only the things and room names of the current find. `npm run record` writes an MP4 frame by frame through headless Chrome and ffmpeg.
- New: `scripts/make_demo_replay.py` writes the replay of a scripted demo row as the test fixture of the app. A Python test fails when the export changes and the fixture is old. 24 Vitest tests read the same file, and `tests/test_export_replay.py` runs 24 test cases.
- Run: 20 baseline rows of the training houses (`--houses 20 --tasks-per-house 1 --row 4 --seed 1`, 27 s) exported to format 3 in 5 s: 20 trials, 32,104 cells, 4,599 wall pieces, and 998 steps. The replay file is 1,726,537 bytes against 422,192 for the `--out` file.
- Video: the model trial of the demo row is 2,794 frames, 93.1 s at 30 frames per second, 3.3 MB. The recorder took 108 s.
- Failure first: the furniture labels covered the area names. A label now shows only where no area name or other label is.
- Failure: a review of the first version found 12 defects. On the 20 baseline rows, 86 of 4,510 wall pieces showed from a cell behind a wall at a T-junction (now 0 of 4,599), and area labels went away for up to 26.75 s in 15 of 20 trials (now never). A room got its colour 3.4 s before the message that named it. The agent with no notes showed things of earlier finds. A look result showed before the look. The recorder left its browser profile in the temp folder after a failure, and 19 such folders were there. Each defect now has a test that failed before the fix, and decision 0039 lists them.
- Limit: the recorder is JavaScript, because the Node types are not an approved package, so `tsc` does not check it.
- No model was called. Cost: US$0.

![The replay app at the fourth look of find 1 of the scripted demo row: the map that the car has seen, four named rooms, and the desk lamp in sight](images/home-replay-app.png)

## 2026-11-29 A search in an unknown home, with a map that stays

- Why: with the map given at the start, code does most of the work, and the model adds 0.07 SPL over nearest room first on the test tasks. In an unknown home, the model must read the rooms and choose where to explore. Decision 0038 has the design.
- New in `packages/sim`: `MappingWorld`. A simulated lidar casts 360 rays up to 6 m while the car drives. The seen cells make areas, one for each room, and frontiers, the edges of the map. A drive plans only over seen cells. A look also shows the floor things of other rooms through a door. The car knows its exact position, so this is a map with known positions, not SLAM.
- New in `packages/agent`: `explore`, with the tools `go_to`, `look_around`, `name_area`, `report_found`, and `give_up`. The notes (the names of the areas and each thing that a look returned) start the next find. `packages/agent` grows from 761 to 1,009 lines.
- New in `packages/evals`: `--row N`, a row of N targets in one unknown home, and "nearest place first", a program with no model that keeps a plain list of what it saw. `--no-notes` adds the model agent that forgets its notes between finds.
- Run: `uv run python -m car_evals train.jsonl.gz --houses 100 --tasks-per-house 1 --row 4 --seed 1`. It made 99 rows (one house had too few kinds of targets) and took 110 s.
- Result, nearest place first: found 100%, 100%, 99.0%, and 100% for the finds 1 to 4. SPL 0.303, 0.657, 0.725, and 0.708. Mean path 24.0, 10.1, 8.1, and 10.4 m, against a shortest path of 5.2, 5.0, 4.7, and 4.1 m. The plain list makes the later finds more than twice as good: this is the bar for the model agent.
- Failure: 1 of the 396 finds missed. A bottle lies 1.55 m from the centre of a long counter top, and a look at the centre sees only 1.5 m. The old baselines met the same case on 22 November.
- Failure first: the program counted a piece of furniture as checked when a look came within 1.5 m of it. On the first 20 rows it found 90%, 75%, 75%, and 80%. With a drive to each piece it found 90% for each find. In 2 of the 20 houses, the first scan saw the whole house, so the program had no frontier and no list, and it gave up with no look. A look at the start of each find made it 100%.
- Review: a fresh review subagent found two bugs, and both are fixed with a test. A look showed a floor thing through a door up to 6 m away, but the grader accepted only 1.5 m: a report of a floor television 5.2 m away through a door was a false find. The grader and the shortest path now use the sight rule of the look. A lidar ray that passed a door corner on a diagonal did not mark the corner cell, so part of the map was cut off from the car: in the sample houses, 3 of 796 tested starts had seen cells that the car could not reach on seen cells, and in training house 37 a loop to the nearest frontier saw only 186 of 2,570 cells. Now the ray marks the corner. A drive also prefers the seen cells in the room of the goal: before, 2 drives to a thing seen through a door stopped behind a wall. After the fixes, a loop to the nearest frontier saw each reachable cell in 60 of 60 training houses, and 126 of 126 drives to a thing seen in another room arrived. The table above is from after the fixes. Before them, it was 0.303, 0.656, 0.723, and 0.721.
- Limit: the reviewer ran 192 rows and found 4 more misses of the same kind as the bottle: the program does not drive to a piece of furniture again in a later find.
- Replay: `scripts/export_replay.py` writes format 2 for a row run, and `viewer/replay.html` draws the map as it grows, the frontiers, the names of the areas, and the words of the model in a bubble next to the car. The picture is from a scripted search, not from a model.
- The model agent is tested only with a scripted model. Cost: US$0.

![The replay viewer in an unknown home: the map under a fog, three named rooms, three open frontiers, and the reason of a scripted model in a bubble](images/unknown-home-replay.png)

## 2026-11-29 A second round for the rated design

- Cause: in the test-house run, the rated design gave up in 25 of 90 trials with failures on, and 24 of them met a missed look. It never drives to a place again, so one missed look ends the search there. In the other failure, a look saw a dresser 1.30 m away and marked it as checked, but the pen on it was 1.63 m away and out of sight.
- Change: when the first round finds nothing, a second round searches the house again with the same ratings and no new model call. In the second round, the car drives to each place, also to furniture that it saw up close. After two rounds it gives up. A tie between two targets now goes to the one that the first look returned first. Before, the order of a Python set decided it, and that order changed with `PYTHONHASHSEED`.
- Measured with no model call: the rated design uses only the ratings of its one model call, so a script ran each paid run again with the saved ratings. Without the change, the replay gives the same table as each paid run.
- Result: with failures on, the found share rose from 90.0% to 95.0% on the training tasks (40 trials) and from 72.2% to 93.3% on the test tasks (90 trials, 95% interval of the change per task +0.122 to +0.311). The SPL on the test tasks rose from 0.336 to 0.371. With failures off, the test house 5 task is now found, and every other trial has the same trail as before.
- Cost: with failures on, the mean path on the test tasks rose from 18.8 m to 25.4 m. In 1 of the 90 trials, the second round reported a phantom that two looks returned at one piece of furniture. Before, no trial reported a false thing.
- Lost option: without the 1.5 m rule in both rounds, the SPL fell on the training tasks with rooms only from 0.422 to 0.377.
- Limit: the failures came from the test houses, so the test numbers after the change are not a clean held-out result.
- Cost of the measurement: US$0.

![Found share and SPL of the rated design with one round and with a second round, replayed with the saved ratings](images/second-round-eval.png)

## 2026-11-29 A detector on the GPU, measured in rendered houses

- New: `perception/`, a separate project that runs only in Ubuntu on WSL2. AI2-THOR 5.0.0 rendered the first 50 ProcTHOR training houses on the RTX 4070: 600 looks, 4 headings each, two cameras at 0.3 m and 1 m. That is 4,800 frames of 1280 by 720 pixels in 537 s. The instance masks give the ground truth.
- Bakeoff on the first 5 houses, camera at 1 m: OWLv2 base got an AP50 of 0.438, YOLO-World v2 large 0.259, and Grounding DINO tiny 0.142. At a threshold with 5% false detections, one look found 34%, 23%, and 13% of the small objects within 1.5 m. OWLv2 takes 160 ms for a frame with all kinds in one pass.
- Result, OWLv2 on all 50 houses, camera at 1 m: one look found 33% of the small objects at 0 to 1 m, 35% at 1 to 1.5 m, 25% at 2 to 3 m, and 12% at 5 to 8 m. The house world finds all of them within 1.5 m and none beyond. Its guessed miss rate of 0.2 compares with a measured miss rate of about 0.65 within 1.5 m.
- Result: a camera at 0.3 m found 84 of the 841 small objects within 1.5 m, and a camera at 1 m found 289. Table and counter tops hide them from a low camera.
- Result: objects under 0.1 m, such as a watch or a credit card, were found 23 times in 732.
- Failure: the usual output of OWLv2 gives each box only its top kind, and it called a wine bottle, a kettle, and an apple "soap bottle". One score for each kind raised the AP50 from 0.336 to 0.392 on 25 houses, and the found share within 1.5 m from 30% to 32%.
- Failure: the first YOLO-World run gave the same box for every kind (AP50 0.005), because a class change after the first prediction did not reach the predictor. A direct call of the network with cached text features fixed it, at 26 ms for each pass.
- Failure: after each AI2-THOR run, the WSLg display reports 640 by 480 pixels for a short time, and AI2-THOR refuses to start. The render script now waits for the display. The AI2-THOR agent body blocked the extra cameras, so it moves 30 m outside the house.
- Review: a fresh review subagent found no bug that changes a number. It found that the record did not say which boxes are not false detections. The record now says it.
- Cost: no paid call.
- Next: the house world gets a chance to find an object for each distance band instead of the 1.5 m rule, when the camera height of the car is known. That changes every eval number.

![A rendered frame with OWLv2 boxes, and the share of small objects that one look finds by distance](images/detector-range-owlv2.png)

## 2026-11-29 A smaller agent package with the same behavior

- Change: both designs run the model with one `run_model` function, the rated design holds the car, the target, and the checked things in one `Planner`, and three exports that no caller imports are gone. `packages/agent` went from 777 to 743 lines.
- Check: 93 scripted scenarios gave the same trials before and after the change, with 0 differences.
- No picture: the change has no visible result.

## 2026-11-29 A replay viewer for result files

- New: `scripts/export_replay.py` adds the house geometry to an `--out` file and cuts each trial into steps: start, drive, look, and end. `viewer/replay.html` is one static page with no library. It plays one search on the floor plan and marks the messages of the model that caused each step.
- Check: the script wrote replay files for the 10 `--out` files of the paid runs of 28 November 2026 with no error: 1,792 trials, 224 of them model trials of the loop design.
- Check: headless Edge showed the page at 1440 px in light and dark, and at 390 px with no side scroll. Play moved the car through the steps of a trial from the `--faults` run.
- Failure: the first version drew a moved target at its old place. A test now checks that each moved target is drawn at its new place.

![The replay viewer with a model trial: the floor plan with the path and a look, and the messages of the model next to it](images/replay-viewer.png)

## 2026-11-29 Both designs on the test houses

- Run: the first 30 tasks of the test houses (`test.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1 --max-tasks 30`), 3 trials each, Claude Haiku 4.5, at commit `4e429cb`. Four conditions: the furniture list, rooms only, failures on, and find again with memory and moved targets (25 of the 30 tasks have a find-again task, and 12 of them moved). No agent change used these houses before.
- SPL, nearest room first / loop design / rated design: furniture list 0.362 / 0.435 / 0.434, rooms only 0.275 / 0.446 / 0.364, failures on 0.230 / 0.342 / 0.336, find again 0.379 / 0.473 / 0.507.
- Paired 95% intervals per task: in rooms only, the loop design beat the rated design by 0.082 (+0.006 to +0.159). With failures on and in rooms only, both designs beat nearest room first, and the interval does not include 0. In find again, the rated design beat it by 0.128 (+0.017 to +0.239). With the furniture list, the gain over nearest room first was +0.073 for both, and the interval includes 0 (-0.015 to +0.165).
- Found: the loop design found the target in 100%, 100%, 88.9%, and 93.3% of the trials, and the rated design in 96.7%, 96.7%, 72.2%, and 100%. With failures on, the loop design found more, by 0.167 (+0.044 to +0.289). No trial reported a false thing.
- Failure: the rated design gave up in all 3 trials of one task, in each condition without failures: a pen on a dresser in test house 5. The first look saw the dresser 1.30 m away, so the design marked the dresser as checked. The pen is 1.63 m from that look, so the look did not see it, and the car never drove to the dresser.
- Failure: with failures on, the rated design gave up in 25 of 90 trials, and 24 of them met a missed look. The design never goes back to a place, so one missed look ends the search for that place. It found 72.2%, about the same as the perfect searcher, which drives once (73.3%).
- Failure: on the 12 moved find-again tasks, memory took the loop design to an SPL of 0.171, below nearest room first (0.339, interval of the difference -0.266 to -0.077). It gave up in 5 of its 36 trials, after it looked from 1.78 m to 2.80 m from the target.
- Cost for each trial: 2.14, 2.01, 3.67, and 2.64 US cents for the loop design, and 0.32, 0.21, 0.32, and 0.32 for the rated design. The eight runs cost US$10.02.

![SPL and found share of nearest room first and both designs in four conditions on the test houses, and the cost for each trial](images/test-houses-eval.png)

## 2026-11-29 A memory that is wrong

- New: `--moved`. In about half of the find-again tasks, each thing of the target kind that the tour saw moves to one piece of furniture in another room before the second search. So the memory can be wrong.
- Run: the same 32 find-again tasks from the first 40 training tasks, 1 trial each, Claude Haiku 4.5, both designs with and without memory. 12 of the 32 tasks moved.
- Result: on the 20 not-moved tasks, memory raised the SPL of the loop design from 0.393 to 0.563 (95% interval of the change per task +0.079 to +0.269) and of the rated design from 0.390 to 0.555 (+0.072 to +0.267).
- Result: on the 12 moved tasks, memory lowered the SPL of the loop design from 0.318 to 0.211 (-0.255 to +0.018) and of the rated design from 0.292 to 0.217 (-0.180 to +0.011). Each design was worse with memory on 7 of the 12. Both intervals include 0, so 12 tasks with 1 trial do not prove the loss.
- On all 32 tasks, memory still gave a higher mean SPL: 0.431 against 0.365 for the loop design and 0.428 against 0.353 for the rated design. Both intervals include 0.
- Each of the 128 trials found the target.
- Cost: US$1.94.

![SPL of both designs with and without memory, on the not-moved and the moved tasks](images/moved-eval.png)

## 2026-11-29 A memory of an earlier search

- New: find-again tasks. A fixed tour, nearest room first, searches for one thing and remembers each small thing that its looks saw. From where the tour ended, the car searches for a second thing that the tour saw. With `--memory`, the two designs get the sightings of the target kind. The loop design reads them in the first message, and the rated design drives to them first. The baselines never get them.
- Review: a fresh review subagent found no correctness bug. It noted one effect with failures on: one missed look at a sighting marks the nearby furniture as checked, so the rated design can skip the real place.
- Run: 32 find-again tasks from the first 40 training tasks, 1 trial each, Claude Haiku 4.5, failures off.
- Result: memory raised the SPL of the loop design from 0.384 to 0.638 (95% interval of the change per task +0.158 to +0.354) and of the rated design from 0.438 to 0.637 (+0.115 to +0.286). The mean path fell from 32.2 m and 28.1 m to 7.9 m for both. The loop design used 4.4 model calls instead of 10.9.
- Failure: without memory, the loop design did not find the target in 2 of 32 trials.
- Limit: nothing moves between the two searches, so the memory is always right, and the gain is an upper bound.
- Cost: US$1.51. The second budget of US$10 ended at US$7.87 spent. The owner then gave US$20 for the work of the night.

![SPL and mean path of the baselines and of both designs with and without memory](images/memory-eval.png)

## 2026-11-28 Both designs check a detection and try a failed drive again

- Change: a thing counts as found only when two looks returned it. The loop design's `report_found` refuses a thing that one look returned, and the rated design looks up to 3 times from one place. After a blocked drive or a timeout, both designs try the same place once more. The text for a blocked drive now says that a second try can work.
- Run with failures on, the same 20 training tasks, 2 trials each: the loop design found 37 of 40 (before 27), with 1 false find (before 9) and an SPL of 0.404 (before 0.349). The rated design found 36 of 40 (before 31), with 0 false finds (before 5) and an SPL of 0.467 (before 0.384).
- Task by task, the found rate of the loop design rose by 0.250, with a 95% interval of +0.100 to +0.425. The loop design tried a blocked drive again 9 of 14 times. Before, it did 0 of 14.
- Run with failures off, 1 trial: the loop design found 20 of 20 with an SPL of 0.483 (before 0.508), and the rated design 20 of 20 with 0.538 (before 0.551). Both differences are inside the noise.
- Cost: the loop design uses 13.8 model calls for each trial with failures, against 9.2 before. The four runs cost US$2.05. Total of the new US$10: US$6.36.
- Result: both changes stay.

![Found, false find, and SPL with failures on, before and after the change, for both designs](images/recovery-eval.png)

## 2026-11-28 Both designs with failures on

- Run: `--faults` on the first 20 training tasks, 2 trials each, Claude Haiku 4.5, with the furniture list. A drive is blocked one time with a chance of 10% and stops halfway with 10%. A look misses the target with 20% and shows a false target with 5%.
- Result: the loop design found the target in 27 of 40 trials (SPL 0.349) and reported a false thing in 9. The rated design found it in 31 of 40 (SPL 0.384) and reported a false thing in 5. Nearest room first found 24 of 40, and the perfect searcher 30 of 40.
- Failure: neither design checks a detection before it reports it. The loop design made 9 false finds after 10 false targets, and the rated design 5 after 6.
- Failure: the loop design never tried a blocked drive again, 0 of 14 times. The tool text says "no free path goes there", so the model takes the block as permanent.
- Cost: US$1.06. Total of the new US$10: US$4.32.
- Next: a check look before each report, and one more try after a failed drive, in both designs. Then the same run again.

![Found, false find, and SPL with failures on for nearest room first, the perfect searcher, and the two designs](images/failures-eval.png)

## 2026-11-28 A search with rooms only, and failures in the simulator

- New: a look now returns each piece of furniture in the room of the car, at any distance. Small objects keep the 1.5 m rule. A new condition, `--condition rooms`, gives the car the rooms and the doors but no furniture. Both designs and the two simple baselines work in both conditions. With the furniture list, the baselines give the same numbers as before.
- Review: a fresh review subagent found no false success and no endless loop. It found that the rated design forgot furniture that an earlier look had seen up close, and drove back to it. I fixed it, and a test now fails without the fix.
- Run: both designs in both conditions on the first 20 training tasks, 3 trials each, Claude Haiku 4.5. With the furniture list: loop design 59 of 60 found, SPL 0.508, US$0.0200 for each trial; rated design 60 of 60, SPL 0.551, US$0.0034. With rooms only: loop design 58 of 60, SPL 0.491, US$0.0199; rated design 60 of 60, SPL 0.422, US$0.0021. Nearest room first got 0.297 and 0.213.
- Result: without the furniture list, the loop design kept its SPL (−0.016, 95% interval −0.054 to +0.023), and the rated design lost it (−0.129, interval −0.219 to −0.041). The rated design rates only rooms, and in a room it visits the furniture nearest first.
- Failure: the loop design gave up 3 times on one task, the paper towel roll in house 1. It drove to each room by name, looked from the middle, and never drove to the furniture. A look from the middle of a room sees small things only within 1.5 m. This happened once also with the furniture list, because `go_to` now accepts room names. The loop design with the furniture list fell from 0.548 to 0.508 (interval −0.094 to +0.003).
- Failure: my budget script read the cost of the first run as "1.1944." with a period, so it stopped after one run. I fixed the pattern and ran the other three.
- New: failures in the simulator, off by default, with `--faults`: a drive can be blocked one time or stop halfway, and a look can miss the target or report a false one. With failures off, every number on the sample file is the same. A phantom keeps 1.0 m from each real target, because the first version could put a phantom on the furniture of the real target, and the grader would call that a success.
- Cost: US$2.73 for the four runs. Total of the new US$10: US$3.26.
- Not done: the eval with failures on.

![SPL of the two baselines and the two designs, with the furniture list and with rooms only, and the cost for each trial](images/rooms-only-eval.png)

## 2026-11-28 The model rates the furniture once, and code chooses each drive

- New: a second design, the rated agent (decision 0028). One model call rates each piece of furniture from 0 to 10 for the target. Then code chooses each drive by (rating + 0.5) / (distance + 1 m) and looks after each drive, until a look returns the target. `--design rated` runs it, and `uv run poe sweep` replays the recorded ratings with other planner values, with no model.
- Training tasks (the same 20 as the entry below, 3 trials): 60 of 60 successes, an SPL of 0.538, a mean path of 14.6 m, 1.0 model call, and US$0.0034 for each trial. The first design got 0.548 with 6.07 calls and US$0.0141. The run cost US$0.2039.
- Validation tasks (the 30 of the first eval, 3 trials): 90 of 90 successes, an SPL of 0.514, a mean path of 13.7 m, and US$0.0036 for each trial. The first design got 0.505, a mean path of 20.6 m, and US$0.0171. The run cost US$0.3250.
- Task by task, the difference in SPL was −0.010 on the training tasks (95% bootstrap interval −0.056 to +0.037) and +0.009 on the validation tasks (−0.041 to +0.057). So the SPL is the same within the noise, at about a quarter of the cost.
- The longest path changed in both directions: 95.2 m against 67.6 m on the training tasks, and 114.3 m against 329.6 m on the validation tasks.
- Failure of a tuning step: the sweep on the training ratings found "ratings only" best, with an SPL of 0.563. On the validation ratings it gave 0.481, below the default with 0.514. The best of 30 settings on 20 tasks was noise, so the defaults stay. "Distance only" gave 0.337 and 0.381.
- Both designs stay. The first design can use what a look shows, and the rated design is cheaper.
- Cost of this budget: US$0.53 of the new US$10, from the token counts and the list price.
- Not done: a learning page for the rated agent, the "rooms only" condition, and a run on the test houses.

![Left: the SPL of each of the 30 validation tasks for both designs. Middle: the mean SPL on the training and validation tasks. Right: the cost for each trial](images/rated-design-eval.png)

## 2026-11-28 An agent change that made the path longer

- The idea: in the first eval, 13 of 90 model trials went back into a room that they had left, and these trials hold 75% of the extra path of the model agent. The model has the coordinates of the furniture, but it did not compute distances. So after each look, the tool result listed the 8 nearest pieces of furniture that no look had returned yet, with straight-line distances, and the prompt pointed at the list (commit 32cef5e).
- Tuning set: decision 0017 says that I tune on the training houses. I downloaded `train.jsonl.gz` and `test.jsonl.gz` from the ProcTHOR-10K repository, and their SHA-256 hashes match the repository. Both runs used the same 20 training tasks: `--houses 200 --tasks-per-house 3 --seed 1 --max-tasks 20 --trials 3`, with Claude Haiku 4.5.
- Before the change: 60 of 60 successes, an SPL of 0.548, a mean path of 13.6 m, 6.07 model calls, and US$0.0141 for each trial. The run cost US$0.85.
- With the list: 60 of 60 successes, an SPL of 0.498, a mean path of 16.3 m, 7.20 model calls, and US$0.0187 for each trial. The run cost US$1.12.
- Task by task, the SPL with the list was lower on 11 tasks, higher on 3, and the same on 6. The mean change was −0.049, with a 95% bootstrap interval of −0.079 to −0.022.
- Why: the model followed the list. 65 of its 156 drives went to the first place on the list. In one trial it drove to 10 places for a statue, 51.9 m, where the same trial took 16.7 m before the change. The list pulled the model toward "nearest first" and away from the likely places.
- Result: I reverted the change. Decision 0027 records the try and the numbers. The next try must combine the likelihood and the distance in code, as decision 0016 plans.
- Cost of this session: US$0.0152 for a test search, US$1.5363 for the first eval, and US$0.8478 and US$1.1231 for these two runs. That is US$3.52 in total, from the token counts and the list price.
- New check: the search agent lesson shows the description of `go_to` and an example search that a script makes from the code. No test compared them since the lesson became shorter. A new test fails when the page differs from what the script makes.
- Not done: Claude Haiku 5.5. AWS closed the quota request at 00:48 UTC on 29 November 2026, the quota is still 0, and a test call returned "anthropic.claude-haiku-5-5 is not available for this account".

![Left: one task with the 16.7 m path before the change and the 51.9 m path with the list. Right: the SPL of each of the 20 training tasks before and with the list](images/nearest-furniture-list-eval.png)

## 2026-11-28 The first eval with a real model

- Run: `uv run python -m car_evals val.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1 --max-tasks 30 --trials 3 --agent global.anthropic.claude-haiku-4-5-20251001-v1:0 --max-cost 9.50`. It ran 30 tasks in 10 houses of the ProcTHOR-10K validation file, 3 trials for each task, on Amazon Bedrock in `us-west-2`. It took 11 min 50 s.
- Result: the model agent found the target in 90 of 90 trials, with a pass^k of 100.0% and no false find. Its SPL was 0.505. Nearest room first got 0.312, random room order 0.289, and the perfect searcher 1.000. Each baseline also succeeded in each trial.
- The model drove less and looked less: a mean of 20.6 m and 3.4 looks for each trial. Nearest room first drove 26.5 m with 9.1 looks. It goes first to the furniture where the target is likely. In the first test search, it looked for a remote control at the two TV stands, and the remote control was at the second one.
- Task by task, the model agent had a higher SPL than nearest room first on 20 of 30 tasks, a lower SPL on 7, and the same SPL on 3. The mean difference was 0.194. A bootstrap over the 30 tasks, with 10,000 samples, gives a 95% interval of 0.095 to 0.289.
- Repeats: the SPL of the model agent was 0.511, 0.485, and 0.520 in the trials 1, 2, and 3. It drove the same path in all 3 trials on 21 of the 30 tasks.
- Cost: the command measured US$1.5363 for 90 trials, a mean of US$0.0171 for each trial. A test search of 1 task before the run measured US$0.0152. These numbers come from the token counts and the list price. I have not compared them with the AWS bill. A trial used a median of 4 model calls and a mean of 17,533 input tokens.
- Failure: one trial used 60 model calls, 311,011 input tokens, and US$0.1131, which is 7.4% of the cost of the run. It searched by kind of furniture across the whole house. After one toilet, it went to each sink, then each dresser, each bed, each sofa, each TV stand, each dining table, each garbage can, and the other toilets. It drove 329.6 m, and the shortest path was 24.8 m (SPL 0.075). The soap bar was at the toilet of Bathroom_3. The car had been in that room on its fourth drive, at the sink, 4.8 m from the toilet. The picture shows this trial. Nearest room first drove 121.4 m on the same task.
- Limit of the result: each searcher succeeded in each trial, so the success rate and pass^k do not separate them on these tasks. Only SPL and the path do. The tasks give the furniture of each room to each searcher.
- Not the final test set: decision 0017 says that I report final numbers only from the test houses, and that I tune on the training houses. This run is the first measurement, on the validation houses. The test file is not on this PC yet.
- Not the planned model: the quota for Claude Haiku 5.5 in `us-west-2` is still 0 tokens for each minute. A quota request for 10,000,001 tokens for each minute is open since 28 November 2026. The API refuses a request at or below the AWS default of 10,000,000.
- Failure: the first call from Python on this PC failed with "Using the login credential provider requires an additional dependency", because boto3 needs `botocore[crt]` to read an `aws login` session. I did not add that dependency. An AWS profile on this PC gets the credentials from the AWS CLI with `credential_process`, and the run used `AWS_PROFILE` with that profile.
- Cause found for the check that failed one time in the entry below: `uv run poe check` returns exit code 1 each time its output goes to the null device, with `> /dev/null`. The step `lint-imports` then writes its progress spinner with the Windows code page cp1252, and that code page has no such characters (`UnicodeEncodeError`). With the output on a terminal or in a file, the step passes. The step now runs with `PYTHONIOENCODING=utf-8`, and two runs to the null device passed.
- Not done: a run with Claude Haiku 5.5, a run on the test houses, and the "rooms only" condition of decision 0021.

![Left: a floor plan with the 329.6 m path of the longest model search and the 121.4 m path of nearest room first. Right: success, pass^k, and SPL of the four searchers](images/first-model-eval.png)

## 2026-11-28 Each task runs several times, and the table shows pass^k

- New in `packages/evals`: `--trials N` runs each task N times for each searcher. The table has a new column `pass^k`, the share of tasks where each trial of a searcher is a success. Decision 0025 records the choices.
- Run: `uv run python -m car_evals packages/sim/tests/data/procthor_sample.jsonl --trials 3`, with the baselines only and no model. It ran 9 tasks in 3 houses, 27 trials for each searcher.
- Result: random room order has a success rate of 100.0%, a pass^k of 100.0%, an SPL of 0.294, and a mean path of 57.6 m. Nearest room first has 100.0%, 100.0%, 0.333, and 31.9 m. The perfect searcher has 100.0%, 100.0%, 1.000, and 8.8 m.
- Repeat 0 is the same as before: I compared each trial of repeat 0 with a run of the old code, and 27 of 27 trial records were equal. So the SPL of 0.311, 0.333, and 1.000 on the sample with 1 trial does not change.
- Only random room order changes from repeat to repeat. Its SPL was 0.311, 0.264, and 0.306 in the repeats 0, 1, and 2, and it drove a different path in 6 of the 9 tasks. The other two baselines drove the same path in each repeat.
- Run time on this PC: 4.2 s with 1 trial and 8.7 s with 3 trials, two measurements each. So one set of 9 tasks takes about 2.3 s, and the start of the command takes about 1.9 s.
- pass^k equals the success rate in this run, because each trial succeeded. It shows a difference only for a searcher that fails some trials of a task.
- The checks pass with 246 tests. One run of `uv run poe check` stopped with exit code 1, and I did not save its output. The next three runs passed with no change to the code.
- Not done: the first eval numbers with a real model and 3 trials. No model was called for this entry.
- No picture: the result is three rows with 100% in each rate, and the numbers above give all of it.

## 2026-11-23 The first search with a real model

- Run: one task of the sample file, `--max-tasks 1`, with Claude Haiku 4.5 on Amazon Bedrock, model id `global.anthropic.claude-haiku-4-5-20251001-v1:0`. The agent found the target: success, an SPL of 0.500, 2.6 m of path, 2 looks, 4 model calls, 5,794 input tokens, 322 output tokens, and an estimated cost of US$0.0074. The two normal baselines also got an SPL of 0.500 with 2.6 m on this task, and the perfect searcher drove 1.3 m.
- This is one trial of one task. It shows that the harness works with a real model. It is not an eval result.
- Not the planned model: the account quota for Claude Haiku 5.5 was 0 tokens for each minute, and the AWS default is 10,000,000. AWS answered each call with "anthropic.claude-haiku-5-5 is not available for this account". I sent a quota request. Claude Haiku 4.5 had a quota of 5,000,000 tokens for each minute, so I used it. Its list price is 10 times the price of Claude Haiku 5.5.
- Failure: the first call got "Authentication failed: Please make sure your API Key is valid". The short-term API key was made in `us-west-2`, and boto3 took `us-east-2` from the AWS config file of the PC. `AWS_DEFAULT_REGION=us-west-2` corrected it. The command now prints the Region.
- Failure: with Claude Haiku 4.5, the first model call worked and the car drove 2.6 m. Then AWS refused the second call, because the Anthropic use case form was not submitted. That search ended with the stop value `error` after 1,285 input tokens and 139 output tokens. The run after the form worked.
- Each failed model call became the stop value `error`, the three baselines still printed, and the command printed the first error text. No run stopped with a stack trace.
- New: `--show` prints each message of the model agent while it runs. In the first good run I saw only the table. Decision 0024 records the choice.
- The checks pass with 237 tests.
- Not done: a run with Claude Haiku 5.5, more than one task, and 3 to 5 trials for each task. I have not compared the cost estimate with the AWS bill.
- No picture: the run was on another PC, and its result file with the path of the car is not on this PC.

## 2026-11-23 The first search agent on Strands Agents, with a scripted model

- New in `packages/agent`: the search agent on Strands Agents 1.65.0. It has six files and 435 lines: a table of names, the system prompt, four tools, the search function with its limits, and a scripted model. Decision 0023 records the choices.
- Change of plan: the loop study is not built. I stopped the loop assignment and asked for the Strands agent directly. The assignment file is removed.
- Not run with a real model: this PC has no AWS credentials. No eval number with a model exists.
- Run: one scripted search in house 2 of the sample file. The task is to find the coffee machine from the bed in bedroom 1. The script drives to the dining table, looks, drives to the counter top, looks, and reports `CoffeeMachine_1`. The car drove 9.2 m in 43.4 s of simulated time, with 5 model calls, and the grader calls it a success. A script chose the tool calls, so this shows that the harness works. It does not show how a model searches.
- New in `packages/evals`: `--agent` adds the model agent as a fourth entrant. The table has four new columns: model calls, input tokens, output tokens, and cost. The three baselines print the same numbers on the sample file as before: an SPL of 0.311, 0.333, and 1.000 on 9 tasks.
- Failure: a review subagent found that a report of the wrong thing was a success. The report held only a position, and the grader checked that a target was within 0.5 m. A scripted report of the sofa under the remote control got a success. Another kind of thing lies within 0.5 m of the target in 9 of the 9 sample tasks. A report now holds the kind and the position, and the grader checks both.
- Failure: one error from the model ended a full eval run with no table. A search now ends with the stop value `error`, and the run continues.
- Failure: the first cost guard used the input price, and an output token costs 5 times more. The guard now uses the output price. The first cost code also priced a cache read for Claude Sonnet 5.5 at US$0.20 for each million tokens, and the list price is US$0.10.
- Failure: three mutations of the agent passed all tests: no end check in `give_up`, no end check in `look_around`, and the default tool executor, which runs tools at the same time. Each one now fails a test.
- Failure: with all sockets blocked, each Strands test failed on Windows and 21 tests failed on Ubuntu, because asyncio joins two local sockets. The tests may now connect to 127.0.0.1 only, and a new test proves that a connect to another host is blocked.
- Removed: the old tools of the fake world, `RobotTools` and `PlaceRegistry`. The new agent replaces them.
- New learning page: `docs/learn/search-agent.html` shows each file of the agent in full, with notes. `scripts/fill_search_agent_page.py` copies the code into the page, and a new test fails when the page and the code differ.
- The checks pass with 225 tests.
- Not done: a run with a real model, the first eval numbers with a model, and 3 to 5 trials for each task.

![A floor plan with the path of the car from a bedroom to the kitchen, two look circles, and a star at the coffee machine](images/scripted-search-coffee-machine.png)

## 2026-11-23 Stage 2 starts with an assignment, and two changes of plan

- I answered Part 1 of `docs/learn/agent-loop-assignment.md`, the tools of the agent. My answer has four tools: `pose`, `go_to`, `look_around`, and a tool that ends the search.
- Failure: my first end tool returned "success" or "false find" to the model. The review found it. That is the verdict of the grader, and a model that gets it can report again until it gets a success.
- Change of plan: a second eval condition, "rooms only", comes in stage 3. The car gets no furniture list and finds the furniture with its looks. Decision 0021 records it.
- Change of plan: a coding agent writes all of `packages/agent`, also the loop study, the system prompt, and the tool descriptions. My assignment answers are for learning only. Decision 0022 records it.
- Not done: Parts 2 to 4 of the assignment. No agent code exists, and no model was called.
- No picture: this entry is a plan, and nothing was built.

## 2026-11-22 The first eval numbers, with no model

- New package `packages/evals`, `car_evals`: the search task, the grader, three baselines with no model, and the eval runner. Decision 0020 records the choices.
- I gave the task type and the grader to a coding agent, against the list of decision 0015. The reason was to finish stage 1. The learning page shows both.
- Run: `uv run python -m car_evals val.jsonl.gz --houses 200 --tasks-per-house 3 --seed 1`. It made 597 tasks in 200 houses and took 175 seconds.
- Result: random room order has a success rate of 99.5% and an SPL of 0.310, with a mean path of 32.2 m. Nearest room first has 99.5% and 0.316, with 23.3 m. The perfect searcher has 100% and 1.000, with 5.3 m.
- Finding: the SPL of the two baselines is almost the same, but the mean path of nearest room first is 28% shorter. Nearest room first drove a shorter path in 223 tasks and a longer path in 140 tasks.
- Failure: the two baselines failed in the same 3 tasks. The target lies on a counter top, 1.35 m or 1.46 m from its centre, and one look at the counter top does not return it.
- Failure: a review subagent found that my first grader gave a success and an SPL of 1.0 to a searcher that reported the centre of a table from its map, with no drive and no look. A report now counts only when the car looked from a cell that has the target in view.
- Failure: the same review found that the random baseline took its room order from the same random numbers that made the start cell of the task. The searcher now has its own numbers. In the second run, the SPL of random room order changed from 0.301 to 0.310. The other two rows did not change.
- Failure: the review also found a division by zero for a task whose target is in view at the start, and a replay frame that could read a step before the first one. Both are corrected, and the first has a test.
- Known gap: the replay on the learning page shows one fixed task. It cannot open a results file.
- Known gap: the baselines stop at each chair and each fridge. The run used the validation houses, and each task ran one time. Decision 0020 lists what is not built.
- New in `packages/sim`: `HouseWorld.look_steps` records where the car looked, and `NavGrid.centres` gives each free cell.
- The learning page `docs/learn/house-world.html` has a new part 10 with the task, the grader, the baselines, the runner, the results, and a 2D replay of one task. A learning page now has a limit of 400 words for each section, in place of 1,800 words for the page.
- The checks pass with 212 tests.
- Stage 1 is done: the house world, the 2D replay, three search programs with no model, and the eval runner.

![A floor plan with the paths of three searchers to a laptop, and a bar chart of the mean path of each searcher](images/baselines-first-results.png)

## 2026-11-21 The car drives and looks in the house world

- New code in `packages/sim`: `HouseWorld` puts a car in a house. `go_to` follows the shortest path over the grid cells. `look_around` returns the objects within 1.5 m that no wall hides. Decision 0019 records the design.
- New in `packages/core`: the port `Observer`, the `Detection` type, and a height for each object.
- Result on the 1,000 houses of the validation file: one look takes 0.10 ms at the median, and one drive takes 4.5 ms. Each of the 38,341 objects that furniture holds in the open is in view from at least one free cell.
- Check against the 3D simulator: AI2-THOR 5.0.0 reported what it sees from 180 positions in 6 houses. It also sees 474 of the 499 objects that my look returns, which is 95%. It sees no object where my rule says that a wall blocks the line.
- Failure first: the first version returned objects that are in the drawers of a dresser. AI2-THOR saw only 23 of 39 such pairs. The house record gives the height of each object, and all 16 missed objects were below the top of the dresser. The loader now keeps the height, and a look hides an object in a drawer. After this, the agreement rose from 92% to 95%.
- Failure: my first measurement script did not finish in 10 minutes. It checked every object from every cell. The second version checks one object at a time and takes 173 seconds for 1,000 houses.
- Failure: a review subagent found two defects. A drive with a time limit equal to its drive time could time out: 519 of 15,534 such drives in 200 houses. The dresser rule hid 91 flat objects that lie on top of one dresser model. Both are corrected, and each has a test. The review also named three weak tests, which are now stronger.
- Known gap: AI2-THOR sees 213 pairs that my look does not return. For all of them the centre of the object is more than 1.5 m away. Most are large furniture.
- Known gap: the look makes no mistakes, and furniture does not block it. I found the dresser rule on 6 houses and checked it on the same 6 houses.
- New learning page: `docs/learn/house-world.html`, a short lecture with a floor plan to try. It shows what the code does inside one call, and who calls the house world: a test, a baseline, the model agent, and the eval runner. Its numbers and its look results come from the Python code. A new test keeps each learning page in the lecture form: purpose, idea, how it works, under the hood, ways to run, examples, hands-on, quiz. The test also limits a page to 6 list items, so the page explains in sentences.
- The checks pass with 162 tests.
- Not done in stage 1: the three baselines, the eval runner, and the 2D replay.

![A floor plan with the path of the car, four look areas, and the objects that the looks returned](images/house-world-drive-and-look.png)

## 2026-11-21 Stage 1 starts: the house model and the path grid

- New code: the house types in `packages/core`, and in `packages/sim` the loader for ProcTHOR house records and a grid of 0.25 m cells that gives path lengths. Decision 0018 records the design.
- Result: all 1,000 houses of the validation file load in 0.6 seconds. Each room can be reached in 1,000 of 1,000 houses. The grid of one house builds in 1 ms at the median.
- Failure first: in the first run, one room could not be reached in 3 of the 1,000 houses. A wall ran exactly through a line of cell centres, and no step crossed the door there. The crossing rule is corrected and a test holds the case.
- Door positions: the house record does not say from which end of a wall a door hole is measured. A comparison with AI2-THOR for 30 doors settled it: one rule matched 30 of 30, and the other three matched 19, 15, and 4.
- Known gap: the grid ignores furniture. For one house of 7 rooms it has 1,951 free cells, and AI2-THOR reports 1,083 positions that its agent can reach.
- The checks pass with 111 tests. A review subagent found no correctness defect and three weak tests, which are now stronger.
- The picture below is drawn from the real data structures: the rooms, the openings, the objects, and the distances of the grid.
- The project map is now one short page of notes, `docs/learn/project-map.html`: the five layers, the main idea, the nine stages, and ten words. The first long version took too long to copy by hand. The car software page, `docs/learn/robot-software-map.html`, is again a page of its own for stages 6 and 7.
- Not done in stage 1: the car in the house, the `look_around` result, the three baselines, the eval runner, and the 2D replay.

![A floor plan of a house with coloured grid cells, orange openings, and a red path](images/house-grid-distances.png)

## 2026-11-21 Audit, a new plan, and the 3D simulator test

- Audit of the repository: it had 93 lines of agent code and 378 lines of repository rule tests. No model was called anywhere, and no eval existed. The old roadmap put the search task on the real car on 7 February 2027.
- New plan: the agent and its evals come first, in simulation. The order of work is in `README.md`, with no dates. Decisions 0012 to 0017 record the choices.
- Decisions 0002 and 0007 are replaced: the car is a kit, and I design only the shell.
- I now write the parts where the behaviour of the agent lives. Decision 0015 has the list.
- The ProcTHOR-10K house data loads in plain Python with no simulator. The file `val.jsonl.gz` has 5.1 MB. The first 200 houses have 1 to 10 rooms and 93 object types.
- AI2-THOR 5.0.0 ran in WSL2 with a ProcTHOR house of 7 rooms. Failure first: the default run drew on the CPU (`llvmpipe`) and reached 1.4 steps per second. With `GALLIUM_DRIVER=d3d12` and `MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA`, the renderer was the RTX 4070 and the rate was 15.5 steps per second.
- WSL2 has no Vulkan driver for the NVIDIA card. The headless mode of AI2-THOR needs Vulkan, so the rendered level uses the window mode.
- The repository had no remote and one commit. The work of two days is now committed. A private GitHub repository is the next step for the backup.
- The cap for model calls is US$50 for each month.
- The session start hook, `scripts/claude_session_start.py`, now offers poteto mode and does not require it. Decision 0011 has the reason.
- Not done: no part of the new plan is built. The cost estimate of about US$5 for one full eval run on Claude Haiku 5.5 and about US$90 on Claude Sonnet 5.5 is an estimate from 600 searches at 60,000 input tokens each. It is not a measurement.

![The first camera frame from AI2-THOR: a dining table with chairs in a ProcTHOR house](images/ai2thor-first-frame.png)

## 2026-11-21 ROS 2 runs, and the first simulated drive

- `scripts/setup-ros.sh` installed ROS 2 Jazzy, Gazebo, Nav2, and SLAM Toolbox in Ubuntu 24.04 on WSL2: 399 packages, 707 MB.
- `scripts/verify-ros.sh` passed. A listener node received messages from a talker node.
- The Nav2 demo simulation ran with 32 nodes. The simulated lidar sent 10.2 scans per second. Gazebo ran at 99.95% of real time.
- Failure: the first drive goal failed with the Nav2 error `START_OUTSIDE_MAP`. The start position was in simulator coordinates (x = -8), but the map has its own origin and starts at x = -7.14. With the start position (0, 0) on the map, the goal worked.
- Result: for a goal 2 m ahead, the robot stopped at 1.77 m. The goal tolerance is 0.25 m, so Nav2 reported success.
- Change of plan: learning now uses small interactive pages in `docs/learn/`. The showcase website comes when the project is finished, so the website folder was removed. Decision 0010 records this.
- Decision 0007 was revised: a coding agent writes the motor firmware, because the owner writes no code.

![The first Gazebo window, with six shapes on a grid floor](images/gazebo-shapes.png)

## 2026-11-20 Plan before parts

- Scope: a car that takes spoken commands, drives on a map of the home, and searches for something, such as the dog.
- Decisions 0001 to 0007: hybrid navigation, proven parts with an own chassis, ROS 2 Jazzy, a fake world for tests, no motor access for the agent, a cloud model with a local detector, and a proposal for the motor firmware.
- The repository was set up with tests, lint, and CI. The car code runs in a fake world without hardware.
- Expected hard parts: speech recognition on a moving robot, the search task, and odometry drift.
- No picture: this entry is a plan, and nothing was built.
