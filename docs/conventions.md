# Conventions in the code

Facts that the code cannot state by itself. Python code has no comments, and a test enforces that, so these facts are here.

- `packages/core`: a `Pose2D` holds `x` and `y` in metres in the map frame, and `yaw` in radians. Yaw 0 points along +x. Yaw grows when the car turns counter-clockwise, seen from above. This is the ROS convention in REP 103.
- `packages/core`: only the difference between two `Clock.now()` values has meaning. The zero point is not defined.
- `packages/core`: `Navigator.go_to` blocks until the car stops. It returns after the car arrived, was blocked, or ran out of time.
- `packages/agent`: a tool returns an expected failure as a result with `ok: False`. It does not raise, so the model can read the result and act on it. A programming error still raises.
- `packages/sim`: the fake world is simple on purpose. The car moves in a straight line at a constant speed, and there are no walls. A test that passes there proves agent logic. It does not prove that the car can drive.
