# 0043 Furniture in the grid and a stop beside it

Status: accepted. Date: 2026-12-11. Area: navigation.

## Question

The grid of the house world had no furniture (decision 0018). A searcher drove to the centre point of a piece of furniture and looked from inside it. In the rendered replay of decision 0042, the car was mostly hidden in 48% and 67% of the chase frames of two real houses for this reason. How does the house world keep the car out of furniture, and where does the car stop when its goal is a piece of furniture? The model must still choose where to go.

## Decision

1. **Each piece of furniture on the floor has a footprint.** It is the box of its asset at rotation 0, turned by the `rotation.y` of the house record, around the position of the record (`car_sim/footprints.py`). The sizes come from `car_sim/asset_sizes.json`. `perception/asset_sizes.py` made that file: it spawned each of the 1,934 assets of AI2-THOR 5.0.0 with `SpawnAsset`, read the size of its box, and disabled it again. 0 of 1,934 failed.
2. **A box blocks only when the car can hit it.** A box blocks the cells under it when its bottom is below `CAR_TOP_M`, 0.33 m. A grid cell is blocked when its centre is less than `CAR_CLEARANCE_M`, 0.15 m, from a footprint. The car body is 0.34 m by 0.26 m, so 0.15 m is about half its width plus a small margin. A blocked cell belongs to no room, so no path crosses it and no start point lies on it.
3. **The car stops beside it, and code chooses the stop.** When a goal lies on a blocked cell, the drive goes to the reachable free cell of the same room nearest to the goal (`NavGrid.stop_cell`), and the car turns to face the goal. In an unknown home, `MappingWorld` plans that stop on the seen cells, and a drive arrives when the car is in the room of the goal and within the stop distance plus 0.5 m of it. The model still names the place, as before. It does not name the stop.
4. **The lidar sees furniture.** A scan ray stops at a blocked cell, and the side of that cell is stored as a wall. So in an unknown home, furniture enters the map only where a scan saw it. The model gets no furniture shapes.
5. **The sight rule does not change.** A look still measures 1.5 m from the car to the centre of a small object, and only walls block the line (`docs/conventions.md`). From the stop beside a piece of furniture, its objects are in range when the furniture is small enough.

## Options that lost

- **A stop beside the furniture, with no blocked cells.** It moves the end of a drive out of the furniture, but the path on the way still crosses beds and counters, and the chase view still shows the car inside them.
- **The model keeps the car out of furniture by itself.** In an unknown home the model has no furniture shapes, only names and points. A clearance in metres is a rule of geometry, so code can do it with no tokens and no mistakes. The model still chooses where to go.
- **The boxes of `GetAssetDatabase`.** They are free, with no spawn. But for some assets they were far from the spawned size: a chair of 0.86 m against 0.46 m, and a box of 0.41 m against 0.26 m. The spawned size is what the renderer draws.
- **A stop at a fixed distance from the centre.** One distance fits neither a side table nor a long counter, and the point can land in another piece of furniture or behind a wall. The nearest free cell of the same room has neither problem.
- **Drive under tables.** The car is 0.33 m high and could fit between the legs of a dining table. But one box per asset cannot tell the legs from the open space, so the whole table is blocked.

## What I measured

All on 11 December 2026, on the first 20 houses of the ProcTHOR-10K validation file (the owner uploaded them), seed 1. Before is commit `4aee384`; after is commit `24cd0f3`.

| Check | Before | After |
| --- | --- | --- |
| Floor cells lost to furniture, 20 houses | 0 | median 28.1%, at most 39.3% |
| Rooms that no path reaches any more | 0 of 90 | 0 of 90 |
| Stop beside a coffee, dining, or side table: distance to the table centre, 57 reachable tables | 0 (inside) | median 0.80 m, at most 1.03 m |
| Single finds, 20 houses × 3 tasks: random room order | 100%, SPL 0.322 | 98.3%, SPL 0.314 |
| Single finds: nearest room first | 100%, SPL 0.290 | 98.3%, SPL 0.304 |
| Rows of 4 in an unknown home, 19 rows: nearest place first, success | 100, 100, 100, 100% | 94.7, 94.7, 100, 94.7% |
| The same, SPL of finds 1 to 4 | 0.320, 0.587, 0.652, 0.772 | 0.355, 0.536, 0.747, 0.613 |
| Rows of 4: model agent (Claude Haiku 4.5), success | 100, 100, 100, 100% | 89.5, 94.7, 100, 100% |
| The same, SPL of finds 1 to 4 | 0.335, 0.504, 0.742, 0.744 | 0.346, 0.544, 0.671, 0.757 |
| Model cost of the 19 rows | US$1.9016 | US$1.9166 |

The tasks are not the same before and after, because a start point is now drawn from the free cells only.

- The 3 misses of "nearest place first" are small things on a counter top: a soap bottle (house 13), a fork (house 17), and a spatula (house 18). The nearest look was 2.06 m, 1.50 m, and 1.53 m from them, because the stop is beside the middle of a long counter.
- The model agent missed the same fork and spatula, and a tissue box on a TV stand in house 15. There it ran out of tokens after 22 looks and 178.7 m, and its nearest look was 3.59 m from the box. The stop beside the TV stand is 0.48 m from the box, so the stop did not cause that miss.

## What this costs

- One stop for each piece of furniture. An object at the end of a long counter can be more than 1.5 m from the stop beside its middle. A fix would add stops along long furniture; it is not done.
- About 28% of the floor cells are gone, so a path can be longer, and a narrow gap between two pieces of furniture can close.
- The house world still has no furniture in the line of a look.

## How I explain it

The floor plan now marks each piece of furniture as solid, with a margin for the car. When the agent says "go to the dining table", the car drives to the nearest open floor beside it and faces it. The agent chooses where; the code chooses how close.

## Sources

- AI2-THOR 5.0.0, `SpawnAsset`, `GetAssetDatabase`, and the object metadata `axisAlignedBoundingBox`: <https://ai2thor.allenai.org/ithor/documentation/>
- The grid of decision 0018 and the sight rule of decision 0019.
