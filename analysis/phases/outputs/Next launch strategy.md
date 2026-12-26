# First launch strategy after blue science

**Build steel capacity before committing to purple science.** Run 102 made 50 steel in 508.4 game seconds. At that pace it would need over 18 hours to produce the 6,450 steel in the modeled research block from scratch. The first test is a steel line that keeps working while the character is elsewhere. Measure the plates it makes before adding labs.

This is a proposed route for a future attempt, using the shared player tools. This analysis made no changes to live players. The numbers below come from base 2.1.28 recipes and practice on migrated starting maps. The targets include setup and the game keeps running after them. No launch was observed at these checkpoints.

| Attempt | Elapsed time bracketing target, seconds | Blue made / used | Purple / yellow made | Rocket parts |
|---|---:|---:|---:|---:|
| 102 · JeHor challenger | 6,157.992–6,164.014 | 368 / 128 | 0 / 0 | 0 |
| 105 · JeHor route | 6,156.755–6,162.751 | 0 / 0 | 0 / 0 | 0 |
| 104 · Zaspar challenger | 7,134.156–7,142.437 | 96 / 0 | 0 / 0 | 0 |

## Decide which job to do next

| Observed state | Next action | Evidence to advance |
|---|---|---|
| 105 at the target, lots of metal and zero gas | Connect crude to a basic refinery. Take the gas to plastic and sulfur. Start engines concurrently. | Actual gas, plastic, sulfur and engines. If crude rises alone, check the recipe, fluid connections, power and backed-up outputs. |
| Blue produced with no reported use | Check which technology is running. Supply the labs with the colors that technology actually consumes. | Increasing completed research units or a confirmed unlock. If those stop across a full cycle, inspect power, queue, lab inputs and delivery. |
| 102 after Lubricant | Keep engines and circuits reserved for blue. Put spare iron through steel furnaces. Increase copper supply. Set up one fluid-capable assembler for electric engines after the technology unlocks. | Steel flowing while away, blue still supplied and a real electric engine taken from the assembler. |
| Purple ingredients ready | Make a complete three-pack batch. Get it to a lab when a tier-three module technology can use it. | Completed research units with that technology selected. If packs already exist, fix delivery before adding assemblers. |
| Frames ready but no yellow | Reserve processing units and low-density structures for both research and the silo. Check acid supply and copper delivery. | One completed yellow batch and, once silo research starts, actual research progress. |

### Why the lanes need different advice

Rates are per game minute. The practice windows start at the first shared metal observations and end at 102's Lubricant unlock and 105's first sample after the target. Human rates use complete two-minute save bins aggregated over minutes 78–86. These are different factories and windows. They do not isolate a coaching effect.

| Factory | Game seconds | Iron | Copper | Steel |
|---|---:|---:|---:|---:|
| 102 | 4,631.917–5,140.317 | 333 | 150 | 5.9 |
| 105 | 4,714.500–5,189.483 | 3,189 | 520 | 241.9 |
| JeHor | 4,680–5,160 | 11,277 | 8,386 | 894.9 |
| Zaspar | 4,680–5,160 | 4,467 | 2,980 | 210.1 |

105's copper share of newly made iron and copper was 14%. JeHor's was 43%. The [late production bill](Refinery%20budget.md) needs about 47% copper over its own scope. Copper delivery is worth expanding even with a large surplus of iron. A fixed ratio cannot account for current stock, buildings or other consumers.

## A route for 102's technology state

Start at 1,445 completed research units with Lubricant confirmed. Use actual completed technologies to skip steps already done. The example has eight powered labs, no research speed bonus and no productivity. An earlier attempt with speed upgrades or a different queue needs new timings.

1. Complete Modules and Electric engine. Start electric engines from free stock. Reserve 15 lubricant, one engine and two electronic circuits per craft. Keep the blue science line supplied.
2. Research Productivity module, Advanced material processing 2, Logistics 2 and Railway. Set aside steel, bricks, stone and advanced circuits as their recipes open.
3. If the purple line can run continuously, research Processing unit, Production science pack, then Productivity module 2. A fluid-capable assembler needs 20 electronic circuits, two advanced circuits and five acid per processing unit. Do not let it empty the circuits needed for research.
4. Begin Productivity module 3 when there is a funded purple supply. Speed module and Speed module 2 must also precede Speed module 3. Both third tiers together consume 600 purple. Only Rocket silo uses yellow in this dependency tree.
5. If the frame line has real supplies, bring Robotics forward. Finish Low density structure, Utility science pack and the remaining silo prerequisites. In the modeled order these include Radar, Rocket fuel and any red-and-green technologies deferred below. Budget a further 1,000 of each color for Rocket silo.

