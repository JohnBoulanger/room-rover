# 0040 The map of an unknown home comes from the scans only

Status: accepted. Date: 2026-11-30. Area: navigation.

## Question

Decision 0038 draws the map of an unknown home from lidar scans. But two parts of `car_sim/mapping_world.py` read the house file where a real car has no data. The point of an area was the seen cell nearest the middle of the true room. A cell was a frontier cell only when the house file said that the car could step to its unseen neighbour. So the car knew where a room ended and where a wall was before any scan saw it. How does the map get these two parts from the scans alone, and how much do the numbers move?

## Decision

1. **A scan gives seen cells and wall hits.** `scan()` returns a `Scan` with the cells that the rays crossed and the walls that the rays hit. A wall is the side between two cells, stored as the two cells in order (`Wall`, `wall_between`). A ray that stops at a straight step hits the side between the two cells. A ray that stops at a diagonal step hits, at each of the two corner cells, the first side that it cannot cross.
2. **A frontier comes from what the scans saw.** A seen cell is a frontier cell when one of its four side neighbours is not seen and no scan hit a wall between them. `frontier_groups(seen, walls)` takes no grid, so it cannot read the house file. A side that no ray hit stays open, so a wall that the rays only touched at a flat angle can show as a frontier until the car comes near it.
3. **The point of an area comes from its seen cells.** It is the seen cell of the area nearest the mean of the centres of its seen cells. A frontier already used the same rule for its cells. `SeenMap` no longer holds the house.
4. **The result file holds the walls.** `MappingWorld.scans` is a list of `MapScan`: the trail index, the new cells, and the new walls of each scan that found a new cell or a new wall. Each row of the `--out` file has `[trail index, cells, walls]` for each scan, and `scripts/export_replay.py` reads the walls to give the frontiers of each step. The replay file (format 3) does not change: a scan with only new walls has no cell to show, so the export leaves it out.
5. **A known limit stays: room borders come from the house file.** `SeenMap.add` gives each seen cell the area of its true room, and `MappingWorld.area_at` and the drive use the true room of a point. A real car must cut its map into rooms itself, for example at the doors. The learning page and the dev log say this.

## Options that lost

- **Keep the check of the house file.** It is shorter and gives fewer frontiers, but the car in the simulator then knows more than the real car, by an amount that nobody had measured.
- **No wall data: each seen cell next to an unseen cell is a frontier.** Then a cell next to a wall is a frontier for ever, and a search that drives to frontiers never ends.
- **An occupancy grid with a chance for each cell, as SLAM Toolbox keeps.** It is what the real car will have. But the simulated lidar has no noise yet, so each side is free, a wall, or unknown, and three states need no chances.
- **The cell farthest from each wall as the point of an area.** It gives an open place to look from, but it needs a distance map of the seen cells, and the mean of the cells already lands near the middle of what the car saw.

## How I measured

- Nearest place first, with no model, on the rows of decision 0038, before and after the change (commit b12387e and the commit of this record), with `--tasks-per-house 1 --row 4 --seed 1`. SPL of finds 1 to 4:

| Rows | Before | After |
|---|---|---|
| Train, 20 houses, 20 rows | 0.300, 0.666, 0.685, 0.744 | 0.303, 0.666, 0.684, 0.728 |
| Validation, 30 houses, 29 rows | 0.293, 0.671, 0.651, 0.701 | 0.294, 0.663, 0.651, 0.701 |
| Train, 100 houses, 99 rows | 0.303, 0.657, 0.725, 0.708 | 0.295, 0.658, 0.724, 0.710 |

- The found share did not change: 100% for each find, and 99% for find 3 of the 99 rows, before and after.
- On the 99 rows after the change, I rebuilt the map at each of the 3,492 recorded scans and compared the two frontier rules on the same seen cells. The new rule gives 2.78 frontier groups for each scan, and the check of the house file 2.74. 601 of the new groups (6.2%) have no cell that the old rule had, so they are wall sides that no ray hit. On the 29 validation rows it is 2.34 against 2.18, and 10.0%.
- At the end of each of the 99 rows, the point of 225 of the 381 areas did not move. The mean move was 0.20 m and the largest 2.61 m. On the validation rows, 59 of 96 did not move, the mean was 0.15 m, and the largest 1.03 m.
- So the two shortcuts moved the SPL of nearest place first by at most 0.016 for one find. The rays are dense: 360 rays over cells of 0.25 m hit almost each wall side within a few metres of the car.

## What this costs

- Each `--out` row is larger, because it holds the walls of each scan. The `--out` file of the 99 rows grew from 1,840,023 to 2,246,727 bytes.
- A result file from before this change has no walls. `scripts/export_replay.py` refuses it with a clear message. Replay files made before stay valid, because format 3 did not change.
- The saved model runs of 29 November cannot be replayed exactly any more, because the model saw the old frontier list.
- The scripted demo row now drives to Frontier_6, not Frontier_5, because a new frontier took the number 5. Its grades did not change.
