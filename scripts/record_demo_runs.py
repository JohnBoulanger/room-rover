"""Records the real Claude searches that the race demo plays again (decision 0047). It costs money.

It makes one search for each hiding spot of `demo/src/home.json` and writes one file for each search
to `demo/src/runs/`. A spot is skipped when its file holds a search of the same model in the same
home, so a stopped run goes on where it stopped. A search that finds nothing is kept as it is: the
demo shows it. The script stops before a search when the measured cost plus the bound of one search
is above `--max-cost`. `uv run poe record-demo` runs it.

With `--stand-in`, a simple program searches in the place of Claude, and it costs nothing.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from car_agent import bedrock_model
from car_evals import price_of
from car_evals.cost import TOKENS_PER_PRICE_UNIT, Price
from car_evals.demo_home import read_demo_home
from car_evals.demo_run import DEMO_TOTAL_TOKENS, DemoRun, record_search
from car_evals.demo_stand_in import STAND_IN_ID, StandInModel
from car_evals.show import message_lines
from strands.models import Model
from strands.types.content import Message

REPO_ROOT = Path(__file__).resolve().parent.parent
HOME_FILE = REPO_ROOT / "demo" / "src" / "home.json"
RUNS_FOLDER = REPO_ROOT / "demo" / "src" / "runs"
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"
DEFAULT_MAX_COST_USD = 8.0
FREE = Price(input_usd=0.0, output_usd=0.0, cache_read_usd=0.0)


def parse(arguments: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Record the Claude searches of the race demo.")
    parser.add_argument("--model", default=MODEL_ID)
    parser.add_argument("--stand-in", action="store_true", help="call no model")
    parser.add_argument("--only", nargs="*", help="ids of the hiding spots to record")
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


def has_run(file: Path, model_id: str, home: str) -> bool:
    if not file.exists():
        return False
    run: DemoRun = json.loads(file.read_text(encoding="utf-8"))
    return (run["model"], run["home"]) == (model_id, home)


def main(arguments: Sequence[str] | None = None, model: Model | None = None) -> float:
    options = parse(arguments)
    home = read_demo_home(options.home)
    model_id = STAND_IN_ID if options.stand_in else options.model
    wanted = [
        spot
        for spot in home.hiding_spots
        if (options.only is None or spot.id in options.only)
        and not has_run(options.out / f"{spot.id}.json", model_id, home.fingerprint)
    ]
    price = FREE if options.stand_in else price_of(model_id)
    bound = DEMO_TOTAL_TOKENS * price.output_usd / TOKENS_PER_PRICE_UNIT
    if options.stand_in:
        model = StandInModel()
    searcher = bedrock_model(model_id) if model is None else model
    spent = 0.0
    for spot in wanted:
        if spent + bound > options.max_cost:
            sys.stdout.write(
                f"Stopped before {spot.id}: US${spent:.4f} spent plus the bound of one search "
                f"US${bound:.2f} is above --max-cost US${options.max_cost:.2f}.\n"
            )
            break
        on_message = show_message if options.show else None
        run = record_search(home, spot, searcher, model_id, price, on_message=on_message)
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
