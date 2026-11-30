# 0038 Search an unknown home, and keep its map for the next find

Status: accepted. Date: 2026-11-29. Area: agent.

## Question

Up to now, the car gets the rooms, the doors, and the furniture of the home before a search (decision 0016). With that map, the model does little that code cannot do. The rated design matches the loop design with one model call (SPL 0.434 against 0.435 on the test tasks), and the nearest-room-first program gets 0.362. How can the model do the work that only a model can do?

## Decision

Built on 29 November 2026. The program with no model is measured. The model agent is tested only with a scripted model: no paid run has used it yet.

1. **The car starts with no map.** A task gives a house, a start, and a row of targets, for example four small objects one after the other. The car knows nothing of the home at the first find.
2. **Code draws the map.** The lidar of the car scans while the car drives: at the start, after each 0.5 m of a drive, and at the end of each leg of a drive. A scan casts 360 rays, one for each degree, over the grid cells, up to 6 m. A ray stops at a wall and goes through a door. Each cell that a ray crosses becomes a seen cell. A frontier is a group of seen cells next to cells that the car could reach and has not seen. Decision 0040 changed this rule and the point of an area so that they use the scans only. Code makes the frontier list. The model never gets ranges.
3. **The camera sees through doors.** A look returns, as now, the floor things of the room that the car is in and the small things within 1.5 m. In an unknown home it also returns the floor things of other rooms that it has a clear line to, up to 6 m. So the model can read "a fridge shows through this door" and guess that the kitchen is there.
4. **The model reads the meaning.** The tools are `go_to` (a frontier, an area, or a thing), `look_around`, `name_area` (one of Kitchen, LivingRoom, Bedroom, Bathroom, the four room kinds of ProcTHOR), `report_found`, and `give_up`. Each `go_to` result ends with the areas and the frontiers that are now open. A look does not scan, so its result gives only the things and their areas. The model chooses where to go, and it names each area from its furniture.
5. **The notes stay for the next find.** Each find is a new conversation. Its first message gives what the car knows: each area with its name, the furniture and small things seen in it, and the frontiers left. The car starts the next find where the last one ended, with the same map.
6. **The car drives only on seen cells.** A drive plans only over cells that a scan has seen. It drives to the seen cell nearest to the goal, scans on the way, and plans again from there. It prefers the seen cells in the room of the goal, so that it does not stop behind a wall. It stops at the goal (arrived) or when no seen cell is nearer to the goal (blocked). So `go_to` to a thing that a look showed through a door maps the way to it.

The data shapes, in `car_core/ports.py`:

```python
@dataclass(frozen=True, slots=True)
class Area:
    id: str
    point: Point2D


@dataclass(frozen=True, slots=True)
class Frontier:
    position: Point2D
    width_m: float
    area_id: str


@dataclass(frozen=True, slots=True)
class KnownMap:
    areas: tuple[Area, ...]
    frontiers: tuple[Frontier, ...]


class Mapper(Protocol):
    def known_map(self) -> KnownMap: ...

    def area_at(self, point: Point2D) -> str | None: ...
```

`ExplorerCar` is a `Car` and a `Mapper`. The agent sees no cells: an area has an id and a point to drive to, and a frontier has a position, a width, and an area. In the house world, `MappingWorld` (`car_sim/mapping_world.py`) is a `HouseWorld` that holds a `SeenMap`: the seen cells, each with its area. On the car, the SLAM map and a frontier finder will give the same port. The notes, `HomeNotes` in `car_agent/explore.py`, hold the name of each place, each thing that a look returned, and the room kind of each area that the model named.

### The eval

- **Entrants.** The model agent; "nearest place first", a program with no model that looks, then drives to the nearest open frontier or piece of furniture that it has not driven to, and keeps a plain list of everything it saw; and, as an ablation with `--no-notes`, the model agent that forgets its notes between the finds of a row. The ablation keeps the map of the car, because a real car keeps its SLAM map. So it tests only the notes of the model.
- **Numbers.** The found share and the SPL for each place in the row (first find, second find, and so on), the path of each find, the share of areas that the model named right, and the cost of each row.
- **The fair test.** The plain list also makes later finds shorter. The model wins only if its names and guesses beat the list.
- **The proof that the notes help.** The SPL of finds two to four with the notes against the same finds with no notes.
- **The best path.** The table gives the shortest path of each find from where the car stood, through the whole house, as "best m". A perfect searcher is not an entrant: its SPL is 1 by definition.

### The order of work

Each step ends with a check. Steps 1 to 5 are done.

1. The map in the house world: scans, seen cells, areas, frontiers, and paths over seen cells. Tests with no model.
2. The look through doors, in `MappingWorld` only. The old evals keep the old look.
3. The row tasks, the program with no model, and the grader for each find. The first table, with no model and no cost.
4. The agent: tools, prompt, and the first message from the notes. Tests with the scripted model.
5. The replay viewer: the map grows step by step, the areas get their names, and the messages of the model show as a bubble next to the car. A GIF from a scripted search, with no cost.
6. A small paid run on the training houses with Claude Haiku 4.5, then the ablation. Claude Haiku 5.5 runs as one more row when the account gets access. On 29 November 2026 its quota was still 0.
7. A learning page, and the status in the README.

## Options that lost

