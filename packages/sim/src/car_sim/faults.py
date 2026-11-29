from dataclasses import dataclass
from enum import StrEnum

from car_core import Metres

P_BLOCK = 0.1
P_TIMEOUT = 0.1
P_MISS = 0.2
P_PHANTOM = 0.05
PHANTOM_CLEARANCE_M: Metres = 1.0


class Fault(StrEnum):
    BLOCKED = "blocked"
    TIMED_OUT = "timed_out"
    MISSED = "missed"
    PHANTOM = "phantom"


@dataclass(frozen=True, slots=True)
class Faults:
    target_kind: str
    seed: str
    p_block: float = P_BLOCK
    p_timeout: float = P_TIMEOUT
    p_miss: float = P_MISS
    p_phantom: float = P_PHANTOM

    def __post_init__(self) -> None:
        for name, value in (
            ("p_block", self.p_block),
            ("p_timeout", self.p_timeout),
            ("p_miss", self.p_miss),
            ("p_phantom", self.p_phantom),
        ):
            if not 0 <= value <= 1:
                msg = f"The probability {name} must be from 0 to 1, got {value}."
                raise ValueError(msg)
