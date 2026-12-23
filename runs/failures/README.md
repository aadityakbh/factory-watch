# Where attempts stopped

## Seven timeouts at the minute-68 checkpoint

All seven hit the 55-second action limit while waiting for 12 engines. A timeout includes travel. It establishes that the request missed its deadline. Later availability is unknown. No partial measurements enter the minute-68 means.

| Trial | Available / requested | Timeout tick |
| --- | ---: | ---: |
| [science68-3-14](../data/traces/science68-3-14.jsonl) | 6/12 | 215,508 |
| [science68-4-14](../data/traces/science68-4-14.jsonl) | 4/12 | 214,061 |
| [science68-3-16](../data/traces/science68-3-16.jsonl) | 6/12 | 215,508 |
| [science68-4-16](../data/traces/science68-4-16.jsonl) | 4/12 | 214,061 |
| [uct68-1-2](../data/traces/uct68-1-2.jsonl) | 11/12 | 222,377 |
| [uct68-1-5](../data/traces/uct68-1-5.jsonl) | 11/12 | 221,779 |
| [equal-1](../data/traces/equal-1.jsonl) | 11/12 | 222,507 |

The last event before the measurement gives the recorded reason. [See a worked example](../data/README.md#reading-a-trace).

## Other experiments

- In the [six endings](../replays/zaspar/endings/watch.csv), two hand-wiring routes lost a gun turret. In [20 follow-ups](../replays/zaspar/endings/follow-up.csv), two stopped when the engineer died and one lacked processing units.
- In the [swarm ledger](../../analysis/swarm/outcomes.csv), filter `state` for `cut` to inspect 625 route stops or `infrastructure` for 19 system stops. A further 23 entries were pruned before launch. [Eight repeated failures](../../analysis/swarm/skips.csv) identify the prior matching attempt.
- In the [earlier opening search](../replays/zaspar/openings/tests.csv), targets and checkpoints differ. Read each result against its own assigned deadline.

Some controlled trials appear in the broader ledger. Keep the groups separate.
