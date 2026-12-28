from collections.abc import Callable
from dataclasses import dataclass, field

from car_core import Detection, ExplorerCar, NavStatus, Point2D, Pose2D
from strands import tool  # pyright: ignore[reportUnknownVariableType]
from strands.models import Model
from strands.types import Limits
from strands.types.content import Message

from car_agent.names import PlaceNames, name_key
from car_agent.prompt import AUDIENCE_PROMPT, EXPLORE_PROMPT, with_detector, xy
from car_agent.search import DEFAULT_LIMITS, SearchResult, run_model, with_outcome
from car_agent.tools import NAV_TIMEOUT_S, EndTools

ROOM_KINDS = ("Kitchen", "LivingRoom", "Bedroom", "Bathroom")
FRONTIER = "Frontier"

_DRIVE_TEXT = {
    NavStatus.ARRIVED: "Arrived at {place}.",
    NavStatus.BLOCKED: (
        "The car could not reach {place} on the map that it has, and it stopped at the nearest "
        "point."
    ),
    NavStatus.TIMED_OUT: "The car did not reach {place} in time and stopped on the way.",
}


@dataclass(slots=True)
class HomeNotes:
    names: PlaceNames = field(default_factory=PlaceNames)
    seen: dict[Detection, None] = field(default_factory=dict[Detection, None])
    room_kinds: dict[str, str] = field(default_factory=dict[str, str])


def area_name(area_id: str, notes: HomeNotes) -> str:
    kind = notes.room_kinds.get(area_id)
    name = area_id.capitalize()
    return name if kind is None else f"{name} ({kind})"


def where(car: ExplorerCar, point: Point2D, notes: HomeNotes) -> str:
    area = car.area_at(point)
    return "outside the map" if area is None else f"in {area_name(area, notes)}"


def map_lines(car: ExplorerCar, notes: HomeNotes) -> list[str]:
    known = car.known_map()
    lines = [f"Areas: {', '.join(area_name(area.id, notes) for area in known.areas)}."]
    if not known.frontiers:
        return [*lines, "No frontier is open: the car has seen each part of the home it can reach."]
    lines.append("Open frontiers:")
    lines.extend(
        f"  {notes.names.name(FRONTIER, frontier.position)} {xy(frontier.position)} "
        f"in {area_name(frontier.area_id, notes)}, {frontier.width_m:.2f} m wide"
        for frontier in known.frontiers
    )
    return lines


def explore_message(car: ExplorerCar, target_kind: str, notes: HomeNotes) -> str:
    pose = car.pose()
    here = Point2D(pose.x, pose.y)
    lines = [f"Find: {target_kind}", "", f"The car is at {xy(here)} {where(car, here, notes)}.", ""]
    lines.append("What the car knows of this home, with positions in metres (x, y):")
    by_area: dict[str | None, list[Detection]] = {}
    for thing in notes.seen:
        by_area.setdefault(car.area_at(thing.position), []).append(thing)
    for area in car.known_map().areas:
        lines.append(area_name(area.id, notes))
        things = by_area.get(area.id, [])
        lines.extend(
            f"  {notes.names.name(thing.kind, thing.position)} {xy(thing.position)}"
            for thing in things
        )
        if not things:
            lines.append("  (the notes have no thing here)")
    outside = by_area.get(None, [])
    if outside:
        lines.append("Outside the map")
        lines.extend(
            f"  {notes.names.name(thing.kind, thing.position)} {xy(thing.position)}"
            for thing in outside
        )
    lines.extend(["", *map_lines(car, notes)])
    return "\n".join(lines)


