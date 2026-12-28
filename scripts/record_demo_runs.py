"""Records the real Claude searches that the race demo plays again (decision 0047). It costs money.

It makes one search for each usual hiding spot of `demo/src/home.json` and for a number of other
places, and writes one file for each search to `demo/src/runs/`. A place that has a file is
skipped, so a stopped run goes on where it stopped. A search that finds nothing is kept as it
is: the demo shows it. The script stops before a search when the measured cost plus the bound of
one search is above `--max-cost`. `uv run poe record-demo` runs it.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from itertools import islice
from pathlib import Path

from car_agent import bedrock_model
from car_evals import price_of
from car_evals.cost import TOKENS_PER_PRICE_UNIT
from car_evals.demo_home import HidingPlace, anywhere, read_demo_home
from car_evals.demo_run import DEMO_TOTAL_TOKENS, DemoRun, record_search
from car_evals.show import message_lines
from strands.models import Model
from strands.types.content import Message

REPO_ROOT = Path(__file__).resolve().parent.parent
HOME_FILE = REPO_ROOT / "demo" / "src" / "home.json"
RUNS_FOLDER = REPO_ROOT / "demo" / "src" / "runs"
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
ANYWHERE_PLACES = 30
ANYWHERE_SEED = 1
DEFAULT_MAX_COST_USD = 8.0


def parse(arguments: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Record the Claude searches of the race demo.")
    parser.add_argument("--model", default=MODEL_ID)
    parser.add_argument("--anywhere", type=int, default=ANYWHERE_PLACES)
    parser.add_argument("--only", nargs="*", help="ids of the hiding places to record")
    parser.add_argument("--max-cost", type=float, default=DEFAULT_MAX_COST_USD, help="US$")
    parser.add_argument("--show", action="store_true", help="print each message of the search")
    parser.add_argument("--home", type=Path, default=HOME_FILE)
    parser.add_argument("--out", type=Path, default=RUNS_FOLDER)
    return parser.parse_args(arguments)


def show_message(message: Message) -> None:
    sys.stdout.write("".join(f"{line}\n" for line in message_lines(message)))


def write_run(folder: Path, run: DemoRun) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps(run, separators=(",", ":"), ensure_ascii=False)
    (folder / f"{run['id']}.json").write_text(text + "\n", encoding="utf-8", newline="\n")


def main(arguments: Sequence[str] | None = None, model: Model | None = None) -> float:
    options = parse(arguments)
    home = read_demo_home(options.home)
    places: list[HidingPlace] = [
        *home.usual_spots,
        *islice(anywhere(home, ANYWHERE_SEED), options.anywhere),
    ]
    wanted = [
        place
        for place in places
        if (options.only is None or place.id in options.only)
        and not (options.out / f"{place.id}.json").exists()
    ]
    price = price_of(options.model)
    bound = DEMO_TOTAL_TOKENS * price.output_usd / TOKENS_PER_PRICE_UNIT
    searcher = bedrock_model(options.model) if model is None else model
    spent = 0.0
    for place in wanted:
        if spent + bound > options.max_cost:
            sys.stdout.write(
                f"Stopped before {place.id}: US${spent:.4f} spent plus the bound of one search "
                f"US${bound:.2f} is above --max-cost US${options.max_cost:.2f}.\n"
            )
            break
        on_message = show_message if options.show else None
        run = record_search(home, place, searcher, options.model, price, on_message=on_message)
        spent += run["cost_usd"]
        write_run(options.out, run)
        sys.stdout.write(
            f"{run['id']}: {run['outcome']}, {len(run['looks'])} looks, "
            f"{run['model_calls']} model calls, US${run['cost_usd']:.4f}, "
            f"US${spent:.4f} in all\n"
        )
        sys.stdout.flush()
    return spent


if __name__ == "__main__":
    main(sys.argv[1:])
