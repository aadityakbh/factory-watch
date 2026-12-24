# Factory expansion and construction robots

**Nearbank remains the control.** Crossfeed fell 74.43 required lab-seconds behind at minute 52. Its earlier lead over Nearbank had grown to 709.83 required lab-seconds at minute 36. By minute 40 both had completed the same required research, and seven of Crossfeed’s 25 labs lacked science packs. The engineer also built a working robot supply chain in a separate calibration on the Guide map. None of these short tests launches a rocket.

## Same map, same clock

These trials use the same Default start on seed 950356627. Production is cumulative at 24 minutes. Required research counts unboosted lab-seconds on the rocket-silo technology path. Work times run from the common empty queue at tick 35,329 through tick 86,399. Walking and handcrafting can overlap.

| Run | Iron | Copper | Circuits | Required research | Walking seconds | Handcraft seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Nearbank | 10,882 | 3,758 | 896 | 1,326.12 | 624.20 | 646.0 |
| Rollout | 7,447 | 2,194 | 379 | 1,451.08 | 465.08 | 405.5 |
| Peak | 9,573 | 2,472 | 489 | 1,387.22 | 549.60 | 488.5 |
| Crossfeed | 10,896 | 3,745 | 888 | 1,537.35 | 608.47 | 660.5 |

Handcraft time expands ingredient debits using base recipe times. The verifier checks queue state at each completed order. Rollout had 9,200 idle decision ticks and Peak had 1,491. The comparisons include multiple changes.

Peak completed all 1,826 orders by tick 84,908. All 574 transfers after the common Rowfeed opening reconciled against inventory changes. The east line finished at tick 53,552, about 5 minutes 24 seconds earlier than Rollout. The engineer withdrew 18, 16 and 40 plates per furnace. The 888 collected plus 894 held give 1,782 plates produced, compared with 660 in Rollout. Six furnaces lacked ore at minute 15, eight lacked fuel at 18, all 12 had full outputs at 23, and all were working at 24.

From tick 49,606 through 86,399, approaching jobs took 24,876 ticks. Coal jobs alone accounted for 13,300. Partial transfers took another 8,426.

## Crossfeed returns to Nearbank

The team moved two coal drills earlier, fed the existing smelting row from a coal belt, placed six output inserters and chests, and delivered five belt-and-inserter pairs to each of five science assemblers before refilling them. The combined plan kept the first 1,127 Nearbank orders. Moving nine fuel deliveries onto an existing trip was enough to fit the experiment within 24 minutes.

All 2,092 commands finished by tick 86,025. Of 622 transfers checked, 615 matched inventory directly. Six gears and 18 inserters completed during the other seven transfers. Their exact completion ticks reconcile the differences. The two new coal withdrawals were 110 and 60. The local chest received 96 and 60. The engineer took 608 iron from six output chests and 599 from the six southern furnaces, against 996 total in Nearbank. Production and pickups count different things.

At minute 20 Crossfeed was 2.30 required lab-seconds behind. At minute 23 all five labs were running, against three in Nearbank. At 24 the gain was 15.9%, with 37 green packs consumed against 23. Iron was up 14, copper down 13, and circuits down eight. Crossfeed carried three unfinished craft queue entries at the last command. Their modeled completion tick was 91,566. Those items could only be spent on actual delivery.

## Why the proposed copper extension stops here

Nearbank made 19,850 iron, 6,468 copper and 2,078 circuits by minute 32, with 4,059.98 required lab-seconds. Victory still requires a verified launch.

Peak held 4,871 iron and 1,126 copper in furnace outputs at minute 24. Assume 100 plates per output, grant all 16 proposed copper furnaces immediately and all 390 planned copper pickups, and hold the remaining orders fixed. Even with unlimited ore, fuel and power, the output slots cap iron at 9,573 + 7,500 − 4,871 = 12,202 and copper at 2,472 + 3,500 − 1,126 + 390 = 5,236. Matching Nearbank requires at least 7,648 additional iron and 1,232 additional copper removed or consumed under those assumptions. The calculation uses the minute 24 snapshot. It never spends that stock at the earlier final command.

## Matched 32-minute test

