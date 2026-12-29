# 0047 A race against recorded searches in an invented home

Status: accepted. Date: 2026-12-28. Area: website.

## Question

The real car is not built, and it will not be soon. How can a visitor try the project in a browser, what do they see of the agent, and who pays for the model calls?

## Decision

1. **A race.** The visitor drives a small rover through a house and looks for a hidden dog, and the car of Claude does the same search. The first one within 1.6 m of the dog, with no wall between, wins. The app is `demo/`, in TypeScript with Three.js.
2. **Recorded searches.** The page plays a file for each search and calls no model. `scripts/record_demo_runs.py` (`uv run poe record-demo`) makes the files with the same `explore` agent, tools, and laser scan as the evals. The time is new: a car at 0.3 m/s that waits for a model takes minutes, so the app drives the recorded trail at 2 m/s.
3. **An invented home.** `demo/src/home.json` holds 11 rooms, the furniture, and 16 hiding spots. The app draws it, and `car_evals/demo_home.py` makes a `House` from it, so both cars search the same home. It is not a map of a real home.
4. **The dog is hidden from both.** Furniture hides him from the visitor and, in `DemoWorld`, from Claude. Both see him in the same room, or up to 6 m through a door, with a clear line. The demo prompt tells the model that furniture can hide things.
5. **A visitor can see more, at any time.** The home page and the end card link to three other views of the same house. "About this project" tells one part of the project in each room, and the car drives from room to room by itself. "Ride with Claude" follows its car through a search, with what it says and does in plain words. The raw text that the model read is one click away. "See like the robot" shows only what the laser scanner found.
6. **Failures stay.** A search that finds nothing is kept, and Claude's car gives up in the race.
7. **A simple program stands in.** Until the searches of Claude are recorded, a program with a few rules (`car_evals/demo_stand_in.py`) drives the car through the same tools. The page says so.
8. **The look.** The camera looks from above into a pale house with low walls and coloured furniture. Each room has its own accent colour, a rug, and small things, which are in `demo/src/decor.ts` and only for the eye. No furniture has the red or the yellow of a car. The scene is drawn 240 pixels high and shown in large pixels, with one pixel typeface. The small map is a grid of squares of 0.4 m, so its walls, ways, and crosses have the same look. Around the house is a garden with a street (`demo/src/garden.ts`), also only for the eye. The car goes the way that the visitor pushes.

This changes decision 0010 in one point: a part of the showcase comes before the real car.

## Options that lost

- **Live model calls.** Each visitor would spend money, a script could call the page many times, and the page would need a server and a key. A recorded search is a static file.
- **A Gazebo recording as the demo.** It shows the real navigation software, but a visitor can only watch a video.
- **The replay app of decision 0039.** It is a tool for me to read a run. A visitor has nothing to do in it.
- **A ProcTHOR house.** The rooms of the evals are fair for tests, but their furniture is only names and boxes, and I cannot choose good hiding spots.
- **Rules for Claude as in the evals, where furniture hides nothing.** The first version had them. Claude then saw the dog from across the room, while a visitor had to look behind the sofa.
- **Many hiding places by chance.** Most free places on the floor are in plain view. The 16 spots show from 34% of the free floor of their room on average.
- **A house all in blue.** The first build had it, so that only the cars and the dog had colour. The rooms looked alike and empty.
- **A night sky or a blueprint around the house.** I tried both in a preview. The garden makes the house look like a home.
- **A 3D view from behind the car, a painted look, and steering with left and right.** I tried them in mockups. From above, a visitor sees the room and the furniture at once, and one push needs no practice.

- **A tour that the visitor drives on a phone.** The first build had it. The words covered the lower half of the screen, where the thumb pushes. On a phone, two buttons now do all the driving. With a keyboard, a visitor can still drive.
- **A page with the raw text of each step in front.** The first build had it, with the title "Watch Claude think". It was hard to read, and the car was small.

## What this costs

- A second home format next to ProcTHOR, and a second TypeScript project with its own lock file and CI job.
- A change to `home.json` makes all recordings old. A test compares the fingerprint of the home in each file and fails until they are made again.
- The race is not a measurement. The time is not real, the home is one, and I made the hiding spots. The evals stay the evidence, and "About this project" shows their numbers.

## How I explain it

You race the real agent, but its search is a recording, so the page costs nothing to run and nobody can spend my model budget. The recording is honest: the same agent, tools, and laser scan as in my tests, and the failures stay in.
