# What a stopped replay can teach us

We replayed the earlier **84:42:07** practice win from the original map to test a different final circuit delivery. We released its seat for shorter experiments after 12 minutes and 7 seconds of real time. The last game event was at **20:39:28**. The replay never reached the changed ending. It contributed **zero wins** and tells us nothing about how fast that ending would be from the start.

We retained 4,461,312 consecutive decisions matching the earlier run. Route and production events must agree on action, tick and step, and each observation must fall inside the matched prefix. [The saved observations](observed-prefix.json) include four processors, four batteries, six yellow packs made and zero yellow packs used. The [earlier victory and ending tests](../../../runs/wins/README.md) have separate receipts.

## What to try next

The [adviser](advice.py) turns verified milestones into [two proposed comparisons](proposals.json). Team Review shows the proposals. They do not change another game’s commands. Each proposal identifies the receiving run and comparison tick.

| Receiving run | What happened | Test and acceptance condition |
| --- | --- | --- |
| Blue science trial | Used all 132 packs it made | Start the next batch earlier. Use more than 132 by tick 261,323. |
| Four-processor trial | Produced acid but no batteries | Finish Battery research and retain at least four processors by tick 640,694. Measure any delay to low-density structures. |

The four-processor plan spent its final research period on low-density structures. Even if we switched to Battery research after processing units and delivered every available pack, we would need **at least 19 additional red and 23 additional green packs**. The [calculation](battery-check.json) gives green science the benefit of a slightly later measurement. Inventory, power and transport could increase that shortfall. A recipe working on a different route does not establish feasibility here.

## Why the lead changed

The [seven original-map runs](swings.json) contain six distinct decision histories between electric drills 25 and 50. Repeated sections count once when comparing histories.

| Comparison | Observation | Interpretation |
| --- | --- | --- |
| First chemical plant to 500 green packs used | One route placed the plant 12m 40s earlier, then appeared about 1m late at 500 green | Zaspar reached those two milestones in the opposite order. Treat the times separately. At minute 44 this route had used 535 green packs against 639. |
| Burners 8 to 16 | 79.50s against 33.48s | A real loss of 46.02s. The player spent 18.77s waiting for a drill. |
| Electric drills 25 to 50 | 323.03s against 178.43s on the selected route | A real loss of 144.60s. Coal trips took 156.73s including travel. The factory still needs that fuel. |

We tried [three changes to coal delivery](coal-result.json) from the same save. Two delayed drill 50. The quickest improved placement by 157 ticks, about 2.62s. At minute 24 it had 41 active miners against 48 and 769 circuits against 798. Both routes used 45 green packs. **We kept the original plan.** The [Watch cards](../../watch/desktop/README.md) now keep placement and pack-use comparisons separate and show exact interval changes in Log.

## Reproduce the analysis

From this folder with Python 3.10 or later, run the following offline. The first command regenerates the proposals from the saved observations. The tests compare the result with the included JSON and check bad evidence, changed decisions, missing receipts and timing calculations. Three optional tests need the original local game logs.

```sh
python3 -B advice.py observed-prefix.json
python3 -B -m unittest discover -v
```

The portable tests check the supplied evidence and analysis. Independently auditing the complete controller stream requires the original logs, which are too large for this snapshot. Set `FACTORY_ARCHIVE` to the parent of the dated project folders and `FACTORY_CONTROLS` to the original control experiment directory to enable the three archive tests.

| Module | Role |
| --- | --- |
| [continuous.py](continuous.py) | Stage one pinned setup, acquire a shared seat and check a complete native victory. An existing request prevents another start. |
| [learning.py](learning.py) | Follow new route and production rows up to the verified decision boundary. |
| [preserve.py](preserve.py) | Recheck a requested stop against the original decision stream, then recover only matched observations. |
| [battery.py](battery.py) | Check the research shortfall against the original plan, lab inventory and recipe records. |
| [swings.py](swings.py) and [coal_trial.py](coal_trial.py) | Reconstruct comparable action intervals and evaluate the three fuel variants. |

For an original archive, set `SPRINT` to the directory containing the practice controller, its experiments and the scheduler. These commands read the evidence without starting a game.

```sh
python3 -B preserve.py "$FACTORY_CONTROLS" "$SPRINT"
python3 -B battery.py --root "$FACTORY_ARCHIVE"
```

A complete run would additionally need a matching decision stream through the ending, a native victory, a later 100-part and one-launch confirmation, and a successful engine exit. The read-only command `python3 -B continuous.py --verify "$SPRINT" "$FACTORY_CONTROLS"` rejects the stopped replay as expected. Running a new game requires the licensed game, the original map, pinned actor, controller, practice data and local scheduler. The bundled tests never request a seat.