The continuation preserved the 2,092 paid orders and their decision history. It added 35 green science input pairs and 14 red pairs. The measured lead held at 211.40 lab-seconds through minute 30, then slipped to 194.60 and 172.82 as the eight additional labs came online 504 ticks later than in Nearbank.

| At 32 minutes | Nearbank | Crossfeed |
| --- | ---: | ---: |
| Required lab-seconds | 4,059.98 | 4,232.80 |
| Green science made / used | 212 / 201 | 247 / 206 |
| Working labs / installed | 11 / 13 | 11 / 13 |
| Iron / copper | 19,850 / 6,468 | 19,795 / 6,465 |
| Circuits / steel | 2,078 / 200 | 2,057 / 200 |
| Working electric drills | 34 | 59 |

All 637 completed transfers in the extension reconciled. Six chest pickups delivered 355 iron, and six furnaces delivered 360. Three western coal withdrawals yielded 356, 202 and 183. At minute 32 the original five green assemblers held 19 finished packs between them while two other labs lacked science. Aggregate production alone cannot prove delivery.

At tick 115,200 the sampling guard stopped the run during approach to order 2,932, counting from zero. The 113 belts, six-lab craft and remaining actions were unpaid. The earlier 553-tick delay at a gear assembler had cleared by order 2,499. A 753-tick approach to an iron furnace at order 2,735 took 618 ticks longer than expected and used up the remaining margin. The 32-minute test completed 2,932 of 2,940 orders.

## What happened after minute 32

The 40-minute run matched every one of the previous 114,449 decisions and 2,932 completed orders through minute 32. The same start, engineer and command sequence produced all eight outstanding transactions between ticks 115,418 and 115,445. The engineer collected 113 belts, queued six labs, collected 69 gears, delivered 100 iron, and collected two batches each of 60 circuits and 200 copper cable. The inventory showed all six labs by tick 116,209.

| Minute | Required lab-seconds, Nearbank | Crossfeed | Working labs, Nearbank | Crossfeed | Green packs used, Nearbank | Crossfeed |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 6,034.55 | 6,442.70 | 8/13 | 13/13 | 266 | 281 |
| 36 | 6,531.30 | 7,241.13 | 16/19 | 17/19 | 289 | 310 |
| 37 | 7,565.93 | 8,220.62 | 19/19 | 14/19 | 325 | 341 |
| 38 | 8,669.48 | 9,125.00 | 19/19 | 17/19 | 361 | 375 |
| 39 | 9,125.00 | 9,125.00 | 19/19 | 17/19 | 399 | 411 |
| 40 | 9,125.00 | 9,125.00 | 22/25 | 18/25 | 440 | 448 |

The first six labs were installed at ticks 126,484–126,812 and another six at 140,617–140,631. The table reports snapshots. Six of the seven labs missing packs at minute 40 were in the older central group. Crossfeed had produced 638 red packs and consumed all 638. It had made 522 green and consumed 448. These counts leave no red surplus and do not reveal the missing color at each lab. All six boilers were working at each minute sample from 32 through 40.

Required work reached the end of this research queue at 9,125. Optional lab speed was 74.97% complete against 61.29% on Nearbank. Crossfeed produced 414 more iron, 48 more copper, 26 more circuits and five more steel. All 1,452 transfers after order 2,091 reconciled against actual inventory, including 815 completed after the old stopping point. The final command ran at 143,392. Six queue entries remained, with completion estimated at 147,924. That estimate cannot establish oil production.

**Decision.** Retain Nearbank as the control. Test continuous science delivery through the first oil and plastic receipts. The proposed extra gear assembler would remove 50 seconds of handcrafting on paper. Most of that time runs concurrently with other work. The estimated saving to the fifth green science delivery is only 357 ticks, or 5.95 seconds. It did not earn a separate game.

## Matched oil test through minute 52

The engineer reproduced the first 142,642 decisions and all 3,945 completed orders, then started work in place of 607 idle ticks at the end of the 40-minute test. The plan moved science deliveries forward, retained two refineries, paid for 13 more labs and sent coal down the existing belt. The 53-minute guard allowed final pickups to finish. All comparisons below use the same game minute.

