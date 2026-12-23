# What carried over between Factorio runs?

[Open the interactive swarm report](index.html)

## Did changing the route help?

**The clearest result came from moving supplies the factory already had.** Two routes followed the same first 5,627 actions. The original plan stopped there. The other added 16 actions to move 30 red and 30 green science packs to six labs. All six could then use the blue packs they already held.

| Measurement | Original | With the refill |
| --- | ---: | ---: |
| Labs working at minute 95 | 2 of 11 | 8 of 11 |
| Blue packs made by minute 98 | 262 | 262 |
| Blue packs consumed by minute 98 | 239 | 254 |
| Research at minute 98 | Robotics, 81.44% | Robotics complete, Modules at 14.20% |

The extra capacity was temporary. Both routes had only two active labs by minute 98. The revised route was replayed from the initial world and matched the recorded checkpoint logs. The original ran through minute 99. Both columns above use the same clock.

### Did more production translate into research?

Three routes started from the same save. At minute 72, making 20 extra blue packs had left all 20 sitting in the machines. The next route delivered those packs and restocked the green science line.

| At minute 72 | Blue made | Delivered | Used by labs |
| --- | ---: | ---: | ---: |
| Initial plan | 80 | 80 | 76 |
| Make 20 more | 100 | 80 | 78 |
| Add deliveries and restock green science | 100 | 100 | 86 |

Both the trip and the green supply changed in the last comparison. The data cannot separate their effects. The [matched records](comparisons.json) include checkpoints, action counts, measurements, run IDs and limits for these three comparisons and a fourth, longer test. The four pairs cover seven distinct routes. A repeat that checked the same route adds no independent observation.

### How did the swarm learn?

Each game had one engineer. Agents chose which saved factory and route to reuse. Across the nine queues, eight proposals were skipped after matching a previous failure through the same blocked action. Within one [controlled search](../../docs/experiment.md), the first six scores changed two of the next six routes. One changed route consumed one extra green science pack. The other tied. That is the measured effect of feeding back scores in this test. The larger gains above came from revising plans between experiments. Each new search starts with a fresh tree.

## Other routes at the same game minute

This snapshot closes at 18:39 Eastern on December 22, 2026. The swarm ran separate copies of one known practice map in Factorio 2.1.28, each with one scripted engineer. The [reference replay](https://www.speedrun.com/factorio/runs/yvk04e8m) used 2.0.77. All comparisons use the in-game clock. None of the routes below reached a rocket launch.

| Route | Minute | Blue made | Blue used | Iron plates made | Drills mining |
| --- | ---: | ---: | ---: | ---: | ---: |
| `give70-2-1` | 70 | 8 | 8 | 30,757 | 6 |
| `finish40-extra` | 70 | 40 | 40 | 33,009 | 13 |
| `labs52-fast` | 70 | 52 | 44 | 30,757 | 6 |
| `plastic59-through` | 70 | 80 | 70 | 33,010 | 6 |
| `mining72-clear59` | 70 | 80 | 70 | 33,527 | 38 |
| `lab21-deliver` | 70 | 100 | 79 | 44,400 | 46 |
| `lab106-fulltime` | 106 | 262 | 254 | 58,891 | 16 |

**Early deficits could reverse.** At minute 68, the labs on `labs52-fast` had used three fewer packs than those on `finish40-extra`. Two minutes later they had used four more. Clearing furnace outputs also restored mining without immediately increasing science consumption. The selected routes show the tradeoffs across experiments. They do not isolate a single change.

**The faster opening and longer run were separate games.** At minute 72, `lab21-deliver` had made 100 blue packs and used 86, against 80 and 78 for `bridge41-pairs`. The reference had made 924 and used 453. The [industrial trial ledger](industry-trials.csv) tracks 24 related attempts, including 13 cuts and four replays from the start. The earlier baseline is separate.

**The longer route used the 80-pack opening.** The first samples showing Advanced Oil and Robotics complete were minutes 68 and 95. Blue production reached 262 at minute 93 and stayed there through minute 106. All 66 electric drills had power at the end. Of those, 48 waited for output space, two had exhausted their deposits and 16 were mining. Seven of 11 labs lacked science. The reference had made 3,206 blue packs and used 2,190 by that point.

## What the scheduler recorded

| Outcome | Resumed from save | From start | Total |
| --- | ---: | ---: | ---: |
| Finished the assigned plan by its deadline | 1,599 | 119 | 1,718 |
| Stopped on a route or deadline issue | 624 | 1 | 625 |
| Stopped on a system issue | 19 | 0 | 19 |
| **Attempted** | **2,242** | **120** | **2,362** |

The nine queue histories include repeated plans, different time limits and proof runs. These counts measure activity. They cannot estimate a win rate. The separate repeatability controls are excluded. Among route stops, 340 involved an insufficient quantity, 81 a full inventory or destination and 52 an empty source.

The 19 system stops include 12 controller errors during coal transfers, three startup timeouts, one stalled decision log and three runs that hit a fixed command limit. The last three stopped at tick 360,751 despite later deadlines. The scheduler recorded the pending action as the reason. The controller configuration identifies the limit. A retry with a longer budget reached minute 106.

Before launching a game, the scheduler rejected another 15 plans on feasibility checks and skipped eight repeated failures. For example, a plan requested two coal with only one left. A later proposal matched the same save, controller and first 1,198 actions through that request. The scheduler could skip the proposal without running it. [See the eight matches](skips.csv).

## Inspect the evidence

- [Snapshot](snapshot.json) contains the outcome totals, 14 selected minute-70 results, a minute-by-minute trace of `lab106-fulltime` from 65 to 106, and industrial samples every two minutes from 22 to 72. The industrial baseline is `bridge41-pairs`. Reference samples come from Zaspar’s archived replay. Null means unavailable. Output and consumption are cumulative. Drill counts and the current technology’s percentage are point readings.
- [Outcomes](outcomes.csv) has one row per terminal or skipped scheduler record through the cutoff. Join on `run`. Times include the UTC offset. The first result was at 11:59:39 Eastern. Durations are wall seconds. The last action tick can precede the deadline because production continues after the engineer stops. The raw reason is retained alongside the classified cause.
- [Industrial trials](industry-trials.csv) reproduces the 24-row ledger from the industry experiment. Its `id` joins to `run` in the wider ledger. The 24 rows are already included in the totals.
- [Replay checks](replays.csv) lists 26 matches the watcher recorded from 16:48 through the cutoff. For each one, the export compared the full run from the original save with the joined checkpoint logs, byte for byte, across decisions, route actions, supply, machines and research gates. The 106-minute run matched 5,995 planned actions and 380,849 controller decisions. Decision logging began after the first 751 ticks.

The summaries and SHA-256 digests identify the local evidence checked at export. Repeating the original game simulations requires the game, saves and controller. The larger raw logs are omitted from this snapshot.

## Reproduce the report

Open [the interactive report](index.html) directly in a browser. The chart uses the snapshot, and the separate minute-68 table comes from the [offline search](../../docs/experiment.md). The 24 original routes already appear in the scheduler ledger. The five added controls and the repeat check are separate.

Run these commands from the project root with Python 3.10 or newer.

```sh
python3 -m unittest tests.test_swarm -q
python3 -m analysis.swarm.build --check
```

The tests reconcile outcome and cause counts against the CSV, match related attempts and check the sampled reference series. The second command compares the embedded data with the archived snapshot and a fresh search replay. Omit `--check` to refresh the report after an intentional change. The chart text describes this capture. Review the text if you replace the underlying experiment.
