# Factory Watch

Factory Watch studies how a Factorio player gets science packs to labs and builds a rocket. Reproduce a route search, watch recorded attempts, or trace a factory slowdown from the first missing delivery to the last working lab.

**What changed after feedback?** The search chose two different routes in its next six attempts. One delivered enough material for the labs to consume one more green pack. Both batches completed all six routes and reached the same best research result. [Read the controlled comparison](docs/experiment.md).

## Run the experiment

Use Python 3.10 or newer. The search and viewers run offline using the standard library.

```sh
python3 replay.py
python3 -m unittest -q
```

The replay checks 4,478 events and reproduces 12 route selections. To watch a recorded opening, run `python3 -B runtime/watch/serve.py` and open [the viewer](http://127.0.0.1:8765). Stop it with Ctrl+C.

## Explore the results

| Question | Evidence |
| --- | --- |
| How did a scripted engineer reach the first launch? | [One continuous practice win](runs/wins/README.md) and [the launch timeline](runs/replays/zaspar/continuous/timeline.csv) |
| Where did the player lose time? | [Opening comparisons](analysis/phases/outputs/Opening%20findings.md) and [five production checkpoints](analysis/phases/outputs/Five%20checkpoints.md) |
| Why did an earlier pickup fail to improve the finish? | [Inventory, delays and research capacity](analysis/preflight/README.md) |
| Did a saved opening change later decisions? | [Six follow-up studies](analysis/campaign/README.md), including a comparison of 377,249 decisions |
| How did the practice routes compare with recorded finishes? | [322 production samples](analysis/campaign/Finish-pace.csv) and [guided movement](analysis/campaign/Replay-trajectory.csv) |

For a complete offline check, run `python3 -B verify.py`. The [verification guide](docs/running.md) lists dependencies, individual commands and optional checks.

## Project guide

| I want to | Start here |
| --- | --- |
| Understand the live games, Team view and reference clocks | [Desktop Watch](runtime/watch/desktop/README.md) |
| Check the JeHor opening | [Six labs at minute 26](runs/replays/jehor/README.md) · [How six red packs changed minute 28](runs/replays/jehor/twelve.md) |
| See which orders Watch and Player reused | [A 20-order copper trip and the 34-minute replay](runs/replays/jehor/handoff/README.md) |
| Trace a working water line | [Sulfur at 46:54 and 19 orders adopted by Player](runs/replays/jehor/sulfur/README.md) |
| Decide how many games to run at once | [Trial throughput, concurrent games and map memory](runtime/concurrency/measurements/README.md) · [Measured overlap](runtime/concurrency/measurements/README.md#follow-up-during-active-jehor-trials) |
| Compare three eastern routes | [102 game minutes against JeHor](runs/replays/east/README.md) · [minute samples](runs/replays/east/sustained-minutes.csv) |
| Find the Factory Watch, checkpoint and replay code | [How a run works](docs/mechanics.md) · [repository tree](docs/structure.md) |
| Understand what counts as a win | [Objectives and rules](docs/objectives.md) · [one continuous practice win](runs/wins/README.md) |
| Watch a recording or inspect the local setup | [Setup and commands](docs/running.md) · [versions and settings](docs/settings.md) |
| Strategy and route selection | [What persists across runs](factorio_search/README.md) · [algorithm and scoring](docs/method.md) |
| Explain a pace change or reuse a partial run | [Action comparisons and proposed experiments](runtime/coordination/continuous/README.md) |
| See how new games are chosen and why starts pause | [Rolling queue and memory limits](runtime/concurrency/rolling/README.md) |
| Inspect a particular run | [Trial index](runs/README.md) · [failures](runs/failures/README.md) · [replays](runs/replays/README.md) |
| Analyze the swarm | [Interactive report](analysis/swarm/index.html) · [findings and CSV files](analysis/swarm/README.md) |
| Check source boundaries | [File structure](docs/structure.md) · [runtime internals](runtime/FILES.md) |

## File structure

```text
factory-watch/
├── replay.py          Reproduce the recorded route choices
├── docs/              Instructions, objectives, settings and mechanics
├── factorio_search/   Strategy, map assumptions, scoring and verification
├── runtime/
│   ├── game/          Start, save and stop a game
│   ├── agent/         Decide and execute actions
│   ├── checkpoints/   Create a split and check the resumed route
│   ├── coordination/  Verify shared actions, follow-ups and finish timing
│   ├── concurrency/    Memory checks and job scheduling
│   └── watch/         Single-game viewer and six-game monitor
├── runs/
│   ├── data/          Frozen trial inputs and one trace per route
│   ├── wins/          Native victory and related ending checks
│   ├── failures/      Timeouts, losses and system errors
│   └── replays/       Evidence, comparisons and replay checkers
├── analysis/
│   ├── swarm/         Interactive report and underlying ledgers
│   ├── phases/        Opening receipts and production budgets
│   ├── preflight/     Inventory, timing and research checks
│   └── campaign/      Six follow-up studies and replay comparisons
└── tests/             Offline checks
```

## Three different results

- **Full game.** A scripted engineer reached the native victory event after 84 hours, 42 minutes and 7 seconds of game time. The assisted practice run used a known map. Accelerated execution and preparation time are separate from that clock.
- **Checkpoint experiment.** The 29 routes all started from the same factory. Twenty-two reached the assigned target and seven timed out. The comparison measures research at minute 68.
- **Swarm history.** Nine queues recorded 2,362 attempts and 23 prelaunch skips by December 22, 2026 at 18:39 Eastern. Goals varied. Some of those records also appear in the checkpoint experiment. Never sum these counts or treat a deadline pass as a win.

## What the public checkout includes

This repository includes the search, recorded trials, viewers, agent policies, analysis and verification tools. You can run the offline studies without Factorio or a model account. The practice launcher and its integration code document the original experiments. Live play requires a separate modified [Autorio runner](https://github.com/ryanmadden/autorio/tree/9e4e677e0bd6d7d7c01b594f8c99958393a8a186). Its redistribution terms are unclear, so the runner is excluded from the entire published history. Game binaries, saves, private credentials and the original live environment remain local.

The history combines two local Factory Watch repositories and dated experiment packages developed with Codex. Imported commits retain the original author dates where available. Reconstructed snapshots use the source file or package date. Import dates appear in the Git committer field. [Source notes and checks](docs/running.md) explain how to reproduce the published results.
