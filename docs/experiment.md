# Factorio route search

**Feedback changed two of six route choices.** At minute 68, the six routes selected with feedback averaged **0.083 percentage points** more advanced circuit research than the six selected without updates. Both batches completed all six routes and reached the same best result. Only one route showed a research gain. Its labs used one more green science pack.

This is a reproducible case study on one known map and one search seed. Each distinct route in the comparison was tested in Factorio. The replay checks the exported action logs and reruns the selection algorithm offline.

## Run it

From the repository root, run these commands with Python 3.10 or later. The code uses only the standard library. No network connection, credentials or game installation are required.

```sh
python3 replay.py
python3 -m unittest -q
```

Use `py -3` instead of `python3` on Windows. The replay checks 4,478 logged action events and 1,475 completed transfers. It reproduces the 12 recorded search selections and compares each alternative batch with the measured game outcomes.

## Results at minute 68

| Feedback used to choose batch two | Routes changed | Finished | Mean research | Mean green packs used | Mean iron plates |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded feedback | 0 | 6/6 | 92.166% | 826.17 | 30,401.33 |
| No updates | 2 | 6/6 | 92.082% | 826.00 | 30,401.17 |
| Equal scores | 3 | 5/6 | 91.982% | 825.80 | 30,512.00 |
| Research fraction | 0 | 6/6 | 92.166% | 826.17 | 30,401.33 |

“Changed” counts replacements relative to the recorded batch. Means use completed trials. The comparison uses **11 distinct routes** across the four rows. When a route appears more than once, the rows share that observation. Differences use unrounded values.

The original scores were **0.999, 0.999, 0, 0.999, 0.999, 0**. The cap erased differences between the four successes. Using research progress instead distinguished those successes and still produced the same six choices. The original rule remains intact.

## Inspect the difference

Compare [the recorded fourth choice](../runs/data/traces/uct68-2-3.jsonl) with [its alternative](../runs/data/traces/withheld-4.jsonl). Both used 18 inputs per assembler and 24 furnaces. With feedback, the engineer visited the boilers before red science. The labs used 825 green packs versus 824. The other changed route [visited the plastic plant first](../runs/data/traces/uct68-2-5.jsonl) instead of [going to the boilers first](../runs/data/traces/withheld-6.jsonl). Both versions used 828 green packs.

Use JSON for the complete route lists and trial IDs. Supplying six scores in first-batch order generates proposals only. The archived observations stay unchanged.

```sh
python3 replay.py --json
python3 replay.py --scores 0 0.999 0.999 0 0.999 0.999
```

## Review or reuse

- [How the experiment works](method.md) explains the fixed checkpoint, controller constraints, scoring and comparisons.
- [How to read the data](../runs/data/README.md) covers the 24 original trials, five additional routes and the repeat check.
- [Run the selector without the answers](method.md#reproduce-the-selection-without-reading-the-answers) or [use the tree with your own evaluator](method.md#use-the-search-with-another-evaluator).
- [Search](../factorio_search/tree_search.py), [map assumptions](../factorio_search/planner.py), [experiment](../factorio_search/experiment.py), [verification](../factorio_search/evidence.py) and [results](../factorio_search/results.py) are separate modules. The [tests](../tests/) exercise both correct and altered inputs.

These are controller-assisted practice trials. The comparison measures an intermediate research milestone. It does not establish a faster rocket launch, generalization to new maps or an eligible speedrun.