From Lubricant to the first available purple consumer, this example needs 1,200 red, 1,200 green and 775 blue. That is 36,000 base lab-seconds or 75 ideal minutes at eight labs. The purple recipe alone unlocks sooner if Processing unit is deferred, but those packs would have to wait for a technology able to use them. From Lubricant all the way to the silo unlock, the same queue has 192,800 base lab-seconds left. Eight labs alone would take **6 hours 42 minutes** at full utilization. Scale labs with supply. This is a first-launch plan. A record attempt requires much earlier industrial growth.

## Test two basic purple assemblers

Use one basic assembler each for iron sticks, rails and electric furnaces. Use two each for productivity modules and purple science. These seven machines cost 154 iron and 32 copper from plates with pooled cable crafts. Feed one electric furnace, one productivity module and 30 rails for every three packs. That is 25 steel per batch. For all 600 packs the line needs 200 electric furnaces, 200 modules and 6,000 rails. Their 5,000 steel is already included in the 31,500 iron plate bill.

| Final purple stage, same five feeders | Total assembler cost | Active recipe power | First 8 packs available by | Lead needed for all 600 |
|---|---|---:|---:|---:|
| Two basic assemblers | 154 iron, 32 copper | 525 kW | 121 s | 121 s |
| One tier-two assembler | 155 iron, 32 copper | 525 kW | 121 s | 1,201 s |

Both options cover the first eight packs at the same time in this model. Sustained output is what separates them. Two basic assemblers can make 8.57 packs per minute, one upgraded machine 6.43. Two basic assemblers require more space, connections and inserters and create more pollution at full load. Reserve upgraded assemblers for recipes requiring a fluid input when space permits.

**What the order buys.** Moving Processing unit just ahead of Production science pack unlocks processors 375 game seconds earlier. It cuts the time to accumulate purple from 1,406.25 to 281.25 seconds. Two basic assemblers cover that shorter interval under the assumptions above. One upgraded machine falls short without extra time or stock. With only one machine, unlock purple first and bank output during Processing unit research.

**Failure conditions.** The two-machine plan needs 221 seconds of lead at four extra seconds between each purple craft and 318 seconds at five. Nine base labs need 313 seconds of lead even without those pauses, while their available window drops to 250. Use a longer queue, another line or stored packs when measured deliveries fall behind. An extra machine only helps if the ingredients and power are available.

The event model starts all seven machines supplied with their external ingredients, allows unlimited buffers, adds two seconds per internal transfer and five to reach the labs. It treats 600 packs as one uninterrupted sequence of 75 eight-pack withdrawals, one per minute. It omits the actual boundary between the two 300-unit technologies, carrying limits, walking, build time, powered inserters and blocked outputs. Those assumptions require a physical test.

### If the player has to carry the packs

Watch modeled delivery to eight labs with an assumed travel budget. I checked the fixed-load case separately. Assume working output chests, two seconds per internal transfer, 50 seconds from pickup through the last lab including a 20-second margin, and 20 seconds back. Reserve 38 eight-pack loads per technology. Twelve trips of 48 and one of 32 deliver 608 packs. This needs 203 crafts, making 609 packs. Eight delivered packs can remain for the silo. The material table below budgets the 600 consumed by the technologies, so this staging plan needs three additional purple crafts up front.

**Use the mandatory Speed module research to cover the deliveries.** Place Speed module and Productivity module 2 after the purple unlock. Together they allow 468.75 seconds of production at eight ordinary labs. The 13-trip schedule needs 421 seconds of lead at immediate restart, 435 with a two-second restart delay, 442 with a three-second delay and 537 with a four-second delay. Even the two-second case leaves just 33.75 seconds to start the supplied line. Prebuild the intermediate machines. At four seconds, wave 67 sets the tightest deadline. Also moving Speed module 2 before the first purple consumer gives 750 seconds in total. That covers the modeled five-second case requiring 632 seconds. No optional technology is added. This reordering is for future attempts. Run 102 already requested Speed module.

