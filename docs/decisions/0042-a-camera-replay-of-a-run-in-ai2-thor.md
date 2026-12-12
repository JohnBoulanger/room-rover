# 0042 A camera replay of a run in AI2-THOR

Status: accepted. Date: 2026-12-11. Area: perception.

## Question

Stage 4 is the rendered 3D level of decision 0012. The first part I want is to watch the car drive through a rendered house, with a replay that I can scrub and record as a video. The runs of stages 2 and 3 happened in the house world, which has no images. How do I show a run of the house world as a car in a rendered house, and how does the replay app of decision 0039 show it?

## Decision

1. **A replay, not a live run.** The run stays in the house world, with its eval numbers. `perception/drive_views.py` reads a replay file of format 3, loads the same ProcTHOR house in AI2-THOR, and drives the trail again with two cameras. It calls no model and costs US$0. The agent does not see the images. That comes later in stage 4, when the detector runs in the loop.
2. **Two cameras at each shot.** The car camera stands at 0.3 m with the vertical field of view of 67 degrees of decision 0035. The chase camera stands 0.8 m behind the car and 1.3 m above the floor, aims at a point 0.6 m ahead of the car, and has a vertical field of view of 50 degrees. AI2-THOR has no car body, so the script draws a box car with a camera mast into the chase frame. It uses the depth image of the chase camera, so a wall or a piece of furniture in front of the car hides it.
3. **Shots by distance, not by time.** A drive shot is taken each 0.1 m along the trail. A look gets 24 shots, one each 15 degrees, as the car turns one circle. The app already knows, for each moment, how far the car has driven (`drivenM`), so it shows the drive shot nearest to that distance. During a look it shows the look shot nearest to 360 degrees times the share of the look that has passed. The times of the replay stay in one place, `timeline.ts`.
4. **The heading comes from the trail.** The trail holds positions, not headings. At a distance `s`, the car faces from the point 0.3 m behind to the point 0.3 m ahead on the trail. So a corner of the grid becomes a turn over about 0.6 m, not a jump of 45 or 90 degrees. At the tip of a U-turn, the chord has no length, and the car faces the way that it drives next.
5. **The chase camera stays in the rooms.** It moves in towards the car in steps of 0.05 m until the line from the car to 0.15 m beyond the camera crosses no wall (`has_clear_line`). The point that it aims at moves in by the same share, so the car keeps its place in the frame. With no room behind the car, it ends above the car. Furniture does not move it.
6. **The geometry is in `car_sim`, and the rendering is in `perception`.** `car_sim/camera_path.py` holds the shot positions, the headings, the chase camera, and the layout of `views.json`. It is plain Python with tests in CI. `perception/drive_views.py` only renders and draws the car, because AI2-THOR runs only in WSL2 (decision 0035).
7. **The app shows the views next to the map.** With `?views=<url of views.json>`, or with the button "Open camera views" and the `--out` folder, the app adds a card with the chase view above the car camera. The recorder takes `--views <folder>`, and in record mode each frame waits until both images are decoded.

## Options that lost

- **A 3D scene drawn in the browser with three.js.** It would run anywhere with no simulator, and I could see the car body. But the images would not be camera images of the house, so they would not help the perception work of stage 4, and the app would get its first framework package. I chose AI2-THOR on 11 December 2026.
- **The agent drives live in AI2-THOR.** This is the end goal of stage 4, but it needs the detection curve that decision 0035 left open, it costs model money for each run, and it runs only on my PC. A replay of the runs that I already have shows the 3D level first, at no cost.
- **Shots at fixed times, for example 30 each second.** Python would need the times of the replay, which live in TypeScript. A second copy of `timeline.ts` in Python would drift. Shots by distance need only the trail, which both sides read from the same file.
- **The agent camera of AI2-THOR.** It stands at 1.576 m (decision 0035), the eye of a person, and its body would be in the chase frame. Two third-party cameras stand in for the car, as in `render_views.py`.
- **The LoCoBot agent of AI2-THOR as the car body.** In my test on 11 December 2026, AI2-THOR 5.0.0 did not load a ProcTHOR house in the LoCoBot mode. A drawn box needs no extra asset.
- **A chase camera at 1.0 m and 1.1 m back.** In the first test it stood in a counter top, because most furniture tops are near 1 m. At 1.5 m and 1.0 m back the car was 30 to 40 pixels wide in a frame of 640 by 360. At 1.3 m, 0.8 m back, and 50 degrees, it was 68 pixels wide, but at a pitch of 55 degrees the frame showed mostly floor. Aimed 1 m ahead of the car, the pitch was 33 degrees and the room ahead showed, but near a wall the camera moved in, kept its aim, and the car left the bottom of the frame. Now the aim is 0.6 m ahead at the full distance and moves in with the camera, and a test checks that the car stays in the view at each distance.