| Minute | Required lab-seconds, Nearbank | Crossfeed | Working labs, Nearbank | Crossfeed | Green used, Nearbank | Crossfeed |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 41 | 9,125.00 | — | 18/25 | 0/25 | 476 | 473 |
| 42 | 10,006.82 | 10,190.41 | 17/25 | 18/25 | 503 | 508 |
| 43 | 11,170.80 | 11,494.85 | 15/25 | 14/25 | 543 | 549 |
| 44 | 12,087.73 | 12,491.70 | 9/25 | 13/25 | 569 | 585 |
| 45 | 12,900.81 | 13,361.20 | 22/25 | 22/25 | 601 | 620 |
| 46 | 14,510.29 | 14,801.02 | 24/25 | 18/25 | 655 | 664 |
| 47 | 16,154.34 | 16,135.94 | 23/25 | 22/25 | 714 | 710 |
| 48 | 17,830.40 | 17,778.84 | 23/25 | 25/25 | 766 | 766 |
| 49 | 19,511.16 | 19,440.74 | 21/25 | 22/25 | 821 | 817 |
| 50 | 20,542.56 | 20,432.96 | 17/25 | 16/25 | 887 | 876 |
| 51 | 21,860.49 | 21,720.79 | 18/38 | 17/38 | 973 | 965 |
| 52 | 22,939.07 | 22,864.64 | 11/38 | 12/38 | 1,054 | 1,045 |

At minute 41 Crossfeed had no active research. The current technology cannot identify accumulated work at that point, so the table leaves it blank. The first pumpjack went down at tick 147,517. The game accepted plastics research at 148,346 against 148,754 for Nearbank. This bounds the time of the first crude extraction. The first direct measurements, at minute 43, showed 6,775.45 crude and 675 gas against 6,336.77 and 630. The engineer collected four plastic bars at tick 179,918.

**The lead reversed between minutes 46 and 47.** At 52, 26 of 38 Crossfeed labs were missing packs. Crossfeed had used all 1,236 red packs and 1,045 of 1,048 green. Production reached 23,986.28 crude, 7,065 gas and 216 plastic against 24,006.18, 7,065 and 226. Both trials had produced zero blue packs. The remaining robot deadline depends on a substantial increase in sustained production.

All 945 additional transfers reconciled. At minute 52 the engineer had completed 5,152 of 5,159 orders. The remaining seven pickups delivered 196 coal between ticks 187,213 and 187,381. The comparison excludes that coal. Six craft queue entries remained at the final command. The run took 41.342 wall seconds and received no win credit.

## What the robot calibration proved

This evidence comes from a separate Default map on seed 4226423258, Factorio 2.1.28. Its Guide trial r084 had real battery, electric engine and frame pickups by ticks 483,754, 485,841 and 504,874. The first robot arrived at 505,596. The second was in the inventory by 508,148. At tick 512,487 the engineer owned two construction robots, 753 steel, 340 gears, six electronic circuits, two advanced circuits and 48 stone furnaces. The port and provider needed 46 advanced circuits. The fixed-map scan in this bundle found no construction robot order across 2,955 plans. No inventory moves between maps.

The separate, unscored cal01 trial reproduced 511,737 decisions byte for byte and matched 11,174 completed orders through the branch. A paid iron chest and inserter took circuits from the belt at (152, −18). Eight earlier samples showed 51 advanced circuits on the upstream segment. Only the two later chest withdrawals counted.

| Raw tick | Verified event |
| ---: | --- |
| 514,992 | First 22 picked up, bringing the bag to 24 |
| 516,444 | Second 22 picked up, bringing the bag to 46 |
| 517,398 | Provider craft consumed one advanced circuit, three electronic circuits and one steel chest |
| 517,429 | Roboport craft consumed 45 each of advanced circuits, gears and steel |
| 517,731 | Roboport placed |
| 517,733 | Passive provider chest placed |
| 523,134 | Robot loading timed out at step 11,200 |

The port charged to 100 MJ. The network reported one provider before the chest and two after placement. The first check expected exactly one and rejected the network. No construction robot had loaded. The next check must identify each provider, exclude foreign inventory and require a native construction event and inventory settlement. These ticks are already past the human record of 426,719. Hardware calibration has no competitive score.

## Native construction confirmed on the second test

