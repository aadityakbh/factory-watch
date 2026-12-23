# Factory Watch

Factorio experiments on two practice maps. Results from the original factory and the JeHor opening are tracked separately. The project asks which decisions get science to the labs sooner and whether a planned route can finish the game.

**Start with the search.** Run these commands from this folder with Python 3.10 or newer. They use only the standard library and work offline.

```sh
python3 replay.py
python3 -m unittest -q
```

The first command checks 4,478 recorded events and reproduces all 12 route selections. Feedback changed two of the next six routes. One changed route delivered enough supplies for one more green science pack to be consumed. Both batches finished six of six and had the same best research result. [See the comparison](docs/experiment.md).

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
| Run the game or watch a recording | [Setup and commands](docs/running.md) · [versions and settings](docs/settings.md) |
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
├── analysis/swarm/    Interactive report and underlying ledgers
└── tests/             Offline checks
```

## Three different results

- **Full game.** A scripted engineer reached the native victory event after 84 hours, 42 minutes and 7 seconds of game time. The assisted practice run used a known map. Accelerated execution and preparation time are separate from that clock.
- **Checkpoint experiment.** The 29 routes all started from the same factory. Twenty-two reached the assigned target and seven timed out. The comparison measures research at minute 68.
- **Swarm history.** Nine queues recorded 2,362 attempts and 23 prelaunch skips by December 22, 2026 at 18:39 Eastern. Goals varied. Some of those records also appear in the checkpoint experiment. Never sum these counts or treat a deadline pass as a win.

## Scope of this checkout

The search and reports work without Factorio. The optional [live adapter](runtime/README.md) starts a different practice agent. The original accelerated controller, full scheduler, game, saves and private credentials are outside this checkout. The adapter includes modified [Autorio](https://github.com/ryanmadden/autorio/tree/9e4e677e0bd6d7d7c01b594f8c99958393a8a186) code. Its redistribution terms are unconfirmed. Keep this integrated copy local until those terms are clear.
