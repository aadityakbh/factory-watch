# Factorio · Testing the early research lead

**Keep the expansion's earlier research schedule. Keep Nearbank as the full-route benchmark.** At minute 24 the new route led by 124.97 required lab-seconds. The engineer placed the engine research order at tick 77,127, 4,789 ticks earlier. By minute 24 the factory had produced 36 green packs and used 30, compared with 28 and 23 for Nearbank.

**The production deficit began before the idle period.** At 14 minutes the revised factory trailed by 15 iron plates. At minute 15 the gap reached 290 plates with 19 furnaces working versus 41. At minute 20 the gap was 1,918. The last command finished at 21:26.65. Over the next 9,200 logged ticks the engineer had no orders. By minute 24, 49 furnaces lacked fuel and 43 drills were waiting for output space. The factory had made 7,447 iron plates, 2,194 copper plates and 379 circuits, compared with 10,882, 3,758 and 896. The idle period makes the late production decline a poor estimate of what continued service could achieve.

**At minutes 20 and 21 the labs had no active research.** The shared meter reported 625 lab-seconds both times. With an empty research queue it omitted 100 for automation and 300 for logistics. The technology logs and earlier completed orders account for 1,025 including steel and green science. The table retains the original meter values. Both boilers received 90 coal at ticks 54,643 and 54,645. No boiler was dry at a minute sample from 14 through 24.

**The current iron layout cannot reach Nearbank's 19,850 plates by minute 32.** The last receipt at tick 77,199 recorded cumulative production of 6,454 plates. Even running all 59 iron furnaces continuously for the remaining 38,001 ticks would add at most 198 plates each. That gives 18,136 in total, a shortfall of 1,714. This bound assumes the same iron and copper assignments.

**Moving twelve existing furnaces earlier cannot close the gap alone.** The eastern line already held 125 plates at minute 21. Moving its start to minute 15 would add at most 1,327 plates by tick 77,199 after subtracting that stock. Even in that optimistic case the rest of the factory needs at least 387 more plates. We selected earlier smelting together with fuel deliveries, plate collection and additional machines for the next design. That design has yet to run.

The next design needs more early iron capacity and continuous coal, circuit and lab deliveries. The proposed four output inserters and gear-to-belt line would occupy a planned furnace site and two drill sites. It also spends both chests needed in the west. We ruled it out in this layout. No autonomous rocket was launched.

The expansion repeated Rowfeed's first 994 orders through tick 49,605. The independent engineer completed 1,598 of 1,598 orders, with the last receipt at tick 77,199. This run took 13.71 wall seconds. All planned orders completed.

| Minute | Nearbank lab-seconds | Expansion lab-seconds | Difference | Labs working | Boilers dry | Drills working | Iron | Copper | Circuits |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 14 | 295.00 | 386.87 | +91.87 | 3 | 0 | 17 | 3,336 | 896 | 185 |
| 15 | 295.00 | 566.87 | +271.87 | 3 | 0 | 16 | 3,673 | 1,078 | 252 |
| 16 | 386.95 | 650.00 | +263.05 | 3 | 0 | 19 | 3,892 | 1,137 | 259 |
| 17 | 566.95 | 791.87 | +224.92 | 3 | 0 | 12 | 4,077 | 1,267 | 259 |
| 18 | 650.00 | 881.87 | +231.87 | 3 | 0 | 32 | 4,377 | 1,399 | 358 |
| 19 | 753.45 | 971.87 | +218.42 | 3 | 0 | 29 | 4,961 | 1,429 | 379 |
| 20 | 843.45 | 625.00 | -218.45 | 0 | 0 | 39 | 5,483 | 1,688 | 379 |
| 21 | 933.40 | 625.00 | -308.40 | 0 | 0 | 45 | 6,120 | 1,966 | 379 |
| 22 | 1,023.40 | 1,091.08 | +67.68 | 3 | 0 | 44 | 6,859 | 2,173 | 379 |
| 23 | 1,031.03 | 1,271.08 | +240.05 | 3 | 0 | 23 | 7,359 | 2,194 | 379 |
| 24 | 1,326.12 | 1,451.08 | +124.97 | 3 | 0 | 8 | 7,447 | 2,194 | 379 |

Only matching observation times count. After the common 994 orders the engineer collected 240 gears, 228 circuits, 552 lengths of copper cable. All 390 transfers matched their orders and the changes in the engineer's inventory.

