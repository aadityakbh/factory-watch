# Run index

[Full win](wins/README.md) · [Failures](failures/README.md) · [Replay checks](replays/README.md) · [Swarm ledger](../analysis/swarm/outcomes.csv) · [Trial format](data/README.md)

## The minute-68 experiment

Each ID opens the action trace for one route from the same saved factory. **22 of 29** finished the assigned plan. A dash means there was no minute-68 sample. The tick is the time of the last recorded action. Research measures progress toward advanced circuits.

The 12 presets and 12 search routes also appear in the swarm ledger under `trial`. The five extra controls were run separately. The repeat of `uct68-2-3` checked [six raw file hashes](data/checkpoint.json) and is excluded. [How to interpret these groups](../docs/experiment.md)

### Preset routes

| Trial | Result | Last tick | Green used | Research |
| --- | --- | ---: | ---: | ---: |
| [science68-0-14](data/traces/science68-0-14.jsonl) | Passed | 236,392 | 813 | 85.582% |
| [science68-1-14](data/traces/science68-1-14.jsonl) | Passed | 235,564 | 812 | 85.082% |
| [science68-2-14](data/traces/science68-2-14.jsonl) | Passed | 238,069 | 813 | 85.582% |
| [science68-3-14](data/traces/science68-3-14.jsonl) | Timed out | 215,508 | — | — |
| [science68-4-14](data/traces/science68-4-14.jsonl) | Timed out | 214,061 | — | — |
| [science68-5-14](data/traces/science68-5-14.jsonl) | Passed | 235,445 | 812 | 85.082% |
| [science68-0-16](data/traces/science68-0-16.jsonl) | Passed | 237,386 | 816 | 87.082% |
| [science68-1-16](data/traces/science68-1-16.jsonl) | Passed | 235,594 | 818 | 87.396% |
| [science68-2-16](data/traces/science68-2-16.jsonl) | Passed | 239,063 | 816 | 87.082% |
| [science68-3-16](data/traces/science68-3-16.jsonl) | Timed out | 215,508 | — | — |
| [science68-4-16](data/traces/science68-4-16.jsonl) | Timed out | 214,061 | — | — |
| [science68-5-16](data/traces/science68-5-16.jsonl) | Passed | 235,475 | 818 | 87.469% |

### Tree search

| Trial | Result | Last tick | Green used | Research |
| --- | --- | ---: | ---: | ---: |
| [uct68-1-0](data/traces/uct68-1-0.jsonl) | Passed | 222,565 | 828 | 93.082% |
| [uct68-1-1](data/traces/uct68-1-1.jsonl) | Passed | 222,565 | 828 | 93.082% |
| [uct68-1-2](data/traces/uct68-1-2.jsonl) | Timed out | 222,377 | — | — |
| [uct68-1-3](data/traces/uct68-1-3.jsonl) | Passed | 222,565 | 824 | 91.082% |
| [uct68-1-4](data/traces/uct68-1-4.jsonl) | Passed | 222,565 | 824 | 91.082% |
| [uct68-1-5](data/traces/uct68-1-5.jsonl) | Timed out | 221,779 | — | — |
| [uct68-2-0](data/traces/uct68-2-0.jsonl) | Passed | 222,565 | 828 | 93.082% |
| [uct68-2-1](data/traces/uct68-2-1.jsonl) | Passed | 222,565 | 824 | 91.082% |
| [uct68-2-2](data/traces/uct68-2-2.jsonl) | Passed | 222,565 | 828 | 93.082% |
| [uct68-2-3](data/traces/uct68-2-3.jsonl) | Passed | 222,565 | 825 | 91.582% |
| [uct68-2-4](data/traces/uct68-2-4.jsonl) | Passed | 222,565 | 824 | 91.082% |
| [uct68-2-5](data/traces/uct68-2-5.jsonl) | Passed | 238,865 | 828 | 93.082% |

### Additional controls

| Trial | Result | Last tick | Green used | Research |
| --- | --- | ---: | ---: | ---: |
| [withheld-4](data/traces/withheld-4.jsonl) | Passed | 222,565 | 824 | 91.082% |
| [withheld-6](data/traces/withheld-6.jsonl) | Passed | 238,894 | 828 | 93.082% |
| [equal-1](data/traces/equal-1.jsonl) | Timed out | 222,507 | — | — |
| [equal-2](data/traces/equal-2.jsonl) | Passed | 222,565 | 828 | 93.082% |
| [equal-5](data/traces/equal-5.jsonl) | Passed | 222,565 | 828 | 93.082% |