class ExploreTools(EndTools):
    def __init__(self, car: ExplorerCar, notes: HomeNotes) -> None:
        super().__init__(notes.names)
        self._car = car
        self._notes = notes

    def _place(self, place: str) -> Point2D | None:
        thing = self._names.thing(place)
        if thing is not None:
            return thing.position
        areas = {name_key(area.id): area.point for area in self._car.known_map().areas}
        return areas.get(name_key(place))

    @tool
    def go_to(self, place: str) -> str:
        """Drive the car to a named place and stop next to it.

        Use it to reach a frontier, an area, or a thing before you look there. The result says if
        the car arrived, where the car is now, how long the drive took, and the map after the
        drive.

        Args:
            place: The name of a frontier, an area, or a thing, exactly as a message gave it, such
                as Frontier_2, Area_1, or Sofa_1.
        """
        self._check_searching()
        goal = self._place(place)
        if goal is None:
            msg = (
                f"No place has the name {place!r}. Use a frontier, an area, or a thing that a "
                "message named."
            )
            raise ValueError(msg)
        result = self._car.go_to(Pose2D(goal.x, goal.y), timeout_s=NAV_TIMEOUT_S)
        here = Point2D(result.final_pose.x, result.final_pose.y)
        drive = (
            f"{_DRIVE_TEXT[result.status].format(place=place.strip())} The car is at "
            f"{xy(here)} {where(self._car, here, self._notes)}. The drive took "
            f"{result.duration_s:.0f} s."
        )
        return "\n".join([drive, *map_lines(self._car, self._notes)])

    @tool
    def look_around(self) -> str:
        """Turn the car one full circle and list the things that it sees.

        Use it after each drive. The car sees each thing on the floor of the area that it is in,
        the things on the floor of other areas up to 6 m away that no wall hides, and the small
        things within about 1.5 m. The result gives the name and the area of each thing, such as
        Laptop_1 in Area_2. Use these names with go_to and report_found.
        """
        self._check_searching()
        detections = self._car.look_around()
        self._count_look(detections)
        self._notes.seen.update(dict.fromkeys(detections))
        seen = [
            f"{self._names.name(thing.kind, thing.position)} "
            f"{where(self._car, thing.position, self._notes)}"
            for thing in detections
        ]
        if not seen:
            return "The car sees nothing here."
        things = "thing" if len(seen) == 1 else "things"
        return f"The car sees {len(seen)} {things}: {', '.join(seen)}."

    @tool
    def name_area(self, area: str, room_kind: str) -> str:
        """Name the kind of room that an area of the map is.

        Use it when the things in an area show what kind of room it is. The name stays for the
        next searches of this home.

        Args:
            area: The name of the area, such as Area_1.
            room_kind: One of Kitchen, LivingRoom, Bedroom, or Bathroom.
        """
        self._check_searching()
        areas = {name_key(known.id): known.id for known in self._car.known_map().areas}
        area_id = areas.get(name_key(area))
        if area_id is None:
            msg = f"No area has the name {area!r}. Areas: {', '.join(areas.values())}."
            raise ValueError(msg)
        kinds = {name_key(kind): kind for kind in ROOM_KINDS}
        kind = kinds.get(name_key(room_kind))
        if kind is None:
            msg = f"{room_kind!r} is not a room kind. Use one of: {', '.join(ROOM_KINDS)}."
            raise ValueError(msg)
        self._notes.room_kinds[area_id] = kind
        return f"Recorded: {area_id.capitalize()} is a {kind}."


def explore(  # noqa: PLR0913
    car: ExplorerCar,
    target_kind: str,
    model: Model,
    *,
    notes: HomeNotes,
    limits: Limits = DEFAULT_LIMITS,
    on_message: Callable[[Message], None] | None = None,
    detector: bool = False,
    audience: bool = False,
) -> SearchResult:
    tools = ExploreTools(car, notes)
    prompt = with_detector(EXPLORE_PROMPT) if detector else EXPLORE_PROMPT
    result = run_model(
        model,
        [tools.go_to, tools.look_around, tools.name_area, tools.report_found, tools.give_up],
        prompt + AUDIENCE_PROMPT if audience else prompt,
        explore_message(car, target_kind, notes),
        ended=lambda: tools.outcome is not None,
        limits=limits,
        on_message=on_message,
    )
    return with_outcome(result, tools.outcome)
