"""A `Pose2D` holds `x` and `y` in metres in the map frame, and `yaw` in radians. Yaw 0 points
along +x. Yaw grows when the car turns counter-clockwise, seen from above. This is the ROS
convention in REP 103.

A `Point2D` holds `x` and `y` in metres in the map frame. For a ProcTHOR house, map `x` is the
`x` of the house record and map `y` is its `z`. The `y` of the house record is the height.
"""

import math
from dataclasses import dataclass

type Metres = float
type Radians = float
type Seconds = float


@dataclass(frozen=True, slots=True)
class Point2D:
    x: Metres
    y: Metres

    def distance_to(self, other: "Point2D") -> float:
        return math.hypot(other.x - self.x, other.y - self.y)


@dataclass(frozen=True, slots=True)
class Pose2D:
    x: Metres
    y: Metres
    yaw: Radians = 0.0

    def distance_to(self, other: "Pose2D") -> float:
        return math.hypot(other.x - self.x, other.y - self.y)


def _side_of_line(line_start: Point2D, line_end: Point2D, point: Point2D) -> float:
    return (line_end.x - line_start.x) * (point.y - line_start.y) - (line_end.y - line_start.y) * (
        point.x - line_start.x
    )


def step_crosses_segment(
    step_start: Point2D, step_end: Point2D, segment_start: Point2D, segment_end: Point2D
) -> bool:
    start_side = _side_of_line(segment_start, segment_end, step_start)
    end_side = _side_of_line(segment_start, segment_end, step_end)
    first_corner_side = _side_of_line(step_start, step_end, segment_start)
    second_corner_side = _side_of_line(step_start, step_end, segment_end)
    ends_are_not_on_one_side = start_side * end_side <= 0
    step_runs_along_the_line = start_side == 0 and end_side == 0
    step_passes_between_the_corners = first_corner_side * second_corner_side <= 0
    return (
        ends_are_not_on_one_side
        and not step_runs_along_the_line
        and step_passes_between_the_corners
    )
