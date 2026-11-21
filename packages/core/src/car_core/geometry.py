import math
from dataclasses import dataclass

type Metres = float
type Radians = float
type Seconds = float


@dataclass(frozen=True, slots=True)
class Pose2D:
    x: Metres
    y: Metres
    yaw: Radians = 0.0

    def distance_to(self, other: "Pose2D") -> float:
        return math.hypot(other.x - self.x, other.y - self.y)
