# 0042 A dog under a table, for the demo

Status: accepted. Date: 2026-12-11. Area: agent.

## Question

The demo for an X post shows the agent find a dog in a home that it has never seen. The post says that my dog usually sleeps in a closet or under the table. How does the house world hold a dog, where can the dog hide, and how does the replay app show it?

## Decision

1. **The dog is an item of kind `Dog` under a dining table.** It has the position of the centre of the table, a height of 0.15 m, the room of the table, and the table as its holder (`car_sim/dog.py`). Because it has a holder, the rule for small things of decision 0019 applies: a look returns the dog only within 1.5 m, with no wall between. It does not show from across its room or through a door.
2. **The dog hides only under a dining table of a kitchen or a living room.** ProcTHOR-10K has no closets. The 1,000 test houses have only four room kinds: Bedroom 1,206 rooms, Bathroom 891, LivingRoom 881, and Kitchen 751. No object kind has "closet" or "wardrobe" in its name. So no spot is called a closet.
3. **`--dog` makes a row of 1 target, the dog.** For each row, a seed chooses the table and a start cell in another room. The start must not see the dog, so the shortest path is more than 0 m. `--house INDEX` runs one house of the file, with its real index. The `--out` file holds `dog_under`, the id of the table, and `scripts/export_replay.py` puts the dog back from it.
4. **The replay app draws an original cartoon Cavalier King Charles Spaniel at the dog.** It is a blenheim, chestnut and white, drawn in SVG in `viewer/home-replay/src/dog.ts`. It shows only after a look returns the dog, like each other target, and above the car. The app writes "dog" for the kind and for the names `Dog_1`, `Dog_2`, and so on, in the conversation, the tabs, and the action chip. The model still reads "Find: Dog" and "Dog_1". Only the words on the screen change.
5. **`npm run record` takes `--max-length` and `--hold`.** With `--max-length`, the recorder plays the whole replay at the lowest whole speed that fits, and the video shows a label such as "2×" when the speed is not 1. `--hold` repeats the last frame.

## Options that lost

- **A dog on the floor with no holder.** By decision 0029, a look returns each floor thing of the room at any distance, and by decision 0038 the floor things of other rooms up to 6 m through a door. The car would see a sleeping dog from the doorway. A small dog under a table is not that easy to see.
- **A new sight rule for small floor things.** A set of kinds with their own range in `sight.py` gives the same result as the table as holder, with more code.
- **A closet.** ProcTHOR has none, as measured above.
- **Any table: desks, side tables, coffee tables, and dining tables in bedrooms.** "Under the table" in the post means the table where people eat. Some ProcTHOR bedrooms have a dining table. The video labels the room, so a dog under a bedroom dining table would look wrong.
- **The plain name "dog" in the agent.** `PlaceNames` gives each thing a name such as `Sofa_1`, and the tools take these names. A special name for one kind changes the input of the model in each eval. A change on the screen only changes nothing that the eval measures.
- **A free speed, such as 1.7×.** A whole speed gives an honest and short label.

## Facts

- Test house 603 has 10 rooms. With `--dog --house 603 --tasks-per-house 1` and the default seed 1, the car starts in a bedroom, and the dog is under the dining table of the living room. The shortest path to a cell that sees the dog is 14.2 m. Nearest place first found the dog with 77.4 m and 21 looks, SPL 0.184.
- In the first 100 test houses, 61 give a dog row. Nearest place first found the dog in 61 of 61, SPL 0.256. Of all 1,000 test houses, 742 have a dining table in a kitchen or a living room, and 669 give a dog row with seed 1.
- No eval used test house 603 before. The model runs of 29 November used the test houses 0 to 29.

## Limits

- The dog does not move, make a sound, or smell. The car finds it only by sight.
- The table does not hide the dog. Furniture never blocks a look in the house world.
