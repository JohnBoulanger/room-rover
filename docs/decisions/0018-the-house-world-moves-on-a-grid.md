# 0018 The house world moves on a grid of 0.25 m cells

Status: accepted. Date: 2026-11-21. Area: navigation.

## Question

How does the house world know which rooms connect, and how far the car drives between two points?

## Decision

The house world lays a grid of 0.25 m cells over the floor of the house.

1. A cell is free when its centre is inside the outline of a room.
2. The car steps from a cell to a straight or diagonal neighbour in the same room.
3. A step between two rooms is possible only where it crosses an opening. An opening is the hole of a door, or a boundary between two rooms that has no wall.
4. The length of the shortest path comes from Dijkstra's algorithm on these steps.

The path length gives the drive time of the simulated car. It also gives the shortest path that the SPL metric of decision 0017 needs.

The code is in `packages/core` (the house types) and `packages/sim` (the loader for the ProcTHOR house records, and the grid).

## Options that lost

- **A graph of rooms with straight lines between the doors.** It is less code. But in the first 300 houses, 397 of 1,017 rooms have 6 or more corners, so they are not rectangles. A straight line inside such a room can pass through a wall.
- **Furniture as obstacles.** The house records give the position of each object but not its size. The sizes are in the 3D asset files of AI2-THOR. So the car in the house world drives through furniture. Level 2 of decision 0012 has real obstacles.
- **A finer grid.** AI2-THOR also uses 0.25 m for the positions that its agent can reach. One grid size at both levels makes them easier to compare. The grid is already fast enough: the numbers are below.

## What I measured

All on 21 November 2026, on the 1,000 houses of the ProcTHOR-10K validation file.

| Check | Result |
| --- | --- |
| Load of 1,000 houses | 0.6 seconds. |
| Houses where each room can be reached from the first object | 997 of 1,000 in the first run. 1,000 of 1,000 after the correction below. |
| Free cells for each house | 91 at the least, 1,255 at the median, 6,460 at the most. |
| Time to build the grid of one house | 1 ms at the median, 8 ms at the most. |
| Time for the distances from one start cell to all cells | 5 ms at the median, 25 ms at the most. |
| Objects | 68,838 objects of 93 kinds. 41,660 of them are held by furniture. There are 1,799 remote controls and 1,790 cell phones. |
| The same house of 7 rooms in AI2-THOR | AI2-THOR reports 1,083 positions that its agent can reach. My grid has 1,951 free cells. The difference is the furniture and the body of the agent, which my grid ignores. |

![A floor plan of a house with coloured grid cells, orange openings, and a red path](../images/house-grid-distances.png)

One house of 7 rooms in the house world. The colour is the drive distance from the star in the kitchen. The orange lines are the openings between rooms. The red line is the shortest path, 6.04 m, to a remote control on a TV stand.

A failure in the first run: in 3 houses one room could not be reached. In those houses a wall runs exactly through a line of cell centres, at x = 3.625 m for example. A cell centre on the wall line counted as "not on the other side", so no step crossed the door. The crossing rule now accepts a step that starts or ends on the line. A test holds this case.

The position of a door: a house record gives a door hole as two distances along a wall, and it does not say from which end. I compared four rules with the door positions that AI2-THOR reports, for 30 doors in 6 houses. The rule "measure from the first floor corner of `wall0`, in the order of its polygon" matched 30 of 30 within 0.12 m. The other three rules matched 19, 15, and 4 of 30.

## What this costs

- A path on the grid uses straight and diagonal steps only. It can be up to about 8% longer than the true shortest line. The agent's path and the shortest path use the same grid, so the SPL ratio stays fair.
- The grid ignores furniture and the width of the car. The house world is too easy to drive in. The comparison with AI2-THOR above shows the size of this error for one house.
- Walls have no thickness in this model.

## How I explain it

I cut the floor into squares of 25 cm. The car moves from square to square, and it changes rooms only through a door or an open boundary. The shortest way over the squares is the distance.

## Sources

- ProcTHOR-10K house records: <https://github.com/allenai/procthor-10k>
- AI2-THOR reachable positions on a grid of 0.25 m: <https://ai2thor.allenai.org/ithor/documentation/navigation>
