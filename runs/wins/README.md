# One full practice win

A scripted engineer played continuously from the starting world through Factorio’s victory event. The rocket launched at tick **18,295,630** after **84:42:07** of game time. The prepared sequence took 49:38 on the computer with acceleration. That clock excludes planning and earlier attempts.

[Open the report](../replays/zaspar/report.html) · [Victory event](../replays/zaspar/continuous/ascent.jsonl) · [Final receipt](../replays/zaspar/continuous/last-action.json) · [Timeline](../replays/zaspar/continuous/timeline.csv)

## How many wins are recorded?

The [launch audit](launch-audit.md) covers 6,493 experiment folders across ten monitored locations. Of 29 victory events, one came from the initial practice save. The other 28 came from one late checkpoint. See [the 29 records](launches.csv).

The operator's full-win indicator checks the current continuous-run receipt. It can only show zero or one. The audit checked all available launch events independently of that indicator.

## What else reached a launch?

The two displayed batches are selected comparisons. Additional repeats and incomplete receipts appear in the audit.

| Experiment | Launches | Starting condition |
| --- | ---: | --- |
| [Six endings](../replays/zaspar/endings/watch.csv) | 4 of 6 | Shared save at 99 parts |
| [Follow-up endings](../replays/zaspar/endings/follow-up.csv) | 17 of 20 | Same save, includes repeats |
| [Assisted finish](../replays/packets/README.md#assisted-finish) | Reference and edited ending | Human replay with a revised ending in 2.0.77 |

These are separate endpoint checks. Count the uninterrupted scripted win once. The [minute-68 trials](../README.md) end much earlier.

From the project root run `python3 -B runs/replays/zaspar/verify.py`. See [the replay guide](../replays/README.md) for the full log audit.
