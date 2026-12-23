# Six labs on JeHor’s practice map

**By minute 26, the labs had used 84 green packs against JeHor’s 54. All 40 electric drills had stopped mining.** The six labs were still consuming supplies delivered earlier. Engine research stood at 80.31%. The test ended before a launch.

This is one selected checkpoint experiment, `jr-watch-reserve`. It measures a research tradeoff. It cannot establish an overall lead, a finish time or a repeatable gain across maps.

[Compare the twelve-lab follow-up](twelve.md) to see how redistributing six red packs changed green science use at minute 28 and why the advantage disappeared by minute 30. The same offline command checks both studies.

[See the 34-minute handoff between Watch and Player](handoff/README.md) for a separate 13-drill opening. The engineer collected 464 copper plates while waiting for inserters. The report checks which orders both routes reused and explains why a minute-by-minute power count missed earlier shortages.

[Follow the water line into sulfur production](sulfur/README.md). The 47-minute trial and the separate branch that reused the line each have an offline check.

## Check the result offline

From the repository root, run `python3 -B runs/replays/jehor/verify.py` with Python 3.10 or newer. The checker uses the standard library and the [archived JeHor samples](../../../runtime/watch/desktop/jehor-scale.json). It checks the plan against recorded actions and prints every two-minute comparison through minute 26. No game, save file or account is needed.

Each pair below shows **practice / JeHor** at the same game minute. Packs are cumulative amounts used by labs. The other columns count items made. The drill column includes uninstalled drills.

| Minute | Red used | Green used | Iron plates | Gears | Electric drills |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 164 / 192 | 0 / 0 | 7,551 / 9,319 | 890 / 2,127 | 44 / 86 |
| 22 | 197 / 217 | 0 / 0 | 8,975 / 12,505 | 1,073 / 2,879 | 44 / 94 |
| 24 | **245 / 229** | **36 / 0** | 10,174 / 16,215 | 1,073 / 3,658 | 44 / 114 |
| 26 | **293 / 284** | **84 / 54** | 10,754 / 19,956 | 1,073 / 4,496 | 44 / 142 |

From minute 24 to 26 the green pack advantage narrowed from 36 to 30. The iron deficit grew from 6,041 to 9,202 plates. Gears stopped increasing at minute 22. The earlier research gain depended on a finite supply of components.

## What fed the labs

1. The engineer picked up **120 belts** in two withdrawals of 60, and **103 inserters** in batches of 13, 50 and 40. Those amounts come from the game’s `moved` field on completed orders.
2. Eight assemblers each received 12 belts and 12 inserters. Each produced 12 green packs. All 96 packs reached the labs. The labs consumed 84 by the cutoff.
3. Three extra labs joined the original three at 21:33.95. At minute 22 three labs still lacked packs. Each of the six received 16 green packs across four deliveries plus red science. All six were working at every whole minute from 23 through 26.

**Power and output space were separate constraints.** The [power log](power-gap.txt) recorded 24 one-second samples with at least one low-power or unpowered drill. At minute 21 all three installed labs reported low power. By minute 24, 19 of 40 drills were mining. At minute 26 all 40 had energy, but all reported a blocked destination and 40 stone furnaces had full outputs. The next test should unload those furnaces before mining stalls and measure whether research keeps advancing.

## Where the evidence starts and stops

The [receipt](receipt.json) identifies attempt `checkpoint-559ugbng`. It resumed `checkpoint-k9gwyynk` from `jr-weave` at tick 39,629 (11:00.48), immediately after zero-based order 783. The [plan](plan.jsonl.gz) has 784 opening orders and 813 resumed orders. The [opening events](prefix-route.jsonl.gz) and [resumed events](route.jsonl.gz) include waits as well as completed work. The 8.425 seconds in the result measure the resumed test only.

[Production](supply.jsonl) covers minutes 1–26. [Machine state](machines.jsonl.gz) starts at minute 11. [Science observations](gates.jsonl) start at minute 20. Missing earlier observations stay blank in the comparison. File checksums in the receipt apply to uncompressed bytes.

During export, the local save hashes, controller, original plan prefix, scheduler history and engine completion at the cutoff were checked. The saved opening matched 38,879 decisions of its parent. The resumed section recorded 53,970 decisions. Their digests are included. The full decision logs and game files stay outside the checkout. The portable check verifies this evidence package only. An uninterrupted replay of this plan from the opening would be a separate test.

The controller used JeHor’s archived initial terrain in Factorio 2.1.28. [JeHor’s reference run](https://www.speedrun.com/factorio/runs/y8ovjjwm) used 2.0.28. Later terrain generation can differ. This practice result is separate from the [older eastern routes](../east/README.md) and carries no record eligibility.