- **Keep the given map as the main task.** With the map given, code does most of the work, and the model adds 0.07 SPL over nearest room first on the test tasks. The given-map results stay as they are.
- **Real SLAM in Gazebo first.** Gazebo runs at about real time. The house world made 597 tasks and ran three programs with no model on each of them in 175 s. No simulator on the PC has both a camera and SLAM in the ProcTHOR houses yet. With real SLAM, a failure can come from the map or from the agent, and the eval cannot tell which. The agent reads the map through the `Mapper` port, so it moves to the SLAM map later with no change.
- **Give the model the lidar or ultrasonic ranges.** The model is bad at arithmetic over many numbers (decision 0016). Code turns ranges into frontiers, and the model gets the meaning.
- **Frontiers by room: a door to a room that no scan has seen.** It is simpler, but the frontier finder on the car works on cells, and a large room seen from its door has a frontier inside it.
- **The rated design for the first find.** Each drive adds new frontiers and furniture, so the rated design needs a new rating call after each drive, and it loses its one-call advantage. It can come back for later finds, as a second entrant on the agent's own map.
- **One long conversation for the whole row.** The context grows with each find, so the cost of each model call grows. A new conversation with the notes in its first message keeps each find short, and it tests the notes on their own.
- **Free-text room names.** The grader cannot check them. ProcTHOR has four room kinds, so `name_area` takes one of them.
- **Plan through cells that no scan saw.** A planner can treat unknown cells as free. Then the house world must find each wall during a drive and stop there. Legs over seen cells give the same kind of drive with less code.
- **Count furniture as checked when a look came within 1.5 m of it, in the program with no model.** On the first 20 training rows, the found share for the four finds was 90%, 75%, 75%, and 80%. A small thing on a large piece can be more than 1.5 m from a look at the piece (decision 0037 met the same case). With a drive to each piece it was 90% for each find, and with a look at the start of each find it was 100%: in 2 of the 20 houses, the first scan saw the whole house, so the program had no frontier and no list and gave up with no look.
- **Find the rooms from the cells, as a real car must.** In the house world, an area is a room of the house record, and the model does not get its kind. Room finding from a real map comes with real SLAM.

## What the program with no model measured

On 99 rows of 4 finds in the training houses (`--houses 100 --tasks-per-house 1 --row 4 --seed 1`, 110 s), nearest place first found 100%, 100%, 99.0%, and 100% for the finds 1 to 4, with an SPL of 0.303, 0.657, 0.725, and 0.708. Its plain list makes the later finds more than twice as good as the first. This is the bar for the model agent. The one miss is a bottle 1.55 m from the centre of a long counter top: a look at the centre sees only 1.5 m.

A look and the grader must use one sight rule. In a row, the grader and the shortest path count a floor thing that a look shows through a door up to 6 m away (`is_in_row_view` in `car_evals/rows.py`).

## What the model measured

Claude Haiku 4.5, 1 trial for each row. On 20 training rows, three prompt rules came from the failures of the first prompt, one at a time. Look before the first drive, also when the notes show the object. Look again from the same place, and do not drive between the two looks. Before `give_up`, look next to each piece of furniture where the object can be. With the first prompt, 8 of 60 later finds had SPL 0, because the model drove to a target that was already in sight. With all three rules, none did, and 80 of 80 finds succeeded. The dev log of 29 November 2026 has each step.

On 29 test rows with the final prompt (`--no-notes`, US$6.52):

| Searcher | Find 1 | Find 2 | Find 3 | Find 4 |
|---|---|---|---|---|
| Nearest place first | 0.331 | 0.686 | 0.614 | 0.708 |
| Model agent | 0.350 | 0.599 | 0.612 | 0.612 |
| Model agent, no notes | 0.360 | 0.502 | 0.413 | 0.513 |

The notes work: on finds 2 to 4 they add 0.131 SPL (95% interval 0.055 to 0.208), and on the 20 training rows they added 0.142 (0.050 to 0.234). The model does not beat the plain list. On find 1 it is level with nearest place first (+0.019, interval −0.091 to 0.129), and on finds 2 to 4 it is 0.061 SPL lower (interval 0.002 to 0.120). A plain list holds each thing at its exact position, so in this house world a guess adds little to it.

## What this costs

- The house world gets a map, scans, and frontiers. The agent gets a second mode, and the evals get a new task kind.
- The map in the house world knows the exact position of the car. It is a map with known positions, not SLAM. The dev log and the learning page must say so.
- A row costs more than one find. The cost guard of decision 0026 needs a bound for a row before the first paid run.
- The new table does not compare number for number with the given-map table. It has its own tasks and its own baselines.

## How I explain it

When I visit a friend's home for the first time and need a glass, I look through the doors and guess: the room with the fridge is the kitchen. After that visit I know the home, and the next request is fast. The car does the same. The lidar draws the walls, the model reads the rooms, and the notes make the next find short.

## Sources

- Frontiers: "A frontier-based approach for autonomous exploration", Yamauchi, IEEE CIRA 1997.
- A program that drives to the nearest frontier matched a language-model pipeline: on HM3D, 61.4% found and SPL 0.360, against 60.6% and 0.338, at US$0 against US$242.5 of model calls. "When Engineering Outruns Intelligence: Rethinking Instruction-Guided Navigation", Aghaei and others, 2025, Table 1 and Table 2: <https://arxiv.org/abs/2507.20021>
- A vision-language model that scores frontiers: "VLFM", Yokoyama and others, 2023: <https://arxiv.org/abs/2312.03275>
- The given-map numbers: the dev log of 29 November 2026.
- The speed of the house world: the dev log entry of the eval runner, 597 tasks in 175 seconds.
