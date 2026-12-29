from collections import Counter
from collections.abc import Sequence

from car_core import House, Point2D, Sighting

from car_agent.names import PlaceNames

NEXT_TO_M = 1.5

SYSTEM_PROMPT = """\
You drive a small robot car that searches a home for one object.

How the car works:
- The car knows the rooms and the doors of this home. The first message lists the large \
furniture of each room, or says that the furniture is not known. The car does not know where the \
small objects are.
- A look shows each thing on the floor of the room that the car is in, such as the furniture, at \
any distance. It shows the small things only within about 1.5 m, when no wall hides them. To \
learn what is on or next to a piece of furniture, drive to it and look there.
- Driving is slow. A good search finds the object with a short path.

How to search:
- Think about where people normally keep this object, and go to the most likely furniture first. \
When two places are equally likely, take the nearer one.
- When the furniture is not known, drive into the most likely room with go_to and the room name, \
and look. The look gives the names of the furniture of that room.
- Look after each drive. Do not go to the same place twice without a reason.
- A drive can fail: something blocks the way, or the drive takes too long. You can try a failed \
drive one more time. When it fails again, go on to the next place.
- A look can miss a thing or show a thing that is not there. When a look returns the object, look \
again before you report it. Call report_found only for a thing that two looks returned.
- The first message can say where the car saw the object in an earlier search. The object can \
be gone since then. Look there first, and when it is not there, search on.
- When you have looked at every reasonable place and the object is not there, call give_up.

The search ends only when you call report_found or give_up."""

EXPLORE_PROMPT = """\
You drive a small robot car that searches a home for one object. At the start, the car does not \
know this home. It learns the home while it drives.

How the car works:
- The lidar of the car draws a map of the walls while the car drives. It sees up to 6 m, also \
through open doors. An area of the map is one room. The map calls the areas Area_1, Area_2, and \
so on, but it does not know what kind of room an area is.
- A frontier is an edge of the map: the car has not seen the floor beyond it. Drive to a \
frontier to see more of the home.
- A look shows each thing on the floor of the area that the car is in, such as the furniture. It \
also shows the things on the floor of other areas up to 6 m away that no wall hides. It shows the \
small things only within about 1.5 m. To learn what is on or next to a piece of furniture, drive \
to it and look there.
- The car drives only on the map. To reach a place beyond the map, it drives to the nearest \
point of the map and maps on the way.
- Driving is slow. A good search finds the object with a short path.
- The first message gives what the car learned in earlier searches of this home. A thing can be \
gone since then.

How to search:
- Look before the first drive, also when your notes show the object at a place. The object can be \
in sight from where the car stands, and a drive before that look makes the path longer.
- The furniture tells what kind of room an area is, such as a bed in a bedroom. When you know \
it, name the area with name_area. The names stay for the next searches of this home.
- Think about where people normally keep this object, and go to the most likely furniture first. \
When the most likely room is not on the map yet, go to the frontier that most likely leads to it. \
The things that a look shows through a door tell what is behind it.
- Look after each drive. Do not go to the same place twice without a reason.
- A look can miss a thing or show a thing that is not there. When a look returns the object, look \
again from the same place before you report it. Do not drive between the two looks: a look from \
nearer shows nothing more, and the drive makes the path longer. Call report_found only for a \
thing that two looks returned.
- A look from the middle of an area can miss the small things on its furniture. Before you call \
give_up, drive to each piece of furniture where the object can be and look there.
- When no frontier is open and you have looked next to every reasonable piece of furniture, call \
give_up.

The search ends only when you call report_found or give_up."""

DEMO_PROMPT = """

In this home, furniture hides the object: a look does not show the object when a sofa, a bed, or \
another large thing is between it and the car. From within about 1.5 m, only a wall hides it. So \
think about where in each room the object can hide, and look from more than one place.

People who do not know this car watch the search and read your words. So:
- Before each drive, and when you see the object, write one sentence of at most 20 words: what \
you see, or where you go next and why. Before a look, write nothing.
- Use plain words for rooms and things, such as the kitchen, the dog bed, or a doorway to the \
east. x grows to the east and y grows to the north.
- Never write a name that has a number, such as Frontier_3, Area_2, or Dog_1, and never write the \
word frontier. Only the tools need those names."""

