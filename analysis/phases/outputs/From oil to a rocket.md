# From oil to a rocket

**Two practice players on the same JeHor map reached different bottlenecks.** Run 105 had unlocked blue science by 1:16:47.57 but had consumed no crude oil, made no petroleum gas and produced no ordinary engines. Run 102 had already made 80 blue packs and registered eight used by 1:08:28.82, with only five electric drills made. These are game times. No practice launch is established in the included observations.

The next strategy to test is to keep the large iron supply of 105 while starting the oil and engine work when the technology becomes available. In 102, the first requests for basic refining, plastic, ordinary engines and sulfur preceded the blue science recipe. Confirm that each step produces something before the player leaves it unattended. A refinery recipe can be set while the refinery is idle.

## Verify research before diagnosing a stall

I previously described two minutes of unchanged red and green pack counts in 105 as a research stall. **That conclusion was too strong.** The pack counts were flat. The direct research counter for those two minutes was not captured by Watch. A later reading confirmed the player did unlock blue science.

These are sums from the original saves over complete 12-second intervals at the end of each run. The first number comes from the game's separate research counter called `science`. The others are changes in the reported item consumption counters.

| Window | Research units | Red | Green | Blue | Purple | Yellow |
|---|---:|---:|---:|---:|---:|---:|
| JeHor after 1:33:00 | 990 | 584 | 638 | 596 | 609 | 613 |
| Zaspar after 1:45:36 | 998 | 686 | 671 | 680 | 674 | 660 |

The windows start at the first full sample boundary within the last 1,000 registered research units and end at the last full sample. JeHor gained 29 research units in the first 12 seconds of this window with zero yellow packs registered as consumed. Zaspar gained 27 with zero reported. A pack can still be in use when a sample ends. The whole-run totals of 613 and 660 yellow packs also argue against using the counters to calculate how many packs must still be made.