The second test, cal02, used the same plan. The network showed the port's empty repair inventory and the paid provider chest. Verifying the identity of both allowed this isolated setup to pass. It repeated all 511,737 opening decisions and both advanced-circuit pickups. The engineer loaded one of the two robots at tick 518,095 and one of 48 stone furnaces at tick 518,096. The build order at 518,097 triggered a native construction event at 518,200. Robot 10353 built furnace 10354 at (89, 21). At tick 518,201 the chest was empty and the physical entity was verified. The test ended successfully the following tick.

This establishes one paid placement on the Guide map. It leaves factory-scale deployment, earlier availability and random-map transfer unproven. The calibration ran on an isolated version of the controller. No win credit was assigned.

## How early construction robots could help

In the human replay, construction research began at tick 230,665 and finished at 234,531. The roboport was placed at 236,600. The first native robot build was a chemical plant at 249,653. The autonomous comparison uses the installed 2.1.28 recipes. Historical times guide the choice of experiments.

* The complete technology path needs 1,550 red, 1,415 green and 350 blue packs, plus four triggers. That is 35,825 unboosted lab-seconds, excluding optional research. Making battery research and chemical science prerequisites for the final sequence puts 1,200 red and 1,065 green before that sequence. Advanced oil, lubricant, electric engines, robotics and construction robotics then need 350 of each pack and 10,500 lab-seconds.
* Packs plus one bot, port, passive provider and stone-furnace payload require 351 engines, 571 advanced circuits, 1,142 plastic, 180 sulfur, two batteries, an electric engine and a frame. The recipe bill totals 15,558 iron and 6,545 copper before infrastructure. The 18,000 crude floor assumes ideal storage and cracking, no modules and whole recipe batches. It uses 64 basic oil batches and 116 advanced batches. Charging power, mining, belts and installation require additional work.
* On the fixed-map Watch opening s88xjhwu, six tier-two assemblers first received the blue science recipe at ticks 197,759–197,778. With no stops, those six could produce at most 228 packs by the research deadline. At minute 52, this opening had consumed 970 red and 782 green packs. It had produced zero engines, advanced circuits or sulfur. It also lacked a battery research order. The first change has to precede the blue science build.

**What needs to happen first.** Nearbank starts its first pumpjack at tick 147,729 and requests plastics at 148,754. At minute 40 the first lab-speed upgrade is only 61.29% complete. It costs 100 each of red and green science and 3,000 base lab-seconds. The 20% speed bonus starts after completion. The rocket-path comparison excludes this optional upgrade, so its actual progress needs a separate comparison.

From plastics through sulfur, advanced circuits, chemical science and battery, another 775 red and 775 green packs and 18,750 base lab-seconds are needed. Even granting the full speed bonus from tick 148,754, reaching minute 52 requires an average of about 24.4 working labs. At 80% availability, this means 31 installed. On Nearbank, 22 of 25 worked at minute 40 and 11 of 38 worked at 52. The first test of a faster opening should compare pack delivery to each lab and oil availability.

**A timing estimate for planning.** Assume the five final technologies can start receiving packs from a fully supplied factory beginning at minute 52. Each pair of blue packs takes 40 seconds per tier-two assembler at 80% utilization and two more seconds to reach a lab. Each lab takes 37.5 seconds per unit at the same utilization. The model waits for every technology to complete before starting the next.

| Blue assemblers | Labs | Modeled finish tick | Margin to 234,531 |
| ---: | ---: | ---: | ---: |
| 9 | 20 | 237,570 | −3,039 |
| 10 | 19 | 235,620 | −1,089 |
| 10 | 20 | 233,370 | +1,161 |

For the last example, the budget includes 20 labs, 41 tier-two assemblers, two refineries, six chemical plants and one pumpjack. The assembler split is 10 blue science, nine engines, nine advanced circuits, five red science, six green science and two for electric engines and frames. The equipment alone costs another 3,125 iron, 752 copper and 40 stone if built from scratch. This assumes a separate supply of all other inputs. The 19.35-second margin is conditional. Transport, lab replenishment, correct power, fuel, oil outlets, actual crafting, commissioning and the first robot delivery still need an in-game test.

## Verify the results

From the repository root, run `python3 analysis/campaign/verify.py lines`. [How verification works](../README.md).
