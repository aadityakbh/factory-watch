# Opening, production and finish experiments

Start with [Opening replay](Opening%20replay.html) for a 30-second comparison of two routes to the first iron plate. [Opening runs](Opening%20runs.html) lets you move between branches at the same game time and compare drill placement and production. Open either downloaded HTML file directly in a browser. Both include their data and work offline.

## Check the evidence

Run from the repository root with Python 3.10 or newer.

```sh
python3 -B runs/replays/packets/verify.py
```

The verifier checks the five ZIPs and both displays against their SHA-256 digests. It checks the assisted launch logs, extracts the recorded trials into temporary directories, runs their Python checks and recalculates the assembly allocation. It needs no game installation or network connection.

To regenerate 14 opening proposals from the recorded first split and rerun all 131,072 modeled schedules, use the following command on macOS or Linux with a C++17 compiler.

```sh
python3 -B runs/replays/packets/verify.py --rebuild
```

The local rebuild matched all 14 proposals and all six capacity output files byte for byte. The opening archive also supports a longer search from scratch. Extract it separately and follow its README.

## What each archive establishes

| Archive | Result | Evidence to inspect |
| --- | --- | --- |
| [Opening search](Opening%20search.zip) | Eight of 25 trials met all five production deadlines. Six also placed 15 drills by minute 12. | `Ranked checks.csv`, `Gate outcomes.csv`, plans and tick logs |
| [Checkpoint tests](Zaspar%20checkpoint%20tests.zip) | Two restored games matched the continuous run for 35 actions each, covering 7,319 and 6,479 resumed ticks. | `comparison.csv`, `receipts.json`, decision and route logs |
| [Industry trials](Industry%20trials.zip) | Five verified routes reached minute 72. The delivery route used 86 of 100 blue packs and had 48 drills mining. | `pace.csv`, `trials.csv`, five sets of full replay logs and an allocation model |
| [Lab replay logs](Lab%20replay%20logs.zip) | A separate 15-lab route used 90 of 100 blue packs at minute 72. The check covers 4,854 orders and 16 samples. | `manifest.json`, `furnaces.csv` and five logs for the selected route |
| [Factory capacity](Factory%20capacity.zip) | The model budgeted 100 rocket parts in 594 schedules. Only 16 met that budget under every stress test. These are projections. | `Factory capacity/README.md`, model source, inputs and sensitivity tables |

The lab archive preserves the recorded data and fixes three relative links in its notes. The trial counts describe separate experiments. Several share the same map or route prefix, so adding the totals would overstate the number of independent tests.

## Assisted finish

[Reference log](launch/reference.txt) and [revised log](launch/revised.txt) cover a separate Factorio 2.0.77 replay experiment. It kept the opening of [Zaspar’s recorded run](https://www.speedrun.com/factorio/runs/yvk04e8m) and used tools to change the ending. Victory moved from tick 426,719 to 424,788, a gain of **1,931 ticks or 32.183 game seconds** at 60 ticks per second. This result makes no claim about human real-time performance. The [uninterrupted scripted practice win](../zaspar/README.md) was a different experiment on a migrated map.

```sh
python3 -B runs/replays/packets/launch/check_launch.py
```

The original log hashes matched their archive manifest before export. Each copy omits eight lines of host, path and environment details. Every observer line is unchanged. The adapted check verifies the exported hashes, version, minute coverage, sampled game speed, launch sequence and victory flag. The game reports victory before it updates the launch counter in that callback.

These files contain no playable saves or game installation. The checks test the consistency of the supplied evidence. They cannot authenticate authorship, reproduce the original controller in the game or establish independent performance on an unseen map.
