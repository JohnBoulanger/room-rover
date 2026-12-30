# 0048 An angled view and four stops for the race demo

Status: accepted. Date: 2026-12-30. Area: website.

## Question

My website becomes a small town that a visitor drives through, and the race demo of decision 0047 is a house in it. How does the demo look so that going from the town into the house feels like one place? And how does it explain the project to a visitor who gives it one minute?

## Decision

1. **The camera of the town.** The demo has the fixed camera of the town: turned 45 degrees, 30 degrees above the floor, with no perspective. The page draws the scene about 600 pixels high (`PIXEL_ROWS` in `demo/src/look.ts`) with an edge around each shape, in the light of a late afternoon. The panels have the cream paper and the dark border of the town.
2. **Walls that do not hide the game.** Only the north and west walls have their full height of 2.65 m. The others are 0.45 m high. A car or a found dog behind furniture shows through it as a flat shape in one colour.
3. **Up means up on the screen.** A push goes in the direction that the visitor sees, so the car crosses the map at an angle (`demo/src/view-angle.ts`). The small map is turned in the same way.
4. **The hidden dog.** The dog hides where the camera cannot see him well, so a win shows nothing if he stays there. When a car finds him, he jumps out to a free place next to the car (`demo/src/found.ts`). A mark shows when he is in the view of the visitor's car but still too far away.
5. **An empty hall.** The hall has no dressers and no shelf any more, and both cars start in its middle. The furniture stopped cars that slid along the wall.
6. **Four stops.** "How it works" has four stops: what the car does, what Claude decides and what code decides, a mistake that I measured, and the results against a simple program. The camera goes to a place in the house, signs in the scene show the point, and one short text says it. Each stop has a link to more, and the race is one click away (`demo/src/explain.ts`).

This changes points 5 and 8 of decision 0047.

## Options that lost

- **The view from straight above.** Decision 0047 had it. It shows the floor best, but the furniture has no front, and the change from the town to the house was a jump.
- **A camera straight on or behind the car.** I compared both with the angled one for the town and kept the angle. The house has the camera of the town.
- **A close-up that turns around the dog.** The first build had it at the end of a race. The new camera has one angle, so the dog moves and not the camera.
- **An explanation in 11 rooms.** The first build had it. It took 10 presses of Next to see all of it.
- **Cards with all the text.** A card explains with words what the scene can show. Now the scene has the signs, and the text is short.

## What this costs

- More code for the eye: each kind of furniture has its own drawing in `demo/src/scene/furniture.ts`.
- More work for the graphics card: about 460,000 triangles in one picture, with all passes. I did not measure the speed on a real phone.
- A visitor sees the front of low things but not the floor behind tall ones.

## How I explain it

The game and my website share one camera, so you drive into a house and nothing jumps. The four stops say what the car does, who decides what, where it fails, and what I measured.
