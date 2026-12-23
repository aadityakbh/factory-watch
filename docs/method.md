# Method and limits

## What happened in Factorio

The experiment uses a known practice map from [Zaspar’s run](https://www.speedrun.com/factorio/runs/yvk04e8m), migrated to Factorio 2.1.28. Each trial runs one scripted engineer from the same saved factory at 58:32.617. The target is game minute 68. Each controller step has 3,300 ticks, or 55 game seconds, including travel. The controller records a timeout on the first tick beyond that limit. A timeout does not show the plan could never work.

The original runner uses the game’s test mode and direct scripting APIs. It checks visible, charted targets and entity reach for transfers, verifies that the amount removed matches the amount added, and checks game speed, cheat mode and character modifiers. The engineer walks and crafts. The planner already knows the map and intended stops. Factory-wide counters measure the results. Tick-level control and accelerated wall-clock execution make these assisted practice trials. The trials are ineligible for a human leaderboard and give no estimate of performance on unseen maps.

The offline verifier checks requests, step order, ticks, transfer quantities, recorded shortages and outcome fields. Verifying those records does not recreate visibility, collision or inventory state. Only the original game simulation exercises those rules.

## Search procedure

1. Initialize a fresh tree with seed 22. Each decision chooses an input quantity, a furnace count or the next stop. The [heuristic](../factorio_search/planner.py) estimates walking time, waits and late deliveries using fixed map geometry and hand-set constants.
2. Run 36,000 search visits. The [tree](../factorio_search/tree_search.py) favors a high mean score and adds an exploration bonus weighted by prior preference. It breaks exact ties with a seeded random number generator.
3. Select six complete routes ranked by mean score, then visit weight and discovery order. Each route in the batch must have a distinct quantity pair and distinct opening pair of stops.
4. Measure the six routes. Back up each reward to the route and all of its ancestors. The update weight is the route’s existing visit weight plus 40. Each initial selection had two visits, so its measurement received the weight of 42 visits. It is still one game observation.
5. Run another 12,000 visits. Exclude all previously tried routes and choose six more. After playing the second batch, the original search applied those scores and ran another 12,000 visits. The final total is 60,000 visits to 3,143 distinct routes. No third batch ran.

The PUCT selection rule uses the following score for each child.

```text
child_mean + 1.8 × child_prior × sqrt(max(1, parent_weight)) / (1 + child_weight)
```

## Why the original feedback was effectively binary

An unfinished plan scores zero. A completed plan must record at least 28 engines produced, four sulfur produced and four sulfur held. The original rule then uses green science consumption, iron production and the time of the final action.

```text
score = 0.35 + 0.30 × (green_used − 780) / 50
             + 0.17 × (iron − 29,500) / 1,100
             + 0.18 × (239,064 − last_tick) / 12,000
reward = min(0.999, max(0.01, score))
```

The four completed first-batch routes scored approximately 1.080, 1.038, 1.056 and 1.014 before clipping. All became 0.999. Two timeouts scored zero. The replay preserves that rule to reproduce the original decisions.

## Comparing alternatives

Each comparison uses the same initial six routes, geometry, seed, visit budget and exclusion list. Only the updates between batches change.

| Variant | First-batch feedback |
| --- | --- |
| Recorded | Original capped scores, including two zeros |
| No updates | Omit scores and their weights |
| Equal scores | Give each route the mean score, 0.666, at the original update weight |
| Research fraction | Use advanced circuit progress at the deadline, with zero for timeouts |

The research variant checks whether distinguishing the four successful routes changed selection. It chose the same six routes in the same order here. Equal scores preserve update weights while removing route-specific credit. No updates also removes the weights. “Changed” counts new routes in the set of six, ignoring rank changes.

The alternative batches were generated before collecting the additional game outcomes. Only five routes were missing from the original logs. Before testing these, the runner repeated [uct68-2-3](../runs/data/traces/uct68-2-3.jsonl) in an isolated profile. Six output files matched byte for byte, covering decisions, action events, supply, production milestones, machine states and flows. The repeat is excluded from the results. The same version, checkpoint, controller and tick limit were used for each additional route.

A route can appear in more than one batch. The report looks up the entire ordered route, never just its rank or score. Completion uses all six attempts. Means use only trials with an observed minute 68 sample. A batch with more timeouts can look better on the surviving trials, so read the completion column first. The comparisons share observations from one map and seed. They cannot establish a general advantage, a faster rocket launch or performance on unseen factories.

## Offline replay time

[`replay()`](../factorio_search/experiment.py) runs the first 36,000 visits once. Before applying feedback it uses [`Search.fork()`](../factorio_search/tree_search.py) to give each control an independent copy of the tree and random generator state. Each control runs 12,000 more visits and releases its copy. The original search still reports **60,000 visits**. Total work across the original and three controls fell from 204,000 to 96,000 visits. Standalone `propose()` still starts fresh.

On CPython 3.14.3, median wall time fell from **2.53 s to 0.98 s**. Both versions ran in one process with inputs preloaded, one warm-up each and six timed pairs alternating which version ran first. Every result matched. Timing depends on hardware and load. This measures only offline search replay and excludes file loading, trace verification and Factorio.

To benchmark a revision, run this from its project root.

```sh
python3 -B - <<'PY'
import gc
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from factorio_search.experiment import replay

data = Path("runs/data")
positions = json.loads((data / "stops.json").read_bytes())
trials = json.loads((data / "trials.json").read_bytes())
expected = replay(positions, trials)
times = []
for _ in range(6):
    gc.collect()
    start = perf_counter()
    result = replay(positions, trials)
    times.append(perf_counter() - start)
    assert result == expected
print(f"Median replay time {median(times):.3f} s")
PY
```

## Reproduce the selection without reading the answers

From the project root, the following code regenerates the second batch using only map positions and six scores. It never loads the selected routes or trial results.

```python
import json
from pathlib import Path
from factorio_search.experiment import propose

positions = json.loads(Path("runs/data/stops.json").read_text(encoding="utf-8"))
scores = (0.999, 0.999, 0, 0.999, 0.999, 0)
recorded = propose(positions, scores)
control = propose(positions, None)
print(len(set(recorded) - set(control)))  # 2
```

## Use the search with another evaluator

The tree has no file or game dependencies. Supply ordered choices with prior weights and a score estimate for each complete plan. Replace the illustrative measurements with observations from your own evaluator on a scale from zero to one.

```python
from factorio_search.tree_search import solve

def choices(path):
    return [] if path else [("boilers", 1), ("plastic", 1)]

def estimate(path):
    return 0.8 if path[0] == "boilers" else 0.6

tree = solve((), choices, estimate, visits=40, seed=5)
print(tree.best_action())  # boilers
tree.update(("boilers",), 0.0, weight=50)
tree.update(("plastic",), 1.0, weight=50)
tree.run(120)
print(tree.best_action())  # plastic
```

A tree retains its statistics in memory. A new call to `solve` starts fresh. The wider workflow archives plans, results and checkpoints, and agents choose what to carry forward. The portable replay trains no model and runs no live scheduler.