### Player costs from tick 35,330 through 86,399

| Route | Walking seconds | Walking on assembler jobs | All assembler service seconds | Estimated handcraft seconds committed | Gears picked up | Circuits picked up |
|---|---:|---:|---:|---:|---:|---:|
| Nearbank | 624.20 | 65.12 | 154.13 | 663.18 | 702 | 485 |
| Expansion | 465.08 | 62.73 | 163.90 | 416.47 | 460 | 299 |

The longest walk on a single expansion-route order was 21.92 seconds at index 1565. Walking is measured by active movement inputs. Handcraft commitments can overlap walking. An unverified reconstruction is omitted.

### Comparing both players through the last expansion order

Cutting off both routes at tick 77,199 removes the later idle period. The new engineer spent 65.52 fewer seconds walking overall and committed an estimated 62.23 fewer seconds to handcrafting. However, assembler service consumed 41.67 more seconds, including 6.37 more seconds walking to machines. The engineer collected 299 circuits versus 421 and 460 gears versus 530. Some of the lower workload comes from delays in factory expansion. Neither total is a causal estimate of savings from assembly.

## How the 14-minute test earned an extension

**At minute 14, Rowfeed had finished steel and reached 12.29% logistics.** Nearbank and the first iron row were still at 78% steel. That works out to 386.867 versus 295 required lab-seconds, a gain of 91.867 across three labs. The short test ended 795 ticks after the last order. It left 39 iron, three copper, 50 gears and 42 coal in the bag. The 352 plates in furnaces still had to be collected.

**Keep Nearbank.** Hotore and Fireline both verified their assembler pickups but missed the required research and production targets. No independent engineer launched a rocket in these trials. The original Zaspar replay won at tick 426,719 on 2.0.77. These independent engineer diagnostics ran on 2.1.28, seed 950356627. Human inputs earn no autonomous credit.

The coordinator delegated experiment selection by consensus and retains scheduling and infrastructure. Worker 90 priced the changes and worker 124 integrated all eight attempts. Both followed the existing admission rules.

**Fireline also failed to beat Nearbank.** The earlier deliveries removed sampled boiler outages and all seven labs worked at minute 26. By minute 27 four lacked packs. At minute 29 all seven lacked packs. Fireline swung from 560.154 lab seconds ahead of Hotore at minute 27 to 219.383 behind it at minute 32. We stopped this branch. There is no score for Fireline at minute 22 because no research was active in the sample.

## Time spent on the new opening

The engineer began with an empty craft queue after order 689 at tick 35,329. The same time window ends at 50,399 on both routes. Rowfeed reached its final order early and idled for 794 logged ticks. Nearbank had more drills and unfinished handcrafts at the cutoff.

| Player work in that window | Nearbank | Rowfeed |
|---|---:|---:|
| Walking input, all jobs | 182.62 s | 149.62 s |
| Walking input on assembler transfers | 28.47 s | 23.78 s |
| Total time on assembler transfers | 66.18 s | 87.00 s |
| Estimated handcraft time committed | 161.93 s | 122.12 s |
| Circuits collected from assemblers | 125 | 71 |
| Gears collected from assemblers | 220 | 220 |

The cable pickup at step 767 spent 29.52 seconds waiting for handcrafts. That helps explain why total service time rose despite less walking. Walking and crafting can overlap. The estimates reconstruct subrecipes from inventory debits and include one extra tick per craft. The model matched whether the queue was empty at every completed order in the window. It does not measure craft progress directly. This comparison covers the entire opening change, including postponed construction.

## Revised physical row

The revised test kept the verified 781-order opening. The first changed request compared with the previous physical row was step 839. The run took 5.790 wall seconds and finished through order 993. The last command completed. These are the last common observations at minute 14.

| Measure | Original engineer | First row | Revised row | Change vs original |
|---|---:|---:|---:|---:|
| Iron | 3,351 | 3,298 | 3,336 | -15 |
| Copper | 1,056 | 801 | 896 | -160 |
| Gears | 571 | 513 | 573 | +2 |
| Circuits | 249 | 185 | 185 | -64 |
| Red packs | 74 | 74 | 88 | +14 |
| Installed drills | 21 | 17 | 17 | -4 |
| Working drills | 21 | 15 | 17 | -4 |
| Working furnaces | 16 | 12 | 28 | +12 |
| Working labs | 0 | 0 | 3 | +3 |

