# Conventions in the code

Facts that the code cannot state by itself. Python code has no comments, and a test enforces that, so these facts are here.

- `packages/core`: a `Pose2D` holds `x` and `y` in metres in the map frame, and `yaw` in radians. Yaw 0 points along +x. Yaw grows when the car turns counter-clockwise, seen from above. This is the ROS convention in REP 103.
- `packages/core`: only the difference between two `Clock.now()` values has meaning. The zero point is not defined.
- `packages/core`: `Navigator.go_to` blocks until the car stops. It returns after the car arrived, was blocked, or ran out of time.
- `packages/agent`: a tool returns an expected failure as a result with `ok: False`. It does not raise, so the model can read the result and act on it. A programming error still raises.
- `packages/sim`: the fake world is simple on purpose. The car moves in a straight line at a constant speed, and there are no walls. A test that passes there proves agent logic. It does not prove that the car can drive.
- `packages/core`: a `Point2D` holds `x` and `y` in metres in the map frame. For a ProcTHOR house, map `x` is the `x` of the house record and map `y` is its `z`. The `y` of the house record is the height.
- `packages/core`: an `Item` with a `holder_id` sits on or in a piece of furniture. An `Item` without one stands on the floor.
- `packages/sim`: in a ProcTHOR house record, the two numbers of a door hole are distances along `wall0`, from the first floor corner in the polygon of that wall. Decision 0018 has the measurement.
- `packages/sim`: a `NavGrid` path length is the sum of straight and diagonal steps between cell centres. It can be up to about 8% longer than the straight line. The grid ignores furniture and the width of the car.