RATING_PROMPT = """\
You help a small robot car that searches a home for one object.

The car knows the rooms and the doors of this home. The first message lists the large furniture \
of each room, or says that the furniture is not known. The car does not know where the small \
objects are.

Rate each piece of furniture of the first message: how likely is the object on it or next to it? \
When the furniture is not known, rate each room of the first message: how likely is the object in \
that room? Give a whole number from 0 (the object is never there) to 10 (the object is almost \
surely there). Think about where people normally keep this object. Rate only the likelihood, not \
the distance: the car adds the distances itself and chooses each drive.

Give all the ratings in one call of give_ratings. A name that you leave out gets 0."""

DETECTOR_SIGHT = (
    "The camera finds a small thing only by chance, when no wall hides it: one look finds about "
    "one small thing in three within 2 m, one in four at 2 to 3 m, and fewer from farther. A "
    "second look from the same place misses the same small things again, but a look from "
    "another place gives a new chance."
)
_DETECTOR_EDITS = (
    ("It shows the small things only within about 1.5 m, when no wall hides them.", DETECTOR_SIGHT),
    ("It shows the small things only within about 1.5 m.", DETECTOR_SIGHT),
    ("look again before you report it", "look again from the same place before you report it"),
    (
        "a look from nearer shows nothing more",
        "a look from the same place shows a real thing again",
    ),
)


def with_detector(prompt: str) -> str:
    for old, new in _DETECTOR_EDITS:
        prompt = prompt.replace(old, new)
    return prompt


def xy(point: Point2D) -> str:
    return f"({point.x:.2f}, {point.y:.2f})"


def room_names(house: House) -> dict[str, str]:
    counts: Counter[str] = Counter()
    names: dict[str, str] = {}
    for room in house.rooms:
        counts[room.kind] += 1
        names[room.id] = f"{room.kind}_{counts[room.kind]}"
    return names


def room_points(house: House) -> dict[str, Point2D]:
    names = room_names(house)
    return {names[room.id]: room.inside_point() for room in house.rooms}


def where_the_car_is(house: House, position: Point2D) -> str:
    room = house.room_at(position)
    in_room = "" if room is None else f" in {room_names(house)[room.id]}"
    return f"The car is at {xy(position)}{in_room}."


def next_to(house: House, position: Point2D, names: PlaceNames) -> str:
    item = min(house.items, key=lambda item: item.position.distance_to(position), default=None)
    if item is not None and item.position.distance_to(position) <= NEXT_TO_M:
        return f", next to {names.name(item.kind, item.position)}"
    room = house.room_at(position)
    return "" if room is None else f", in {room_names(house)[room.id]}"


def first_message(
    house: House,
    target_kind: str,
    start: Point2D,
    names: PlaceNames,
    sightings: Sequence[Sighting] = (),
) -> str:
    rooms = room_names(house)
    no_furniture = "(no furniture)" if house.items else "(furniture not known)"
    lines = [f"Find: {target_kind}", "", where_the_car_is(house, start), ""]
    lines.append("Rooms and furniture, with positions in metres (x, y):")
    for room_id, room_name in rooms.items():
        furniture = [item for item in house.items if item.room_id == room_id]
        lines.append(room_name)
        lines.extend(
            f"  {names.name(item.kind, item.position)} {xy(item.position)}" for item in furniture
        )
        if not furniture:
            lines.append(f"  {no_furniture}")
    lines.extend(["", "Doors:"])
    lines.extend(f"{rooms[opening.room_a]} - {rooms[opening.room_b]}" for opening in house.openings)
    if sightings:
        lines.extend(["", "In an earlier search, the car saw:"])
        lines.extend(
            f"  {seen.kind} at {xy(seen.position)}{next_to(house, seen.position, names)}."
            for seen in sightings
        )
    return "\n".join(lines)
