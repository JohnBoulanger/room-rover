# 0036 A replay viewer for result files

Status: accepted. Date: 2026-11-29. Area: tooling.

## Question

Stage 1 plans a 2D replay in the browser. The learning page `docs/learn/house-world.html` replays one fixed task, and it cannot open a results file. How do I watch one search of a real eval: the floor plan, the path of the car, each look, and each message of the model next to the step that it caused?

## Decision

1. **A script adds the house.** An `--out` file holds the trail of each trial, but not the house. `scripts/export_replay.py` reads the house file and the `--out` file and writes one replay file: `uv run poe replay <house file> <out file> <replay file>`. For each house that the trials use, the file holds the room outlines, the openings, and the furniture with names and positions. The names come from `PlaceNames` and `first_message`, so they are the names that the agent sees in the furniture condition.
2. **A step is one action.** The script divides each trial into steps: the start, one drive, one look, or the end. For the loop design, each `go_to`, `look_around`, `report_found`, or `give_up` that succeeded makes a step. Each message of the model belongs to the step that it caused, and a message after a failed tool call stays with the step before it. The `--out` file does not say where a drive ended, so the script reads it from the text of the `go_to` result, "The car is at (x, y)". The conventions file has the tolerance. For a searcher with no model and for the rated design, a drive is the part of the trail between two looks. The rating messages of the rated design belong to the start.
3. **The script checks itself.** When the steps do not give the looks and the end of the trail of the trial, the script stops with an error. So a wrong step never reaches the page.
4. **One static page.** `viewer/replay.html` is one HTML file with no build step and no library. It opens a replay file with a file picker or by drag and drop, and it reads the file in the browser. So it works when I open it from disk, with no server. It lists the trials with the searcher, the task, the outcome, the SPL, and the path. For one trial, it draws the plan, the furniture, the start, the targets, the sightings of an earlier search, the trail, and each look with its sight range. A slider, Back, Next, and Play move through the steps. For a model trial, the messages stand next to the plan, and the messages of the current step have a blue edge. A select on a message goes to its step. The page has a light and a dark theme, and it works at a width of 390 px.
5. **A folder for tools.** The page is in `viewer/`, not in `docs/learn/`. A learning page must be a short lecture with 7 marked sections and at most 6 list items. The viewer is a tool, not a lecture. README listed a replay viewer for result files among the planned things.
6. **Links for a later website.** The page also takes `?replay=<url>&trial=<n>&step=<n>`. The showcase website can link to one step of one search with it.

## Options that lost

- **Put the house into each `--out` file.** Each trial file would grow, and the old files of the paid runs would not open. The script reads those old files.
- **Record the end of each drive in the runner.** It is more exact than the text of the `go_to` result. But it changes the `--out` format, and the files of the paid runs from 28 November 2026 do not have it.
- **A page that loads the house file itself.** A ProcTHOR training file is 53 MB of gzip, and the browser would also need the loader and the name rule again in JavaScript. Two copies of the name rule can disagree.
- **The page in `docs/learn/` with an exception to the lecture test.** That weakens a test for the learning pages, and CLAUDE.md limits notes to those four places. The viewer is not a note.
- **A chart library or a framework.** The plan is a few SVG polygons, lines, and circles. A library adds a download and a version to keep, and the page must work offline.

## What this costs

- `scripts/export_replay.py` has 249 lines. `viewer/replay.html` has 763 lines and 37 KB, with about 500 lines of JavaScript.
- A replay file is a little larger than its `--out` file. For the `--faults` run of the loop design in decision 0031, 160 trials, the `--out` file is 560,562 bytes, and the replay file is 584,543 bytes. The replay file keeps the messages as display lines and leaves out the raw transcript.
- In the rooms condition, the agent names the furniture in the order that its looks return it. The plan uses the names of the furniture condition, so a name in a message can differ from the name on the plan.
- For a searcher with no model, two drives with no look between them show as one drive step.
- The page has no automatic test. I checked it in Edge with headless screenshots, listed below.

## What the tests show

- `uv run poe check` passes with 346 tests, 337 before this change. No test calls a real model.
- `tests/test_export_replay.py` runs the eval with the scripted model on the 3 houses of the sample file, with no options, with `--faults` and 3 trials, and with `--find-again --memory`. The replay file has every trial with the same searcher, house, target, outcome, SPL, trail, and looks. It has the geometry of each house that the trials use, with the same number of rooms and openings.
- Each furniture name and position on the plan is the same as in the first message that the agent got, within 0.0051 m.
- In a model trial, the looks of the steps are the looks of the trial, the last step is the end of the trail, and each message belongs to a step. The step of a drive to Kitchen_1 holds the call `go_to(place="Kitchen_1")` and its result.
- A rated trial has the rating messages at the start, and a step at each look.
- With `--moved` (decision 0034), the plan draws each moved target at its new place, not at the place in the house file.
- A trail that the tool calls do not give stops the script with an error. An `--out` file from before the failures and the memory gets empty `faults_met` and `sightings`.
- The script wrote replay files for the 10 `--out` files of the paid runs with Claude Haiku 4.5 on 28 November 2026 (decisions 0030 to 0033), with no error: 1,792 trials, of which 224 are model trials of the loop design.
- Headless Edge showed the page at 1440 px in light and dark, and at 390 px inside a frame. At 390 px, the tables scroll inside their boxes and the page does not scroll to the side. A script gave the file picker the replay file of the `--faults` run of the loop design in decision 0031, and the page showed 160 of 160 trials and the first model trial. Play moved the car through steps 2, 4, 6, and 7. From disk, with a `file://` address, the page loads.

![The replay viewer with a model trial: the floor plan with the path and a look, and the messages of the model next to it](../images/replay-viewer.png)

Trial 95 of the `--faults` run of the loop design in decision 0031, Claude Haiku 4.5, a ProcTHOR training house. Step 4 is the second look, in Bathroom_1. The messages of that step have a blue edge. The next drive to Kitchen_1 timed out on the way.

## How I explain it

The eval file says where the car drove and what the model said. It does not say what the house looks like. A small script adds the house, and it cuts the search into steps: drive, look, drive, look. A page plays the steps on the floor plan, and it marks the messages that caused each step. So I can see why the model drove where it drove.

## Sources

- The plan for a 2D replay in stage 1: the order of work in `README.md`.
- The `--out` file and its fields: `trial_record` in `packages/evals/src/car_evals/cli.py`.
- The names of the places: decision 0023 and `packages/agent/src/car_agent/names.py`.
- The labels of the messages: decision 0024.
- The website comes last: decision 0010.
