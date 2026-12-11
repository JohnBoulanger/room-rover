from car_core import House, Item, Metres

DOG = "Dog"
DOG_HEIGHT_M: Metres = 0.15
HIDING_KINDS = frozenset({"DiningTable"})
HIDING_ROOM_KINDS = frozenset({"Kitchen", "LivingRoom"})


def hiding_spots(house: House) -> tuple[Item, ...]:
    room_kinds = {room.id: room.kind for room in house.rooms}
    return tuple(
        item
        for item in house.items
        if item.holder_id is None
        and item.kind in HIDING_KINDS
        and room_kinds[item.room_id] in HIDING_ROOM_KINDS
    )


def dog_under(table: Item) -> Item:
    return Item(
        id=f"{DOG}|{table.id}",
        kind=DOG,
        position=table.position,
        height=DOG_HEIGHT_M,
        room_id=table.room_id,
        holder_id=table.id,
    )


def with_dog(house: House, dog: Item) -> House:
    return House(house.rooms, house.openings, (*house.items, dog))
