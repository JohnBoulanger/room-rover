import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Pose2D:
    # x and y are metres in the map frame. yaw is radians, counter-clockwise from +x.
    x: float
    y: float
    yaw: float = 0.0

    def distance_to(self, other: "Pose2D") -> float:
        return math.hypot(other.x - self.x, other.y - self.y)
