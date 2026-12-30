# 0048 An angled view and four stops for the race demo

Status: accepted. Date: 2026-12-30. Area: website.

## Question

My website becomes a small town that a visitor drives through, and the race demo of decision 0047 is a house in it. How does the demo look so that going from the town into the house feels like one place? And how does it explain the project to a visitor who gives it one minute?

## Decision

1. **A camera close to that of the town.** The camera is fixed as in the town: turned 45 degrees, with no perspective. It looks from 40 degrees above the floor, and the town has 30, because here a visitor must see the floor behind furniture. In a race, 5.8 m of the home fit in the height of a wide screen. A race starts with the whole home at the angle of the town, and the camera flies down to the car. The page draws the scene about 600 pixels high (`PIXEL_ROWS` in `demo/src/look.ts`) with an edge around each shape, in the light of a late afternoon. The panels have the cream paper and the dark border of the town.
2. **Walls that do not hide the game.** Only the north and west walls have their full height of 2.65 m. The others are 0.45 m high. A car or a found dog behind furniture shows through it as a flat shape in one colour.
3. **Up means up on the screen.** A push goes in the direction that the visitor sees, so the car crosses the map at an angle (`demo/src/view-angle.ts`). The small map is turned in the same way.
4. **The hidden dog.** The dog sits in his place from the start of a race, and only the furniture hides him. In most places a part of him shows, and behind the den sofa he is almost in plain view. When a car finds him, he jumps out to a free place next to the car and looks at the camera (`demo/src/found.ts`). He is a smooth model of a Cavalier King Charles Spaniel in flat, clear colours, with a large head and eyes that show from far away.
5. **An empty hall.** The hall has no dressers and no shelf any more, and both cars start in its middle. The furniture stopped cars that slid along the wall.
6. **Four stops.** "How it works" has four stops: what the car does, what Claude decides and what code decides, what its notes add, and the result against a simple program. The camera goes to a place in the house, signs in the scene show the point, and one short text says it. Each stop has a link to more, and the race is one click away (`demo/src/explain.ts`).

This changes points 5 and 8 of decision 0047.

## Options that lost

- **The view from straight above.** Decision 0047 had it. It shows the floor best, but the furniture has no front, and the change from the town to the house was a jump.
- **A camera straight on or behind the car.** I compared both with the angled one for the town and kept the angle. The house has the camera of the town.
- **The angle and the distance of the town.** The first version had 30 degrees and 10.4 m in the height. The car and the dog were small, and furniture hid much of the floor.
- **A dog that appears when your car sees him.** The first version had it, with a "!" above him. It looked like a dog that loads too late.
- **A dog with the body and the fur of a real one.** The first build had it. His head and eyes were small, and from the new camera he was a dark spot.
- **A dog made of boxes.** The second version had it, to match the cars. The head was a block and the ears lay flat on it, so he did not look like the breed.
- **A close-up that turns around the dog.** The first build had it at the end of a race. The new camera has one angle, so the dog moves and not the camera.
- **An explanation in 11 rooms.** The first build had it. It took 10 presses of Next to see all of it.
- **Stops about a mistake and about wrong finds.** The first version had them, with the dog under the dining table and with 21 wrong finds against 3. I did not like the text of either one. The race and the ride still show the searches that fail.
- **Cards with all the text.** A card explains with words what the scene can show. Now the scene has the signs, and the text is short.

## What this costs

- More code for the eye: each kind of furniture has its own drawing in `demo/src/scene/furniture.ts`.
- More work for the graphics card: about 540,000 triangles in one picture of the home page, with all passes. I did not measure the speed on a real phone.
- The page makes the dog from a formula when it starts, which takes about 0.2 s on the machine of the tests.
- A visitor sees the front of low things but not the floor behind tall ones.

## How I explain it

The game and my website share one camera, so you drive into a house and nothing jumps. The four stops say what the car does, who decides what, what it remembers, and if the AI helps.
