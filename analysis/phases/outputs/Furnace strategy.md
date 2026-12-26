# When should the bot upgrade its furnaces?

**First check how much ore reaches the line.** The JeHor practice plan pairs 15 electric drills with 24 stone furnaces. At full power and base speeds, the drills produce 450 ore per minute and the furnaces can turn exactly that much into iron. Replacing all 24 furnaces without adding ore leaves sustained production at 450. Feeding 900 requires another 15 equivalent drills, adequate fuel, transport and downstream demand.

**For the next run, expand in funded groups.** Five additional working drills can support eight furnace replacements. Together they can add 150 plates per minute. Reserve 48 steel and 80 bricks for the furnaces, plus 25 gears, 15 circuits and 50 iron plates for the drills. Keep the steel for the next oil equipment and engine orders separate. Check the actual power margin, inserters, belt paths and ore supply first. If a furnace has plates waiting at its output, clear the outlet. If ore is accumulating away from empty furnaces, repair delivery.

A group costs 355 iron in the furnaces and drills alone, assuming no productivity bonus and counting the steel at five plates each. Even at full throughput, replacing that iron takes 142 seconds after commissioning. Infrastructure, assembly, travel, copper and stone cost extra. Compare fresh iron made and used, science consumption and time to the next launch requirement over two successive two-minute windows. Check the remaining path to launch before committing the steel.

## Where the two speedruns separated

Fable suggested measuring how quickly iron production doubles. Each entry is the end of the first two-minute interval whose average reached the threshold, confirmed by the following interval. Both runners stayed above each threshold in all later complete intervals. This measures production, including any use of earlier ore. It does not measure installed capacity or a precise crossing time.

| Iron plates per minute | JeHor | Zaspar | JeHor’s lead |
|---:|---:|---:|---:|
| 200 | 6 min | 6 min | 0 |
| 400 | 14 min | 14 min | 0 |
| 800 | 18 min | 18 min | 0 |
| 1,600 | 24 min | 26 min | 2 min |
| 3,200 | 40 min | 46 min | 6 min |
| 6,400 | 74 min | 94 min | 20 min |

| Minutes 32–44 | JeHor | Zaspar |
|---|---:|---:|
| Iron plates made | 42,816 | 27,160 |
| Electric drills made | 172 | 84 |
| Steel furnaces made | 342 | 110 |
| Steel needed for those furnaces / all steel consumed | 2,052 / 2,211 | 660 / 718 |
| Bricks needed / all bricks consumed | 3,420 / 3,420 | 1,100 / 1,110 |
| Green packs consumed | 1,089 | 639 |

The furnace recipes account for **92.8% and 91.9%** of the steel consumption at base costs. Inputs may be committed in an earlier interval. The brick counts support the interpretation. At about 38:32, JeHor attributed his low steel supply to furnace upgrades in the commentary reviewed by Fable. Between 40 and 44 minutes, Zaspar produced 6,182 more ore than he consumed, against 1,061 for JeHor. The gap could include ore in transit or waiting at particular sites. It does not identify which belt, drill or furnace to change.

JeHor competed in Any% on 2.0.28 and Zaspar in Default Settings on 2.0.77. Different maps, rules and execution make these useful examples for designing a test. They cannot tell us how much time this tactic saved.

## A production rule to test

After Advanced Material Processing, feed **three iron furnaces into three steel furnaces, with a seventh furnace making bricks**. Use equal-speed machines. One basic assembler can keep up with this group. The seven furnaces together draw 630 kW of thermal power when continuously active. The assembler, mining and inserters also need power. Only surplus steel may go toward upgrades.

| Seven furnaces in steady operation | Iron ore/min | Stone/min | Steel/min | Bricks/min | New steel furnaces/min |
|---|---:|---:|---:|---:|---:|
| Stone | 56.25 | 37.5 | 11.25 | 18.75 | 1.875 |
| Steel | 112.5 | 75 | 22.5 | 37.5 | 3.75 |

Suppose seven steel furnaces are ready. Should they replace seven stone furnaces on the iron line immediately, or replace the seven making upgrade materials? Compare just these two choices. With steady input and instantaneous installation, the first choice starts seven replacements ahead, then adds one every 32 seconds. The second produces one every 16 seconds. Each successful replacement on an ore-rich iron line adds 18.75 plates per minute.

| Other sites with sufficient ore and demand | Result for upgrading the seven suppliers first |
|---|---|
| 23 or fewer | Never recovers the initial loss of iron under these assumptions |
| 24 | Catches up after eight minutes and eventually gains only 30 plates |
| 32 | Catches up after 7:28 and gains about 383 plates by minute ten |
| 48 | Catches up after 7:28 and gains 445 plates by minute ten |

**Use the first seven directly for short lines.** Consider investing in the suppliers only with many more eligible positions, ample inputs and time. The calculation values cumulative extra plates on the outside line only. It assumes steady output from the first cycle, no rebuilding delays and no competing use for the added materials. It gives no value to repurposing equipment. On a real run those assumptions can fail. Neither the group nor the crossover has been validated by a launch.

## What reached the bot

The game owner put two fixes into the fourth JeHor practice plan. I verified them against the archived inputs and static plan.

* **Fuel.** Restoring the drill at (−23, 44) left ten coal drops aimed at the neighboring drill. In an earlier attempt, 1e4b5be7, receipts for the pair showed 26 and 5 coal. Four corrected steps now target the right drill, changing the planned split to 16 and 15 with the same total. All 456 linked single-drop coordinates now match. Seven other coal transfer requests lack these coordinates and are outside this check.
* **Science.** The previous helper capped direct lab deliveries at 135 red packs. Its queue needed 160 for green science and 210 for both green and steel. The new plan connects three red assemblers to three labs and moves Fast Inserter later. With Logistics retained, steel unlocks at 105 and both at 180. That moves 450 base lab-seconds of work later. The lab connections fit on the map. Power and consumption still require game receipts.

The next candidate is to put six spare gears and six copper in each red assembler **before** leaving to gather coal. For example, a bag of 105 iron, 24 copper, 60 gears and 208 wire can cover three inserters and seven drills, leaving 22 gears and 24 copper. The 18 packs would cover a minute of red production from three basic assemblers. Check the actual bag and any reserve before spending. This timing change was proposed separately.

Attempt 99079cac made 66 iron by 1:58.98 and 354 by 3:59.63, against JeHor’s 61 and 361 at the exact two- and four-minute boundaries. Watch reported a player exit with code 1 at 4:27.82 game time, 8:30.74 elapsed, 444 iron and no red science. This is a failed practice attempt. It cannot establish the effect on research or on launch time.

[Iron production by interval](Iron%20growth.csv) · [The five phases](Five%20checkpoints.md) · [Arithmetic and plan checks](../work/phases/README.md)
