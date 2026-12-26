# File structure

The first split is by job. The search has one importable package. The live runner has its own dependencies and input checks. Recorded trials stay separate from both.

```text
factory-watch/
├── README.md                      First commands and result boundaries
├── replay.py                      Offline entry point
├── docs/
│   ├── running.md                 Setup, play, watch and stop
│   ├── settings.md                Versions, configuration and provenance
│   ├── objectives.md              Win, checkpoint and integrity criteria
│   ├── mechanics.md               How checkpoints, replays and viewers work
│   ├── experiment.md              Controlled comparison
│   ├── method.md                  Search algorithm, scoring and reuse
│   └── structure.md               This guide
├── factorio_search/               Strategy and its offline evaluation
│   ├── README.md                  What each run can reuse
│   ├── tree_search.py             Tree search and feedback updates
│   ├── planner.py                 Map, candidate actions and travel estimates
│   ├── experiment.py              Batch selection and rewards
│   ├── evidence.py                File, event and transfer checks
│   └── results.py                 Matched comparisons and summary statistics
├── runtime/                       Optional practice game
│   ├── lab.py                     Prepare inputs or start one attempt
│   ├── check.py                   Offline runtime checks
│   ├── records/                   Replay metadata and decoder
│   ├── practice/                  Starting-save converter
│   ├── agent/                     Live player
│   ├── game/                      Game adapter and lifecycle
│   ├── concurrency/               Memory budget, tests and four-game results
│   ├── checkpoints/               Save hooks, branch checks and restart verification
│   ├── watch/                     Single-game viewer
│   │   ├── live/                  Portable six-game viewer, feed and swarm tab
│   │   └── desktop/               Native Watch card sources, scoring and build
│   ├── training/                  Earlier strategy tests
│   └── evidence/                  Live attempt validators and fixtures
├── runs/
│   ├── README.md                  Index of the 29 controlled trials
│   ├── data/                      Trial tables, checkpoint, stops and checksums
│   │   └── traces/                One event log per trial ID
│   ├── wins/                      Full victory and checkpoint launch index
│   ├── failures/                  Timeouts, losses and system stops
│   └── replays/
│       ├── zaspar/                Launch, endings, openings and production logs
│       └── packets/               Independent experiments and replay checkers
├── analysis/phases/               Five milestones, sample histories and opening audits
├── analysis/preflight/            Pickup delays, inventory and research clocks
├── analysis/campaign/             Six follow-up studies with offline verifiers
├── analysis/swarm/
│   ├── README.md                  Findings and methodology
│   ├── index.html                 Self-contained interactive report
│   ├── build.py                   Refresh and verify embedded data
│   ├── snapshot.json              Measured series and summary counts
│   ├── comparisons.json           Matched supplies and research at the same minute
│   ├── outcomes.csv               Scheduler ledger including skips
│   ├── replays.csv                Replay matches
│   ├── skips.csv                  Repeated failures
│   └── industry-trials.csv        Related industrial trials
└── tests/                         Search, evidence and swarm checks
```

## Where are the mechanics?

Follow [a game from launch through checkpoint and replay](mechanics.md). The [checkpoint hooks](../runtime/checkpoints/checkpoint.py) save state and check the branch. The [viewer](../runtime/watch/serve.py) reads events. The [replay archive](../runs/replays/README.md) holds the evidence.

## Where new things go

Use [the planner](../factorio_search/planner.py) for a new heuristic and [the tree](../factorio_search/tree_search.py) for changes that apply across maps. A change to a live player belongs in [the agent](../runtime/agent/). Keep the versioned game runner and the criteria for a win independent from that player.

Keep raw experiments in the ignored `runs/local/<run-id>/` or their existing private runtime lanes. For a new published experiment, put a separate, scrubbed dataset in a sibling folder such as `runs/<experiment-id>/` and leave the frozen `runs/data/` inputs unchanged. Add links from the result indexes. Never copy one trial into several outcome folders. A replay is a way of checking a run, and a failure is one possible outcome.

See [the data contract](../runs/data/README.md), [runtime files](../runtime/FILES.md) and [how to check a proposed change](settings.md#changing-an-experiment).