This assumes the machines are built and ready when the clock starts. Count from their actual start. Check each lab can receive its portion, the output chests do not block, the player has carrying space and the route actually fits the allowance. With a working powered delivery line, use its measured performance instead. None of these modeled visits has been verified in the game.

## Keep the labs working while steel accumulates

On 60-second research, eight unboosted labs consume eight packs per color per minute. Supplying red, green, blue and purple together takes **576 iron, 233 copper and 74.7 steel per minute** in this model. The steel is made from the iron already counted. Ten fully supplied steel furnaces make 75 steel per minute. The same iron cannot be used for other items.

There are five 30-second red-and-green technologies still required in this scenario. They can fit between the more demanding stages. The calculator tests all 24 prerequisite-compatible subsets. Move enough forward to cover a shortage. If the line is already supplied, proceed to the next unlock.

| Research moved ahead of the two tier-three technologies | Ideal minutes from Lubricant through both | Iron/min | Copper/min | Steel/min |
|---|---:|---:|---:|---:|
| None | 157.81 | 402.3 | 172.5 | 40.9 |
| Solar energy and Concrete | 189.06 | 355.7 | 150.6 | 34.1 |
| Also Electric energy distribution 1 and Accumulators | 205.94 | 336.4 | 141.5 | 31.3 |
| Also Flammables | 209.06 | 333.1 | 140.0 | 30.9 |

The five technologies move 51 minutes 15 seconds of obligatory research earlier. The total work to unlock the silo stays identical. The extra time helps only if the character uses it to prevent later starvation. These totals include the seven assemblers and research packs through both tier-three technologies. They exclude all other infrastructure, frame production, the silo, its modules, fuel and later research.

Only the last row passes the average iron and copper test at 102's measured rates from zero stock. It leaves about 58 iron. Reserving even one minute for delivery turns that into a 275-iron deficit. At 5.9 steel per minute the row is still short about **5,217 steel**. Aim for at least five fully fed steel furnaces in total at the slower pace and check that the line sustains the flow while building buffers. Verify free stock, subtract other commitments, and account for building and powering the line. Increasing smelting is the priority.

## Prepare frames without starving blue science

JeHor's first recorded frames were in the interval ending 57:36, his first yellow packs by 1:24:24. Zaspar's corresponding times were 1:05:00 and 1:43:12. All four are 12-second upper bounds. Both used purple before yellow. They built a long chain early and brought it together later.

102 had made 25 batteries by Lubricant unlock and 26 at the first observation with 220 lubricant. It had made zero electric engines. If available at the machines, **24 batteries, 180 lubricant, 12 engines, 60 electronic circuits and 12 steel** support 12 frames after Robotics. Use the smallest funded quantity up to 12. For 36 yellow packs those frames still need 36 low-density structures and 24 processing units. From zero the entire 36-pack batch costs 1,200 iron, 1,794 copper, 3,660 petroleum gas, 180 heavy oil, 138 coal and 2,100 water before refinery work.

Eight labs consuming red, green and blue on 30-second research already need 312 iron and 160 copper per minute. One tier-two electric engine assembler feeding two tier-two frame assemblers at full output would raise this to about 410 iron and 203 copper per minute. Start small when stock is tight. The full 1,000 yellow packs require 334 frames, and the silo itself needs another 200 electric engines.

## What to use as evidence

Watch predicted two consecutive unlocks in advance, within one 30-second cycle. The Battery prediction was 4,954.28 game seconds, with the observed change in (4,950.817, 4,952.833]. Lubricant was predicted at 5,140.33 and changed in (5,136.383, 5,140.317]. Both completed at the predicted research counts of 1,395 and 1,445. The pack consumption counters did not change across the Battery transition. This supports checking actual completed units for the known queue. Two successes give no estimate of launch odds.

For the next paired practice comparison, keep the same map, starting state, seven machines and eight labs. Change only the order of Processing unit and Production science pack. Record the time to first processor, first purple use, both tier-three completions, any lab stoppage, and actual launch or failure. Keep setup time and failed starts. A headless test can check the mechanics. Only a fresh full attempt can establish a faster launch.

[Clock samples](Practice%20deadlines.csv) · [Oil and launch analysis](From%20oil%20to%20a%20rocket.md) · [Refinery budget](Refinery%20budget.md) · [Portable calculations](../work/phases/README.md)