The 12 on-site furnaces held 352 plates. 0 lacked fuel. The previous row had 10 dry furnaces at minute 14. Only measured production and completed transfers count. Changing several costs and the service order together does not isolate the effect of any one change. A 14-minute result cannot establish launch feasibility.

**First physical run.** In 5.628 wall seconds the original 963 orders all completed by tick 48,926. The 12 furnaces held 314 iron plates at minute 14. All seven new copper furnaces were working with 57 plates inside. The 224 previously scheduled copper withdrawals remained unpaid. The standing inventory held 159 iron, three copper and 78 coal.

## The revised 12-minute opening

**All 781 orders completed.** This run tested whether the engineer could make the hardware and still supply the first production lines. It ended at tick 42,895, 305 ticks (5.08 seconds) before the sample, after 6.571 wall seconds. We stopped before placing the new row.

The initial list of 30 inserters and nine hand-crafted circuits left only five of the 15 gears required by the three red science assemblers. The first shortfall would have been at original step 773. By step 778, seven copper plates would also have been missing. The guarded test made 20 inserters and omitted those nine hand-crafted circuits.

At tick 42,390 the handcraft queue was empty. The engineer held 64 belts, eight electric drills, 20 inserters, six chests, 16 furnaces and 11 poles. The logs confirm two withdrawals of 120 wire each, then 12 deliveries to circuit, red science and wire production. All 14 inventory changes matched the requests. The final bag still had 71 iron, seven copper and one circuit.

| At minute 12 | Previous route | Revised procurement |
|---|---:|---:|
| Iron plates produced | 2,528 | 2,441 |
| Copper plates produced | 712 | 712 |
| Gears produced | 507 | 509 |
| Circuits produced | 184 | 123 |
| Red packs produced | 55 | 55 |
| Steel research progress | 36.75% | 36.75% |
| Installed electric drills | 15 | 0 |

Three labs were working at minute 12. **The physical extension also has to pay for copper production.** The former seven western drill sites supplied 224 copper plates in later pickups. The revised route must also replace two stone drills before relying on their output. Four extra inserters alone could be crafted from the remaining stock for 15 iron and five copper including subcrafts, but could compete with the replacement drills. No displaced production has been counted. The team is pricing these obligations against the earlier iron withdrawals.

## The combined science and steam test

The first different requested action between Nearbank and Hotore was step 1166. Hotore asked for 81 gears while Nearbank asked for 16 furnaces. Research remained level through minute 18. Hotore led by 18.60 lab seconds at minute 19, then trailed by 23.40 at minute 21. Red science received its second round of ingredients at ticks 73,211–73,288 compared with 69,821–69,921 in Nearbank. All three Hotore labs lacked packs at minutes 21 and 22. At 25 and 26 the limitation was power.

Fireline repeated the Hotore opening through tick 71,426, then changed research and steam service together. The first measured research difference from Hotore was +42.050 lab seconds at minute 21. The 32-minute production and stock comparison is available. These are cumulative totals at minute 32. The last column is required lab seconds added per second since minute 20.

| Opening | Iron | Copper | Circuits | Required research | Average lab equivalents |
|---|---:|---:|---:|---:|---:|
| Nearbank | 19,850 | 6,468 | 2,078 | 4,059.983 | 4.47 |
| Hotore | 16,253 | 5,517 | 1,784 | 3,800.300 | 4.08 |
| Fireline | 15,611 | 5,320 | 1,728 | 3,580.917 | 3.78 |

Fireline used 18.295 wall seconds. All three chests supplied 60 circuits each by minute 20. Verified gear and inserter transfers after tick 63,037 were 400 and 156, respectively. Last completed step 2387 left 2,762 iron, 877 copper, 245 coal, 6 circuits and 53 cable. The next order was iron-plate at step 2388.

From tick 72,001 through 115,199 in Fireline, coal jobs accounted for the most approach and transfer time at 20,509 ticks (47.5% of the interval). The movement counts include trips approaching the interaction point, even where handcrafts ran in parallel. In Hotore the same analysis from 72,001 through 115,199 charged 16,462 approach ticks and 2,876 transfer ticks to coal.

## Earlier alternative without a booking

