# 0008 Checks instead of written rules

Status: accepted. Date: 2026-11-20. Area: tooling.

## Question

How do I make the coding agent follow the project rules without a long list of written instructions?

## Decision

Each rule that a tool can check becomes a check. A test bans comments in Python code. A test keeps maps, images, and recordings out of the repository. A Claude Code Stop hook runs uv run poe check before the agent can finish.

## Options that lost

- **Keep the rules as lines in CLAUDE.md.** The agent can miss a line, and nothing reports it.
- **Save each correction as a memory note.** The agent can over-apply a small written correction to cases where it does not fit. The notes also go stale when the code changes.
- **Rely on the pre-commit hook and CI only.** They run after the agent reports the work as done.

## The idea

A written rule asks the agent to remember. A check does not ask. It fails, and the failure message tells the agent what to fix.

The Claude Code best practices page puts CLAUDE.md, prompts, and skills in one group. The model reads them and decides. Hooks, tests, and CI are in the other group. The page says about a line in CLAUDE.md: "no matter how strongly you word it, whether Claude follows that line on a given turn is still Claude's call."

So I moved each rule that a tool can check out of CLAUDE.md and into a tool:

1. `test_python_code_has_no_comments` in `tests/test_repo_rules.py` reads every Python file in `packages/` and `tests/` with the `tokenize` module. It fails on any comment, except tool instructions such as `# pyright: ignore[...]`. A reason goes into a clearer name, a type, a test, or `docs/conventions.md`.
2. `test_home_data_stays_out_of_the_repository` lists the files that git tracks or would track. It fails on map and bag files anywhere, and on image, audio, and video files outside `docs/images/`.
3. A Stop hook in `.claude/settings.json` runs `uv run poe check` when the agent tries to end its turn. If the check fails, the agent gets the errors and must continue. The script is `scripts/claude_stop_check.py`.

Added on 21 November 2026: two more checks in `tests/test_repo_rules.py`. `test_every_dev_log_entry_has_a_picture_or_says_why_not` fails when a dev log entry has no picture and no line "No picture:" with a reason. `test_every_picture_link_points_to_a_file` fails on a picture link to a file that does not exist. I asked for a picture with each result, and a written rule for that was already missed once.

Changed on 11 December 2026: the Stop hook runs `uv run poe check-quick`, not the full check. The full check had grown to about 24 minutes, and the hook has a limit of 10 minutes, so it timed out before it gave a result. `check-quick` runs the format check, the lint, pyright, the import contracts, and `tsc` for the replay app, with no test. It took 7 s in the cloud container on 11 December 2026. The pre-commit hook and CI still run the full `uv run poe check`, with every test. Options that lost: a longer hook limit, because the agent would wait 24 minutes at each stop; only the tests of the changed packages, because a change in `car_sim` can break a test in `car_evals`, and the rule for which tests to pick would be one more thing to keep right; and `shellcheck` in the hook, because it is not installed in the cloud container, so the hook would block each stop there.

Changed on 12 December 2026: the pre-commit hook also runs `uv run poe check-quick`, and only CI runs the full check. The full check took 32 minutes in the cloud container on 11 December 2026, too long to wait for at each commit. CI now runs on a push to any branch, not only to `main`, so the branches of the coding agent get the full check too. Option that lost: keep the full check in the commit hook, which blocks each commit for half an hour.

Changed on 29 December 2026: the tests run in two CI jobs. The 50 tests with the mark `slow`, mostly long searches, run with no coverage, because coverage makes them about 5 times slower. The other 512 run with coverage and check it. A CI run went from 103 s to 38 s. The measured coverage is 98%, where it was 99% with every test, and the limit stays 95%. Options that lost: more jobs for the same tests, because one test alone took 47 s with coverage; the `no_cover` mark of `pytest-cov`, because the tests stayed as slow and failed with `--no-cov`; and fewer or shorter tests, because they would find less.

## The result

- I removed 5 comments from the Python code. The facts from them are now in units such as `Metres` and `Seconds`, in tests, and in `docs/conventions.md`. Three `# pyright: ignore` comments stay, because they are instructions to a tool.
- On 20 November 2026, CLAUDE.md went from 289 words to 189 words, measured with `wc -w`.
- On my Windows PC, a full run of the Stop hook took 13.9 seconds. A run with no new changes took 0.21 seconds, because it skips the checks.

## What this costs

- The agent waits for the quick check each time that it finishes with new changes. A failing test shows only in the pre-commit hook or in CI.
- A test checks only what it can see. The home data test checks file extensions. A map saved with another extension passes. So that rule also stays in CLAUDE.md, under "Limits that no tool fully checks".
- The Stop hook runs only for the coding agent. The pre-commit hook and CI run the full check for every commit.

## How I explain it

A rule that a machine can check belongs in the machine. CLAUDE.md keeps the check command and the rules that no tool can check, such as how to teach me.

## Sources

- Claude Code best practices: <https://code.claude.com/docs/en/best-practices>, the sections "Deterministic and non-deterministic instructions" and "Enforce the check with a Stop hook".
- A talk by Lydia Hallie from the Claude Code team at Anthropic.
- The talk "All code is slop except mine".
