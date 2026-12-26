# From the first drill to the rocket silo

The [opening study](outputs/Opening%20findings.md) compares the practice agents with the recorded map openings. The [five checkpoints](outputs/Five%20checkpoints.md) follow production through the end of the game. Read the [refinery budget](outputs/Refinery%20budget.md) and [launch plan](outputs/Next%20launch%20strategy.md) for the assumed recipe costs and research order.

From this directory, run the following with Python 3.10 or newer.

```sh
python3 -B work/phases/all_checks.py
python3 -B work/practice/feedback.py
python3 -B -m unittest discover -s work/practice
python3 -B -m unittest discover -s work/grading
```

The first command checks 15 groups of calculations. The second uses selected receipts to reconstruct the two drill intervals. Private token fields were removed from those receipts. The [practice notes](work/practice/READ-EVIDENCE.md) explain how to distinguish a requested build from a successful one.

The original [calculation notes](work/phases/README.md) describe the frozen inputs. Some extraction scripts require the original archives. To obtain the human records, follow the [source guide](../../runtime/records/README.md). The offline checks use the included samples.