At minute 12 the previous opening held 51 iron, three gears and no circuits. The reference-sized illustration with 24 furnaces, 48 regular inserters, 48 belts, two assemblers, two transfer arms and one chest costs 268 iron, 56 circuits and 120 stone from scratch before miners, poles and fuel. The recorded human placements alone do not establish an affordable build.

The smaller alternative reuses eight iron furnaces. Each held 24–25 plates at minute 13 and was out of fuel by minute 14. It moves one coal per furnace earlier and uses 160 plates from an initial withdrawal to start a pair of assemblers. The scheme requires a further 29 iron at each site, up from 41 total to 49, and 64 real belt pickups before cutting any handcrafts. Even if all pickups succeed, the 19.5-second reduction in hand work could be lost to travel and queues. This option has no game credit.

## Same save, same clock

The numbers below are cumulative production at minute 24. Required research counts progress on technology needed for launch in base-speed lab seconds. Fuel counts are snapshots.

| Opening | Iron | Copper | Circuits | Required research | Working furnaces | Out of fuel |
|---|---:|---:|---:|---:|---:|---:|
| Nearbank | 10,882 | 3,758 | 896 | 1,326.117 | 68 | 4 |
| Stoke | 7,600 | 3,249 | 1,188 | 1,376.167 | 79 | 0 |
| Hotweave | 8,572 | 3,219 | 1,188 | 1,300.167 | 73 | 7 |
| Hotclear | 8,614 | 3,218 | 1,188 | 1,300.167 | 85 | 0 |
| Hotore | 8,614 | 3,218 | 1,188 | 1,300.167 | 85 | 0 |

Hotore produced 292 more circuits than Nearbank but fell short by 2,268 iron, 540 copper and 25.95 required lab seconds. It cannot replace the control on that evidence.

## What made it to minute 32

| Opening | Iron | Copper | Circuits | Required research | Working labs |
|---|---:|---:|---:|---:|---:|
| Nearbank | 19,850 | 6,468 | 2,078 | 4,059.983 | 11 of 13 |
| Stoke | 14,477 | 5,870 | 1,927 | 3,615.017 | 7 |
| Hotore | 16,253 | 5,517 | 1,784 | 3,800.300 | 7 of 7 |

**Keep the machine transfers.** The engineer collected 400 gears, including 100 already handled in Stoke, and 156 inserters by tick 105,773. Each withdrawal matched the requested quantity and the bag increase. The 20 additional furnaces yielded 2,120 collected plates. Hotore improved required research by 185.283 lab seconds over Stoke, but remained 259.683 behind Nearbank.

**Fix fuel and delivery before expanding.** Between minutes 24 and 32 Hotore added 2,500.133 required lab seconds to Nearbank’s 2,733.866. Two boilers lacked fuel at minute 25, one at 26 and three at 29. All three labs reported low power at minute 26. At the last completed order the engineer held 4,292 iron, 877 copper, 97 coal and six circuits. Nearbank had 2,551 iron, 1,058 copper, 594 coal and 195 circuits. Stock in the bag did not translate into a sustained lead.

### What changed in the engine

1. **Hotweave** ran for 9.947 wall seconds. The engineer took 60 circuits from each of three chests by tick 71,426. Twenty new furnaces held 983 iron plates by minute 24. An enclosed standing position blocked step 1795 at tick 87,372. The target was a burner mining drill at (42, −69). The engineer carried 704 coal.
2. **Hotclear** ran for 11.907 wall seconds. The engineer delivered eight coal to the original target at tick 84,988 and collected an extra 464 iron and 96 copper across 21 transfers. Step 1893 stopped at tick 88,198. The engineer had eight drills and stood within the next drill's footprint. Neither trial reached the new inserter pickups.
3. **The placement repair** moves the standing point one tile south to (46.5, −73.5). An offline check of 569 build orders found no remaining instance of the same conflict. Hotore subsequently passed that placement in the engine.

### How we chose the third trial

At minute 24 Hotweave had 67 iron furnaces and 25 copper furnaces. Giving each furnace its remaining space, every planned pickup, an extra completion and up to 151 plates with adjacent inserters, plus all 12 remaining iron furnaces immediately, yields ceilings of 19,469 iron and 6,400 copper. Those miss both goals. These estimates assume unchanged feeds and service orders.