A [Factorio developer explained](https://forums.factorio.com/viewtopic.php?p=421891) how combining partially used packs during transfers between labs can escape the consumption statistics. A [later report for 2.0.32](https://forums.factorio.com/viewtopic.php?t=127072) describes a similar discrepancy. These reports suggest a possible mechanism. The saves alone cannot attribute a particular missing count to a transfer.

**What to teach the coach**

1. For unlocks, verify the completed technology. For progress, compare the same player's current research fraction and changes in `science`. A change of technology can reset its fraction. One research unit may represent a different duration on another technology.
2. Treat a positive pack reading as evidence of reported use. If counts are flat while research rises, preserve the working line. If both are flat over an appropriate interval, check the active technology, available packs, lab inputs and power.
3. For stock, use confirmed reachable inventory, deliveries and active recipes. A lifetime count of packs made less reported use can overstate what remains.
4. For the win, require the victory event or verified end save. No amount of blue science proves a rocket launch.

The independent evidence for JeHor's [earlier four-minute pause](Where%20the%20records%20lost%20time.md) still holds. His research counter as well as all five pack counters stayed flat across 20 complete samples from 1:21:48 to 1:25:48.

## Protect the oil supply

Run 102 completed Advanced Oil Processing between 1:13:01.08 and 1:14:14.33. Over the longer interval to 1:15:02.48 the counters rose by 300 heavy oil, 540 light oil and 2,820 petroleum gas. The normal recipes account for that with 12 advanced batches and 48 basic batches. Crude consumption rose by 6,100, leaving 100 crude beyond those completed batches. A batch in progress could explain it. Lubricant was still zero at that observation. The same interval left the blue use counter at 80 while green continued to rise. Battery research, requested in this run, uses red and green only.

The two records show different approaches to the same problem.

| Player and game minutes | Basic refinery equivalents | Advanced refinery equivalents | What happened to light oil |
|---|---:|---:|---|
| JeHor 56–60 | 10 | 2 | Produced 4,320. Used zero. |
| JeHor 64–72 | 10 | 5 | Produced 21,600. Used zero. |
| JeHor 76–78 | 45 | 5 | Produced 5,400. Used zero. |
| Zaspar 64–68 | 0 | 10 | Produced 21,600. Used 9,770. |

These are output equivalents at full speed, with no assumed bonuses, coal liquefaction or net changes in unfinished batches. Each machine runs 12 cycles per minute. JeHor’s final map independently shows 45 basic and five advanced recipes. Zaspar's last row balances with 240 light oil cracking crafts, which turn light oil into gas, plus 257 solid fuel crafts. This accounts for all 9,770 light oil used. It does not prove the exact machine layout.

**On a small three-refinery factory**, start with one advanced unit while keeping the others available. Connect water and provide separate destinations for heavy oil, light oil and gas. Give the advanced gas outlet access to a consumer such as plastic. If basic production fills that outlet, heavy oil for lubricant can stop too. Check for actual lubricant once unlocked. Two basic units can continue to support the gas for 28.8 blue packs per minute with no other use, if their outputs stay clear.

At full rates over ten minutes, one advanced and two basic units consume 36,000 crude and 6,000 water. They produce 3,000 heavy, 5,400 light and 17,400 gas. At 16 blue packs per minute those packs account for only 6,000 gas. The other 11,400 must have storage or additional consumers. Treat this as a capacity check. Inspect actual tanks and connected lines before switching another refinery.

## What JeHor saved for the rocket

By minute 86 JeHor had made **74,340 light oil and used zero**. Over the next 16 minutes he used 103,020, made another 30,015 and produced 912 rocket fuel. He had accumulated the oil before building most of the fuel. Zaspar began converting light oil much earlier.

With solid fuel made entirely from light oil, one rocket fuel takes 110 light oil. Each ordinary rocket part craft takes ten rocket fuel, ten processing units and ten low-density structures. Here is the nominal stock for a fresh silo, with no productivity on the intermediate products.

| Silo setup | Crafts for 100 parts | Required of each component | Light oil equivalent |
|---|---:|---:|---:|
| No productivity | 100 | 1,000 | 110,000 |
| Four active tier-three productivity modules throughout | 72 | 720 | 79,200 |

The four modules add 40% to part output under the installed base recipes. They also slow crafting. Confirm the effect before lowering the target. JeHor's light oil through minute 86 was about 94% of the second row's requirement. This comparison does not imply all that oil was connected or usable. Both records produced four tier-three productivity modules. The exact insertion times are unknown.

## A shortage that could not be fixed by faster clicking

Take the last 12-second boundary before the first recorded rocket fuel consumption. Subtract all earlier reported uses from each component's production. This gives a generous budget for the silo because items may still be on belts, inaccessible or committed elsewhere.

| Player | Game time | Fuel | Low-density structures | Processing units |
|---|---:|---:|---:|---:|
| JeHor | 1:40:48 | 888 | 932 | 971 |
| Zaspar | 1:54:48 | 752 | 591 | 725 |

**Zaspar was at least 129 structures short** of the 720 used in his final 72 cycles. By 1:57:24, even crediting every additional structure to the silo, his cumulative budget was only 704. At ten per craft, 70 crafts could make at most 98 parts at a 40% bonus. The first reading covering 720 structures came at 1:57:36, with 724. The first reading with 100 parts was 1:58:00. At that point the reported balance was just five structures, versus 188 fuel and 28 processors.

This is a constraint given the observed production and prior spending, assuming the normal recipes and no unrecorded source. It does not establish how many seconds a different route could save. JeHor's first window with at least 100 parts ended at 1:42:12. His counters record 106 parts and 760 fuel consumed. A larger budget at the first boundary is consistent with a quicker finish once part building began.

**Test an earlier reserve for low-density structures.** They compete with yellow science for the same supply. Protect enough materials to finish the remaining yellow research, using actual lab progress, accessible packs and committed batches. Direct the rest to the silo. Keep copper mining and delivery working through that transition. Adding fuel capacity alone could not have covered Zaspar’s missing structures.

[Practice evidence](Practice%20oil%20and%20science.csv) · [Oil production](Oil%20production.csv) · [Research counters](Research%20counters.csv) · [Rocket inputs](Rocket%20inputs.csv) · [Five checkpoints](Five%20checkpoints.md) · [Reproducible checks](../work/phases/README.md)
