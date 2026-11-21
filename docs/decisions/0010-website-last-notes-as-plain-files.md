# 0010 Showcase website last, notes as plain files

Status: accepted. Date: 2026-11-21. Area: website.

## Question

When is the website built, and where do the project notes live until then?

## Decision

The showcase website is built when the project is finished, and I design it. Until then the notes are plain files in `docs/`: decision records, one dev log, learning pages, and a short conventions file.

## Options that lost

- **Keep the website that was set up on the first day.** It added 15 website tools and a second set of checks for a site that nobody can see yet. I also want to design the final site myself.
- **Keep a written explainer for each part.** Long text does not help me learn. Small interactive pages do. For a coding agent, the code already shows how a part works.

## What this costs

- The notes lose the checks of the website build. Tests in `tests/test_repo_rules.py` now check the decision records.
- The website starts from zero at the end. The dev log and the decision records are its material.

## How I explain it

I build the showcase when there is something to show. Until then I keep only the notes that have a job.
