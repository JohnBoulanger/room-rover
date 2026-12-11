# 0044 A low chase camera that goes round furniture

Status: accepted. Date: 2026-12-11. Area: perception.

## Question

The chase camera of decision 0042 stood 1.3 m high and 0.8 m back and looked down at the car at about 40 degrees. The car was small in the frame, the view turned as fast as the car, and furniture behind the car hid it. The owner asked for a lower, game-style view, a bigger car, smoother motion, and a camera that goes round furniture. How is the camera placed for each shot?

## Decision

1. **Low and close by default.** The camera stands 1.0 m behind the car and 0.75 m above the floor, with a vertical field of view of 42 degrees. It aims at a point 0.15 m above the floor and 0.6 m ahead of the car, so the pitch is about 20 degrees, and the room ahead shows above the car.
2. **The heading lags.** At each shot, the camera heading moves 30% of the way to the heading of the car, and at most 20 degrees. So a corner of the grid becomes a slow swing, and a U-turn takes several shots.
3. **Code tries other places in a fixed order.** When a place is not clear, the camera tries the next one: a swing to the side of 0, 30, −30, 60, and −60 degrees, then for each swing a distance back of 1.0, 0.8, 0.6, and 0.4 m, then for each distance a height of 0.75, 1.0, and 1.3 m. If none is clear, it stands above the car and looks down.
4. **Clear means two checks.** No wall crosses the line from the car to 0.15 m behind the camera (`has_clear_line`, as before). And the line from the camera to the middle of the car body, 0.15 m above the floor, passes over each piece of furniture with 0.05 m to spare. A sample is taken each 0.05 m along the line, and the box of a piece of furniture reaches from its footprint up to two times its `height` (the top rule of `docs/conventions.md`).
5. **Each move is eased.** Between two shots, the distance back and the height change by at most 0.05 m and the swing by at most 6 degrees. If the eased place is not clear, the camera jumps to the clear place, because a hidden car is worse than a jump.

## Options that lost

- **The camera of decision 0042, 1.3 m high and 0.8 m back.** The car was 68 pixels wide in a frame of 640 by 360, the frame showed mostly floor, and the car was mostly hidden in 48% of the frames of row 7, mostly because it stood inside furniture.
- **A camera that moves in along the same line until it is clear.** It was the rule for walls. Behind a sofa, the sofa stays in the line until the camera has moved in past it, so the car fills the frame. A swing to the side or a higher place keeps the car at a normal size.
- **A check of the depth image after the render.** It is exact, but one shot with two cameras took 1.4 to 1.7 s to render on this CPU (decision 0042), and the order of places can need 60 tries. The check on the footprints is plain Python, runs in CI, and needs no renderer.
- **A spring model of the camera, with speed and damping.** It looks smoother, but it has two more numbers to tune and can overshoot into a wall. A limit of each move does the job with one number per axis.

## What I measured

On 11 December 2026, in the cloud container of decision 0042 (4 CPU cores, no GPU).

| Check | Decision 0042 | This record |
| --- | --- | --- |
| Row 7, chase frames where less than half of the drawn car shows | 292 of 611 (48%) | 10 of 533 (1.9%) |
| Row 3, the same | 715 of 1,065 (67%) | 63 of 2,276 (2.8%) |
| The dog run of decision 0045, house 12, the same | not run | 22 of 971 (2.3%) |
| Render speed, 640 by 360, 4 CPU cores | 0.74 shots each second in row 7 | 0.62 in row 7, 0.44 in row 3, 0.21 in house 12 (10 rooms) |
| First test, 120 shots of row 7 | not run | 2 of 120 |

The rows of this record are rows 3 and 7 of "nearest place first" after decision 0043, so the car also stops beside furniture. The trails differ from those of decision 0042, because the start points and the stops changed. So the numbers show both changes together. Row 3 is longer after the change: its trail has 426 points, and the render has 2,276 shots.

![Six looks of row 7 after decisions 0043 and 0044, the chase view above and the car camera below: the car stands beside a desk, two beds, and a toilet, and it shows in each chase frame](../images/rendered-drive-beside-furniture.jpg)

Tests: 16 tests of `camera_path.py`, among them that the camera stays at 0.75 m in an open room, rises above a sofa behind the car, turns at most 20 degrees for each shot round a U-turn, keeps the car in view when a wall pulls it in, and that in the sample houses no chase camera stands behind a wall or has furniture in its line to the car.

## What this costs

- The check uses boxes. A table with open space under its top counts as solid up to its top, so the camera sometimes moves when it need not.
- An object on top of a piece of furniture is not a box in the check, so a lamp or a vase can still hide the car.
- The camera can jump when no eased place is clear. The test of the smooth turn holds only in an open room.

## How I explain it

The camera follows like the camera in a racing game: low, a little behind, and a little late. Before each shot it checks a straight line to the car. If a wall or a sofa is in the way, it tries a place a bit to the side, then closer, then higher.

## Sources

- Decision 0042, `car_sim/camera_path.py`, and `perception/drive_views.py`.
- Decision 0043 for the footprints of the furniture.
