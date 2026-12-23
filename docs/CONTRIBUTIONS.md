# Contributions and AI-assistance disclosure

## Summary

First Delivery is an independently initiated, AI-assisted project by Mike Chen, built on Shanghai Flight by Michel Guo. Most of the code was written by an AI coding agent (Anthropic's Claude) working from Mike's specifications, decisions and reviews. The analysis, statistics, documentation and figures in this repository were also produced with Claude, and checked against the data as described in [VALIDATION.md](VALIDATION.md).

## Who did what

| Area | Contribution |
|---|---|
| Game engine, city, rendering, assets, the delivery mode's base | **Michel Guo** (Shanghai Flight): 362 of the 403 commits in the game's history are his |
| Concept, research direction, requirements (Game Guidelines, Nov 23, 2026), choice of districts, experiments and cohorts, running the human sessions, playing, reviewing outputs and decisions on what to claim | **Mike Chen** |
| Context Engine data schema that the archives follow (Data Schema & Adapter Spec v0.1, Dec 5, 2026) | A First Input collaborator |
| Data-run recorder, scripted policies, interventions, scooter physics, Midtown district, schema export, replay and capture tools (game repository, Dec 5–7, 2026) | **Claude** (AI coding agent), directed and reviewed by Mike Chen: 39 commits authored by Claude, one authored as "Mike Chen (via Claude)", and Mike's merge of the pacing fix |
| Model-pilot harness (screenshots to a model, keys to the game) | Claude, directed by Mike Chen; run on Mike's computer with his API accounts |
| Loader, validator, tests, analysis scripts, figures, notebook, documentation in this repository | Claude, directed and reviewed by Mike Chen |
| Statistical analysis and the working paper | Claude (calculations and drafting); reviewed and revised by Mike Chen |
| Human gameplay | Eight volunteers, including Mike Chen |

## What the AI did not do

Claude did not choose what the project is for, decide what to publish, or confirm consent or licensing. It did not invent data: every number in the repository is computed from recorded files by code included here. The December 17 counterfactual runs were recorded by Claude driving the deployed game in a browser, at the author's request; they are dated and kept separate from the December 7 runs (see [COUNTERFACTUAL.md](COUNTERFACTUAL.md)).

## Suggested short disclosure (for the README and paper)

> This project was built with substantial assistance from Anthropic's Claude, which wrote most of the data-recording code, the analysis and the documentation under the author's direction. The underlying game is Shanghai Flight by Michel Guo. Errors are the author's.