## What I measured

All on 11 December 2026, in a cloud container with 4 CPU cores and no GPU: AI2-THOR 5.0.0 under Xvfb, drawn by the CPU.

| Check | Result |
| --- | --- |
| The full ProcTHOR house files in the container | Their Git LFS objects could not be fetched there. Later the owner uploaded the first 20 houses of the validation file, with their furniture. The rows on real houses below use them. |
| Stand-in house | Sample house 2 of `packages/sim/tests/data/procthor_sample.jsonl`, the house of the scripted demo row: its rooms, walls, and doors, with one floor material and one wall material, and no furniture. The test sample has no asset ids, so the real furniture could not be placed. It is a test of the method, not of a real house. |
| The model row of the demo (19.2 m of trail, 4 looks) | 193 drive shots and 96 look shots, 289 in all. |
| Render time | 460 s, or 0.66 shots each second, with two cameras and a depth image for each shot, at 640 by 360. Not measured on the RTX 4070. |
| Size of the views | 7.4 MB for 578 JPEG images. |
| Chase frames where less than half of the drawn car shows | 0 of 289 in the stand-in, which has no furniture. |
| Real house: row 7 of "nearest place first" on the first 20 validation houses, seed 1 (house 7, 2 rooms, 11 looks) | 611 shots in 935 s (0.74 shots each second), 35 MB. An MP4 of 1,619 frames in 229 s, 9.0 MB. |
| Real house: chase frames where less than half of the drawn car shows, row 7 | 292 of 611 (48%): 110 of 347 drive frames and 183 of 264 look frames, by a second count from the saved images that gave 293. 8 of the 11 looks stood within 0.14 m of the centre of a piece of furniture, and they hid the car in 154 of 192 frames. The two looks on open floor hid it in 0 and 5 of 24. |
| Real house: row 3 of the same run (house 3, 5 rooms, 23 looks) | 1,065 shots in 2,326 s, 58 MB, with the recorder and other scripts on the same CPU. |
| Real house: chase frames where less than half of the drawn car shows, row 3 | 715 of 1,065 (67%): 250 of 513 drive frames and 465 of 552 look frames. 20 of the 23 looks stood within 0.17 m of the centre of a piece of furniture, and they hid the car in 419 of 480 frames. The start point lies under the edge of a bed. |
| The recorder with `--views` | An MP4 of 2,794 frames (93.1 s at 30 frames each second) in 278 s, 4.2 MB. Each frame waited for both images. |
| Tests | 13 Python tests of `camera_path.py`, among them a check that no chase camera stands behind a wall in more than 1,000 positions and headings of the sample houses. 5 Vitest tests of `views.ts` on the shot list of the demo row, among them that a drive frame is never more than 0.05 m from the car. |

![The replay app at 44 s of the demo row: the chase view and the car camera in the stand-in house, the map, and the conversation](../images/rendered-drive.png)

## What this costs

- The house world drives through furniture, because its grid ignores furniture (`docs/conventions.md`). The chase view shows this. In two real houses, the car is mostly hidden in 48% and 67% of the chase frames, mostly because a searcher drives to the centre point of a piece of furniture and looks from inside it. The script counts the chase frames where less than half of the drawn car shows, and it prints that count.
- A file of views is large: two JPEG images of 640 by 360 for each shot. The views stay outside the repository, next to the replay file.
- The car body is a drawing, not a part of the scene, so it has no shadow and no reflection.
- A view of a U-turn cuts from one heading to the other, because the car on the grid has no turn in place.
- The house file must be the one that the run used. The script checks that each trail point lies in a room and each step crosses no wall, and the app checks the house number and the trail length.

## How I explain it

The run happened on a floor plan. This step drives the same path again in a 3D house and takes two photos every 10 cm: one from the car and one from behind it. The app does not need a new clock: it already knows how far the car has driven at each moment, so it shows the photo taken at that distance.

## Sources

- AI2-THOR third-party cameras, `AddThirdPartyCamera` and `UpdateThirdPartyCamera`, and the depth image: <https://ai2thor.allenai.org/ithor/documentation/>
- The camera, the field of view, and the two heights of decision 0035, and `perception/render_views.py`.
- The replay format 3 and the app of decision 0039.
