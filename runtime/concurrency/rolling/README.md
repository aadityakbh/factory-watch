# How the queue refills

One process runs three searches. Each search compares completed games at a fixed game minute. A pending plan has no score. A game can finish every assigned move without launching a rocket.

| Search | What changes | What earns the next batch |
| --- | --- | --- |
| [Early production](early.py) | Belt supply, circuit ingredients and science deliveries | More green packs used by minute 38. Ties consider circuits, steel, iron, copper, powered drills, active drills and gears in order. |
| [Late timing](blue.py) | Which supplies the player delivers while processors and circuits are being made | More processors by minute 178, then more blue packs used, then more made. |
| [Late production](extra.py) | A larger final science batch with different pickup and lab schedules | The same minute-178 comparison. The starting plan already made four processors and used 872 blue packs. |

For late ties, the next measures are electric engines, purple packs made, green packs used, iron, copper and working drills. Results from different searches stay separate. A new checkpoint must reproduce the exact order prefix. Every proposed change still needs a real game.

## Measured results

The [first 30 results](results.json) include 18 early trials and 12 late timing trials. Green packs used rose from 279 to 283 and then 285. Circuits rose from 2,178 to 2,472, while steel went from 280 to 328. The late route kept four processors and raised blue packs used from 870 to 872 out of 874. These are checkpoint results. They provide no new full win or finish-time estimate.

In an eight-minute sample on the 24 GiB Mac, four Factorio processes overlapped in 11 of 448 observations. At 21:18:36 the four measured footprints totaled 745 MiB. All 51 readings with no game running still had a pending plan. There were 43 intervals with at least 32 MiB/s of host swap writes. Other applications contribute to that total. This sample shows intermittent four-game capacity. It spans the initial rollout and cannot establish sustained throughput or the effect of any one change.

## How the next move is chosen

[The supervisor](rolling.py) takes a batch of proposed variations, checks for duplicate plans, and submits the batch through the shared scheduler. It verifies the plan digest, receipt and comparison time before scoring. A strict improvement supplies the parent for the next batch. Ties keep the current parent. A blocked action cannot win the comparison. An infrastructure failure gets one retry. Other games already in progress keep their orders.

A single file lock prevents two supervisors from issuing the same work. Each batch releases its shared save lock before the next batch, so checkpoint writers get a turn. The supervisor submits up to four early, three timing and three production plans across the three searches. The [shared memory budget](../README.md) controls how many can actually start. The supervisor pauses new batches below 12.5 GiB of disk space. When it exhausts a search it waits for new proposals and avoids repeating identical tests.

[Storage](storage.py) keeps promoted routes and recent trials in their working format. For older, unpromoted loop trials it verifies each compressed copy byte for byte by digest before retiring the bulky original. Small receipts and minute counters stay readable. On APFS a matching starting save can share storage with its source while remaining independently editable.

## Check or operate the queue

From this directory, the tests run offline using temporary synthetic plans, receipts and files. They cover parent selection, ties, restarts, duplicate suppression, graceful stopping and archive integrity.

```sh
python3 -B -m unittest discover -v
```

A live run requires the original local scheduler, controller, Factorio installation, exact source saves and measurement logs. The shareable repository contains the supervisor, generators, tests and recorded summaries. The following command is for a prepared host only.

```sh
python3 -Bu rolling.py "$SPRINT" "$SEARCH" "$CONTROLS"
```

The arguments identify the original strategy folder, the late search folder and the isolated control-checks folder. Under the control folder, `rolling/early.json`, `rolling/blue.json` and `rolling/extra.json` show the current batch. The corresponding JSONL files preserve measured comparisons. The scheduler records starts and terminal evidence in `supply-history.jsonl`. The Watch header counts running processes separately from queued work. A queue can reach zero while all plans in a batch are playing.

Create `rolling/STOP` under the control folder to let admitted batches finish and prevent another batch. To pause just one search, create `rolling/PAUSE-early`, `rolling/PAUSE-blue` or `rolling/PAUSE-extra` there. Removing a per-search pause lets the running supervisor continue. After a full stop, remove the stop marker before starting the supervisor again.
