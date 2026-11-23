# 0019 A look returns the objects within 1.5 m that no wall hides

Status: accepted. Date: 2026-11-21. Area: perception.

## Question

In the house world, where does the car stand, how does it drive, and what does `look_around` return?

## Decision

The house world now holds a car. The code is `HouseWorld` in `packages/sim`. It fits three ports of `packages/core`: `Navigator`, `Localizer`, and the new `Observer`.

1. **Position.** The car always stands at the centre of a grid cell of decision 0018. A start point or a goal point snaps to the nearest free cell.
2. **Drive.** `go_to` follows the shortest path over the cells. The drive time is the path length divided by the speed, 0.3 m/s. With no path, the result is `blocked`, and the car stays. When the time limit ends first, the result is `timed_out`, and the car stands at the last cell that it reached in time.
3. **Look.** `look_around` turns the car one full circle. At 1 radian per second, that takes 6.3 s. It returns each object whose centre is within 1.5 m on the floor plan, if no wall is on the straight line from the car to the object. An opening does not block the line. Furniture does not block the line.
4. **Hidden objects.** The car has no arm. A look never returns an object in a fridge. It returns an object held by a dresser only when the object is on top of the dresser, not in a drawer.
5. **Result.** One detection is a kind and a position on the map. It has no object id, because the camera of the real car does not know ids.
6. **No errors yet.** The look makes no mistakes. Missed objects and false detections come in stage 3, with the injected failures of decision 0016.

The line check walks along the line in steps of 0.05 m at most. Each step must stay in one room, or it must cross an opening between the two rooms. This is the same rule as a step of the car in decision 0018.

An object in a dresser is in a drawer when its height is more than 0.03 m below the top of the dresser. The house record gives the height of the centre of the dresser, so the top is two times that height. The 0.03 m keeps flat objects that lie on the top, such as a key chain.

## Options that lost

- **The car sees the whole room that it is in.** It is less code. But then one look for each room ends each search, and the belief for each piece of furniture in decision 0016 has no use. With the 1.5 m rule, an object on furniture is in view from 16% of the cells of its room, at the median. So the place where the car looks matters.
- **A camera that points forward, with turn steps.** AI2-THOR works this way, with a view of 90 degrees. The model would need four tool calls to see all around, and each call costs tokens. Decision 0016 names one `look_around` tool.
- **A longer sight range.** I have no measurement of the distance at which a real detector finds a small object, such as a key chain. 1.5 m is the default of AI2-THOR, so levels 1 and 2 of decision 0012 use one number and I can compare them. Stage 4 measures the real distance, and then I correct this number.
- **Exact geometry for the line check.** The exact check computes where the line crosses each wall. It needs a special case when the car stands exactly on the line of a wall, and decision 0018 found houses where that occurs. The step check uses the same room test as the grid, so the two agree. Its cost is an error of 0.05 m at most at a wall corner.
- **Detection errors now.** I do not have error rates yet. The first baseline numbers come with an exact look. Then the "low perception noise" ablation of decision 0017 has a clear reference.
- **All objects in a dresser are visible, or none are.** AI2-THOR saw 23 of the 39 dresser pairs that the first version of my rule returned. The other 16 were all below the top of the dresser. The height rule separates them.
- **The detection carries the object id.** It makes grading easy. But the agent could then use knowledge that the real car does not have. The grader can compare positions.

## What I measured

All on 21 November 2026.

The look and the drive on the 1,000 houses of the ProcTHOR-10K validation file:

| Check | Result |
| --- | --- |
| Time for one `look_around` | 0.10 ms at the median, 1.53 ms at the most, for 5,000 looks. |
| Time for one `go_to` between two random cells | 4.5 ms at the median, 24 ms at the most. |
| Objects that one look returns from a random cell | 2 at the median, 29 at the most. 1,034 of 5,000 looks returned nothing. |
| Objects held by furniture | 41,660. Of these, 3,319 are hidden: 1,648 in a fridge and 1,671 in a drawer of a dresser. |
| The other 38,341 held objects: in view from at least one free cell | 38,341 of 38,341. |
| The same objects: in view from the cell of their furniture | 38,178 of 38,341, which is 99.6%. |

The comparison with AI2-THOR 5.0.0, for 180 positions in the first 6 houses of the file. At each position, AI2-THOR looked in 4 directions and at 3 camera angles, with its default `visibilityDistance` of 1.5 m. One pair is one position and one object.

| Check | Result |
| --- | --- |
| Pairs that my rule returns, and that AI2-THOR also sees | 474 of 499, which is 95%. Before the dresser rule: 474 of 514, which is 92%. |
| The 25 pairs that only my rule returns | All are in the room of the car: 22 objects on a table or a counter, 1 on a dresser, 1 on a sofa, and 1 in a garbage can. I did not find the cause for the 22. Other objects or the camera angle can hide them. |
| Pairs that AI2-THOR sees, and that my rule also returns | 474 of 687, which is 69%. |
| The 213 pairs that only AI2-THOR sees | For all 213, the centre of the object is more than 1.5 m away. Most are large furniture, such as a bed. AI2-THOR measures to the nearest part of an object, and my rule measures to its centre. |
| Pairs where AI2-THOR sees an object and my rule says that a wall blocks the line | 0. |
| Hidden objects within 1.5 m of a position | 26. AI2-THOR sees none of them. |

I found the dresser rule on these 6 houses and checked it on the same 6 houses. It needs a check on other houses.

A review of the code found two defects, and both are corrected with a test.

- The first dresser rule had no 0.03 m margin. In the 1,000 houses it hid 91 flat objects that lie on the top of one dresser model, 0 to 6 mm below the computed top: 22 key chains, 21 CDs, 21 credit cards, 16 pencils, and 11 pens. The nearest object in a drawer is 0.069 m below the top.
- A drive with a time limit equal to its drive time could end as `timed_out`, because the check compared rounded metres. In the first 200 houses, 519 of 15,534 such drives timed out. The check now compares seconds, and all 15,534 arrive.

![A floor plan with the path of the car, four look areas, and the objects that the looks returned](../images/house-world-drive-and-look.png)

The car in a house of 7 rooms. It drives to four pieces of furniture and looks around at each. The yellow area is what one look covers. At stop 2, the wall cuts the area, and the door lets a part of it through. The four looks return 27 of the 142 objects, with 2 remote controls. The purple crosses are the hidden objects.

## What this costs

- The look is too good. It makes no mistakes, and furniture never blocks it.
- The look is too short for large objects. The car must be 1.5 m from the centre of a bed to get it back. This matters little for a search, because decision 0016 gives the car the large furniture before a search.
- The speed and the turn rate are my numbers, not measurements. The kit sets them in stage 6.
- The dresser rule is a guess from 6 houses. Other furniture can also hide objects, and I have no rule for it. In the 1,000 houses, 963 objects are more than 0.03 m below the top of a desk, a side table, a box, or a garbage can. I do not know which of them are out of view.
- A goal point that is not on a free cell snaps to a free cell at most two cells away. The demo of Nav2 in the dev log had a goal tolerance of 0.25 m, so the house world is less exact here.

## How I explain it

The car stands on a square of the floor and drives from square to square. When it looks around, it gets back the things that are near and that no wall hides. I checked this simple rule against a 3D simulator, and I corrected one error that the check found.

## Sources

- AI2-THOR initialization parameters, with the defaults `visibilityDistance` 1.5, `fieldOfView` 90, and `gridSize` 0.25: <https://ai2thor.allenai.org/ithor/documentation/initialization>
- ProcTHOR-10K house records: <https://github.com/allenai/procthor-10k>
