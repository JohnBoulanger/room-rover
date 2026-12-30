# 0047 A race against recorded searches in an invented home

Status: accepted. Date: 2026-12-28. Area: website.

## Question

The real car is not built, and it will not be soon. How can a visitor try the project in a browser, what do they see of the agent, and who pays for the model calls?

## Decision

1. **A race.** The visitor drives a small rover through a house and looks for a hidden dog, and the car of Claude does the same search. The first one within 1.6 m of the dog, with no wall between, wins. The app is `demo/`, in TypeScript with Three.js.
2. **Recorded searches.** The page plays a file for each search and calls no model. `scripts/record_demo_runs.py` (`uv run poe record-demo`) makes the files with the same `explore` agent, tools, and laser scan as the evals. The time is new: a car at 0.3 m/s that waits for a model takes minutes, so the app drives the recorded trail at 2 m/s.
3. **An invented home.** `demo/src/home.json` holds 11 rooms, the furniture, and 16 hiding spots. The app draws it, and `car_evals/demo_home.py` makes a `House` from it, so both cars search the same home. It is not a map of a real home.
4. **The dog is hidden from both.** Furniture hides him from the visitor and, in `DemoWorld`, from Claude. Both see him in the same room, or up to 6 m through a door, with a clear line. The demo prompt tells the model that furniture can hide things.
5. **A visitor can see more, at any time.** The home page and the end card link to three other views of the same house. "How it works" explains the project in four stops (decision 0048). "Ride with Claude" follows its car through a search, with what it says and does in plain words. It opens on the last race, or on the shortest search, in which Claude finds the dog in 8 steps. The raw text that the model read is one click away. "See like the robot" shows only what the laser scanner found.
6. **Only the searches that find the dog.** Claude Haiku 4.5 found the dog in 4 of the 16 searches, and the other 12 ended at the limit of 600,000 tokens. The game plays the 4, and the home page says that it is a search where Claude found the dog. The other 12 files stay in `demo/src/runs/`, out of the build, and the dev log has the count.
7. **A simple program can stand in.** When the home changes, a program with a few rules (`car_evals/demo_stand_in.py`) can drive the car through the same tools until Claude has searched the new home. The page says so on the end card and in the ride. The searches of Claude are in since 2026-12-30.
8. **The look.** Decision 0048 has the camera, the light, and the pixels. Each room has its own accent colour, a rug, and small things, which are in `demo/src/decor.ts` and only for the eye. No furniture has the red or the yellow of a car. Around the house is a garden with a street (`demo/src/garden.ts`), also only for the eye. The car goes the way that the visitor pushes.

This changes decision 0010 in one point: a part of the showcase comes before the real car.

## Options that lost

- **Live model calls.** Each visitor would spend money, a script could call the page many times, and the page would need a server and a key. A recorded search is a static file.
- **A Gazebo recording as the demo.** It shows the real navigation software, but a visitor can only watch a video.
- **The replay app of decision 0039.** It is a tool for me to read a run. A visitor has nothing to do in it.
- **A ProcTHOR house.** The rooms of the evals are fair for tests, but their furniture is only names and boxes, and I cannot choose good hiding spots.
- **Rules for Claude as in the evals, where furniture hides nothing.** The first version had them. Claude then saw the dog from across the room, while a visitor had to look behind the sofa.
- **All 16 searches in the race.** The first version had them. In 12 of them Claude drives for minutes and never finds the dog, and few visitors play that long.
- **Many hiding places by chance.** Most free places on the floor are in plain view. The 16 spots show from 34% of the free floor of their room on average.
- **A house all in blue.** The first build had it, so that only the cars and the dog had colour. The rooms looked alike and empty.
- **A night sky or a blueprint around the house.** I tried both in a preview. The garden makes the house look like a home.
- **A 3D view from behind the car, a painted look, and steering with left and right.** I tried them in mockups. From above and at an angle, a visitor sees the room and the furniture at once, and one push needs no practice.

- **A tour that the visitor drives on a phone.** The first build had it. The words covered the lower half of the screen, where the thumb pushes. On a phone, two buttons now do all the driving. With a keyboard, a visitor can still drive.
- **A page with the raw text of each step in front.** The first build had it, with the title "Watch Claude think". It was hard to read, and the car was small.

## What this costs

- A second home format next to ProcTHOR, and a second TypeScript project with its own lock file and CI job.
- A change to `home.json` makes all recordings old. A test compares the fingerprint of the home in each file and fails until they are made again.
- The race is not a measurement. The time is not real, the home is one, and I made the hiding spots. The evals stay the evidence, and "How it works" shows their numbers.

## How I explain it

You race the real agent, but its search is a recording, so the page costs nothing to run and nobody can spend my model budget. The recording is honest: the same agent, tools, and laser scan as in my tests, and the page says that it shows searches where Claude found the dog. It found the dog in 4 of 16.