The earlier collections in Hotclear relaxed that limit. The same calculation on its own state allows at most 9,737 additional iron from the existing cells. Reaching 19,850 still requires at least 1,499 from the 12 remaining furnaces. They must begin productive work by tick 91,216 on average, about 25m 20s, even with ideal subsequent service. A later start calls for different production or collection timing.

**The ore check changed the third trial.** The storage limit above assumes uninterrupted ore delivery. Workers 90 and 124 then checked the burner drills. Their estimate puts the position-only repair at 19,820 iron, 30 below the goal. The combined proposal, Hotore, raised 28 existing withdrawals by a total of 226 plates for 211 additional useful spaces. Peak modeled inventory becomes 79/80 slots. The optimistic iron total reaches 20,031. Scarce ore at six other sites could consume nearly all of the 181-plate margin. The coordinator approved one guarded trial of this variant.

Under that tighter model the 12 new furnaces need 1,511 total plates and a mean productive start by tick 91,024. Check each furnace's output separately. Averages can hide uneven starts and insufficient capacity.

**The engine result supersedes the estimate.** Hotore ran for 16.371 wall seconds. Its last 12 furnaces were working at minute 32. Their 624 collected plates and 672 still inside account for 1,296, which falls 215 short of the estimate required from those sites. The clock stopped during the approach for order 2429 with 135 orders still unfinished. The first three trials together used 38.225 wall seconds in the engine.

## Longer-term feed designs

Keep Nearbank as the benchmark. Bring steam fuel to the boilers, then route plates directly into the three existing pairs of cable and circuit assemblers. The next comparison should measure incremental circuits available and research progress with the real cost of building and serving the line.

The offline plate design adds 12 belts and two inserters to Hotore after step 2117. Paying for the hardware and eight replacement gears requires 24 iron, two circuits and eight nominal hand seconds. Copper from (−15, −80) joins the existing supply belt at (−4, −83). Iron from (24, −77) goes onto the belt at (24, −74). Give up the later planned 66 iron and 48 copper withdrawals from the same furnaces. The latter was never reached in the control. Preserve fuel service, all machine pickups and required research. Verify at least 40 additional circuits produced and available against the matched control. The northern detour and actual feeder throughput remain untested.

## Why the old finish cannot win

The old 132,735-order plan has only 72,740 ticks left to beat the recording and 186,022 to meet the 150-minute ceiling after step 8230. The three limits overlap. Use their maximum.

| Minimum remaining time | Ticks |
|---|---:|
| Commands | 124,504 |
| Forced handcrafts | 1,862,010 |
| Required travel | 6,561,039 |

The budget check now verifies both controller files before applying the movement model. A mismatched controller cannot pass that check. The plan cannot finish under either limit. Even dropping every transfer for the seven largest handcraft categories leaves at least 6,476,029 travel ticks in the same order.

### Direct steam supply and local production

The old route already built a belt. All eight belt miners were working during the six consecutive samples at minutes 94–99 when only the final boiler had no fuel. There is no chest or belt inventory trace proving the exact bottleneck.

The offline proposal keeps the seven original reserve chests and their inserters. It reroutes 47 belt tiles in place of 36 and moves the seven belt-side arms to feed the boilers directly. Six more gear crafts and six extra belt batches cost 18 iron and six nominal hand seconds. The projection leaves 31 iron at its minimum and peaks at 79 of 80 inventory slots. It requires measuring head and tail supply, startup fuel, the extra crossing and mandatory research before removing any manual supply.

If direct feeding covered all future steam demand, the old suffix could omit 2,352 chest deposits and 2,114 western withdrawals. Even this hypothetical still requires at least 4,443,407 travel ticks. Next, supply the processor at (−28, −94) locally. The old plan sends it 33,560 green and 3,356 red circuits. Mechanize gears, sticks, rails, pipes, electric furnaces, inserters and productivity modules with paid input and output handling. Recompile and recheck both the full route and its remaining commands before requesting any launch run.

**Deferred alternative.** Nearbank has 499 ticks of confirmed pumpjack waits. Moving 36 already-required pipes to the idle queue after step 3227 would leave 258 iron at the lowest recorded balance and use 79 slots at most in sampled inventories. The idea moves 18 seconds of work earlier. It earns no speed credit and gets no game slot.

## Evidence

From the repository root, run `python3 analysis/campaign/verify.py cycle`. [How verification works](../README.md).
