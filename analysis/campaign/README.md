# Campaign experiments, December 23–26

A faster start did not guarantee a faster finish. Crossfeed led Nearbank by 710 lab-seconds at minute 36, drew level at minute 40 and fell 74 lab-seconds behind by minute 52. A lab-second measures the work of one lab running at base speed for one second. [The production comparison](lines/README.md) traces the change to the supply lines and shows what the engineers tried next.

## Reproduce the results

Run these commands from the repository root with Python 3.10 or newer. The first checks a single saved-game comparison. The second checks all six studies.

```sh
python3 analysis/campaign/verify.py checkpoint
python3 analysis/campaign/verify.py
```

The [runner](verify.py) expands one study at a time into a temporary directory, checks the recorded evidence and removes the copy. Allow 200 MB of temporary disk space. The checks use the standard library and work offline. The [robot prototype](transport/robot-v1/README.md) also has 21 optional Lua 5.2 tests.

| Study | What the check measures |
| --- | --- |
| [cycle](cycle/README.md) | Compares smelting, assembler pickups and costs through the first 24 game minutes. |
| [transport](transport/README.md) | Tests four ways to reorder deliveries in a 135,436-order plan while preserving inventory and crafting constraints. |
| [lines](lines/README.md) | Compares matched factories through minute 52 and checks a separate robot construction trial against the recorded inventory changes. |
| [grenades](grenades/README.txt) | Verifies the first 5,692 orders and accounts for iron, coal and grenade production. |
| [checkpoint](checkpoint/README.txt) | Compares 377,249 decisions and 9,108 route events from a fresh start with the combined logs from a saved opening and its continuation. |
| [steam](steam/README.txt) | Checks that the next run preserved the first 5,692 orders, reached 5,950 and supplied water and fuel to the steam plant. |

## Read the comparisons

- [December 23 review](Factorio-swarm-review.md) explains why the existing 38 labs could no longer finish the required research within the practice limit.
- [Research timeline](Factorio-research.html) compares research on a common clock. [Recipe capacity](Launch-capacity-by-recipe.csv) lists machine assignments and the remaining handcrafting time under three assumptions.
- [Finish pace](Finish-pace.html) compares four practice routes and three winning reference recordings from minute 60 through minute 105. [Download the 322 observations](Finish-pace.csv).
- [Guided trajectory](Replay-trajectory.html) shows how production changed when the engineer matched a recorded path. [Download the 83 observations](Replay-trajectory.csv).

Open the HTML files locally after cloning. The practice trials, human recordings and construction calibrations are separate experiments. None of these checks establishes a new rocket launch.

The public export retains the analysis code, measurements and action receipts. It omits game files, local orchestration scripts and machine-specific launch arguments. The cycle, transport, lines and checkpoint file manifests cover this export. The checks for the underlying plans, events and observations still use the recorded values.
