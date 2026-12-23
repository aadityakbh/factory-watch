# What counts as progress?

**The game objective is a rocket launch that Factorio records as a victory.** To count one complete game, the evidence must follow the same attempt from the initial practice save through the native victory event. A launch from a save with 99 parts built tests an ending.

| Question | Evidence | Limit |
| --- | --- | --- |
| Did the scripted route win? | [Victory event](../runs/replays/zaspar/continuous/ascent.jsonl), [last action](../runs/replays/zaspar/continuous/last-action.json) and [timeline](../runs/replays/zaspar/continuous/timeline.csv) | One assisted win on a known map |
| Did feedback affect the search? | [Compare the routes](experiment.md) with measured outcomes under the same controller and checkpoint | One seed and map, overlapping route sets |
| Did the factory get faster? | Compare cumulative science made and consumed at the same game minute across [selected routes](../analysis/swarm/README.md) | Routes can differ in several ways |
| Did replay preserve behavior? | [Replay digests](../analysis/swarm/replays.csv) and [repeat check](../runs/data/checkpoint.json) | Matching saved logs describe only recorded signals |

## Record target

The target is to beat [JeHor’s 1:42:41 solo Any% run](https://www.speedrun.com/factorio/runs/y8ovjjwm) autonomously, under equal or harder settings, without cheats or human intervention. The benchmark uses elapsed real time. The [three eastern replays](../runs/replays/east/README.md) compare production at the same game minute on an older practice map. Practice on JeHor’s starting map is a separate experiment. None of these comparisons establishes a record.

## Integrity boundaries

The scripted route uses known map information, tick-level control and accelerated execution. The controller checks reach, charted targets and transfer quantities. The evidence checker can inspect recorded requests and events. It cannot reconstruct all collisions, visibility or inventory state. Read the [method](method.md) for the exact checks.

Report game time separately from wall time. Keep partial attempts, checkpoint variants and repeated verifications out of the full-win count. Include timeouts in the completion denominator and leave missing deadline measurements empty. A scheduler error is a system stop. A rejected proposal never started. The experiments establish neither speedrun eligibility nor performance on a new map.
