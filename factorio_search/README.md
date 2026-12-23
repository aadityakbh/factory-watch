# How the strategy carries forward

Each game has one engineer. The swarm tries different routes in separate copies of the same factory. There are two ways an earlier result can affect the next attempt.

1. **Within the recorded two-batch search**, the planner ranks possible routes. The first six measured scores change the weights along the branches those routes used. The search then explores again and chooses six new routes. A new call to `solve` starts with an empty tree. The saved scores let the replay reconstruct the earlier decisions.
2. **Across experiments**, agents choose which route and checkpoint to extend. Saved plans, action logs and measurements let a later attempt reuse work. The scheduler also skipped [eight matching failed prefixes](../analysis/swarm/skips.csv) after checking that the starting save, controller and planned actions matched.

No shared model weights were trained. The broader scheduler and its save files are outside this package. The two-batch search describes one specific experiment. Other queues tried different strategies.

## What gets optimized?

The [planner](planner.py) varies 14–19 inputs per assembler, the number of furnaces visited to collect 780 plates and the order of seven supply stops. Picking up engines early can strand the engineer waiting for the twelfth unit. Delivering science late can leave labs idle. The planner estimates walking and waiting, then scores the proposed route. The controller measures the result in game.

For example, the [fourth route](../runs/data/traces/uct68-2-3.jsonl) and [its alternative](../runs/data/traces/withheld-4.jsonl) used the same 18 inputs and 24 furnaces. Swapping two stops changed green science consumption from 824 to 825 by minute 68. That was the only research gain in the comparison.

## Change one layer at a time

| File | What it owns |
| --- | --- |
| [tree_search.py](tree_search.py) | Reusable tree, prior weights, exploration and observation updates |
| [planner.py](planner.py) | Map geometry, candidate actions, travel estimates and route diversity |
| [experiment.py](experiment.py) | Search budgets, seeded decisions, reward and replay |
| [evidence.py](evidence.py) | Checksums, event order, quantities and timeout checks |
| [results.py](results.py) | Exact route matching and group summaries |

[Run a search without reading the recorded answers](../docs/method.md#reproduce-the-selection-without-reading-the-answers) or [supply your own evaluator](../docs/method.md#use-the-search-with-another-evaluator). The [live player](../runtime/agent/route.py) is separate from this experiment.
