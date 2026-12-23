# Factory Watch game wall

From the repository root, run the viewer with Python’s standard library.

```sh
python3 -B runtime/watch/live/monitor.py
```

Open [the wall](http://127.0.0.1:8766/). Pick a group and press **Play** to start at the shared checkpoint. Drag the map clock to compare the last observed actions at the same time. **Focus** shows one route and its delivery order. Press **End** for the outcome.

The default view reads [29 recorded traces](../../../runs/data/traces/) in five groups. Each group compares up to six plans. The runs can have different real start times. Step numbers match the zero-based logs. Trails connect observed positions and can skip movement between actions. The seven stopped routes freeze at their last action. Earlier samples from those runs cannot give a minute 68 score. A pass means the assigned actions finished.

**Swarm archive** opens the separate [historical report](../../../analysis/swarm/README.md) at [`/swarm`](http://127.0.0.1:8766/swarm). This page always uses the saved study.

## Watch your own logs

Replace the example paths with experiment folders from a compatible one-engineer run. Repeat `--run-dir` up to six times. The optional `--scheduler` flag enables the [Swarm analytics tab](http://127.0.0.1:8766/#swarm). Either flag switches off the 29 recorded traces.

```sh
python3 -B runtime/watch/live/monitor.py \
  --run-dir experiments/run-a --run-dir experiments/run-b \
  --scheduler .
```

- Each experiment folder contains `profile/script-output/` with `decision.txt`, `route.jsonl`, `supply.jsonl` and `gates.jsonl`. A numbered `plan.jsonl` beside `profile/` adds request details. Missing samples leave fields blank. A card stays visible when its log stops changing.
- The scheduler root contains `supply-history.jsonl`. The tab reads trial IDs, times, status and stop reasons. It follows checkpoint parents under `experiments/<id>/checkpoint.json`. A terminal record takes precedence over a start. A start without a result needs a decision frame updated within 15 seconds to count as running. This is a freshness estimate. Other pending starts are unconfirmed.
- Use trusted local logs. The server binds to loopback and serves a fixed list of routes. Other local users can see the displayed fields. Stop it with Ctrl+C.

## How the feed works

[monitor.py](monitor.py) exposes `/api/live-only`. [current.js](current.js) reads the recorded batch once or polls the selected folders once a second. [watch_now.py](watch_now.py) prepares the cards. [stream_data.py](stream_data.py) reads bounded log tails, matches plan steps to receipts and translates the original decision format. Its seven columns contain relative tick, step, operation, an unused field, x, y and another unused field. The controller starts at map tick 751 and stores coordinates in units of 1/256 tile.

[swarm/data.py](swarm/data.py) serves scheduler history through `/api/swarm` only when configured. This feed carries no archived benchmark or scaling results. The original installation also discovered game processes and combined several private scheduler roots. This port keeps the six-card viewer, position decoder, action labels and scheduler log. It omits process discovery, the large embedded race archive and machine-specific launch tools. It never launches Factorio or a model.

```sh
python3 -B -m unittest discover -s runtime/watch/live
```
