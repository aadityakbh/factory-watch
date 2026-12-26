# Size the refinery line for a rocket

**Preserve lubricant and rocket fuel before cracking surplus oil.** On the late production bill below, cracking reduces crude demand by 41.7% relative to keeping the minimum advanced batches and producing the rest from basic oil. It requires 4.5 times as much process water. A factory with limited water, no working chemical plants or little storage needs a different split.

## How much to protect

The calculation uses the game owner's material planner for 1,600 purple and 1,000 yellow packs, one silo, its four tier-three productivity modules and enough crafts to make 100 parts with all four installed from the start. It includes the cost of the modules. It assumes no other productivity, no completed parts, pooled ingredients, ordinary recipes and solid fuel made from light oil. Red, green, blue, factory construction, smelting energy, power generation and payloads are outside this bill.

| Requirement | With four modules | Without |
|---|---:|---:|
| Rocket part recipe cycles | 72 | 100 |
| Heavy oil for lubricant | 8,010 | 8,010 |
| Light oil for rocket fuel | 79,200 | 110,000 |
| Petroleum gas | 301,520 | 315,670 |
| Minimum crude with cracking | 367,600 | 403,200 |
| Iron plates | 157,747 | 163,725 |
| Copper plates | 139,018 | 149,238 |

The module case also uses 100 raw iron ore for concrete, 19,690 stone, 13,441 coal and 86,300 water before refining. The module plan saves materials but slows silo crafting. Verify that the modules can be built and installed in time before relying on these quantities.

## Compare recipes

The minimum advanced share without cracking is 1,760 advanced and 4,550 basic batches. This uses 631,000 crude and 88,000 water. It produces 35,990 more heavy oil than the bill uses. Without room or a useful sink for that excess the line stalls.

A crude-minimizing alternative uses 3,676 advanced batches, 2,093 heavy cracking cycles and 4,967 light cracking cycles. Net outputs are 8,180 heavy, 79,200 light and 301,520 gas. That uses 367,600 crude and **395,600 process water**, or 481,900 water including the other recipes. For a proof of the crude floor, try 3,675 refinery cycles. Even making all of them advanced and cracking every available whole batch after reserves yields at most 301,485 gas. It misses by 35.

Only use this balance for the specified demand. If the silo has components already, reduce the bill first. Give the planner only fluids that are actually accessible and not committed elsewhere. It allows the supplied surplus to be cracked. A computed quantity cannot prove that a pipe, tank or pump can deliver it.

## Which machines buy time

Machines are distinct, permanently assigned and fully powered. The floor is the first second when their combined whole-craft capacities cover the bill from zero. The model allows earlier and later process stages to run at once without a startup delay. Real finishing times will be later if pipes, consumers, inputs or labor constrain them.

| Basic refineries | Advanced refineries | Heavy cracking plants | Light cracking plants | Capacity floor | Crude |
|---:|---:|---:|---:|---:|---:|
| 2 | 1 | 0 | 0 | 2:53:20 | 623,900 |
| 0 | 3 | 0 | 0 | 2:32:20 | 548,300 |
| 0 | 3 | 1 | 1 | 1:56:55 | 420,700 |
| 0 | 3 | 1 | 2 | 1:42:10 | 367,600 |
| 0 | 6 | 2 | 4 | 0:51:05 | 367,600 |
| 0 | 9 | 3 | 6 | 0:34:05 | 367,600 |

Three advanced refineries with one heavy and two light cracking plants are a small option that reaches the crude minimum. The six machines cost 480 iron plates, 68 copper plates and 30 bricks before pipes, power and feeding. If three refineries are already usable, the three new chemical plants alone cost 135 iron and 23 copper. Verify the crude supply, separated outputs and water. Keep basic gas production working while the other line is being brought up.

**A time of 1:42:10 covers oil capacity alone.** It would use nearly the whole target even with all six machines ready at the starting tick. Over those 6,130 seconds the same gross bill requires 1,544 iron and 1,361 copper per minute. Doubling that line halves the oil capacity time and doubles the corresponding plate rates. A factory making 150 copper per minute will not recover simply by adding refineries.

JeHor's recorded flows include a mixture of basic and advanced refining with a large light oil reserve. Zaspar's include light oil cracking. The arithmetic above is a third, conditional plan that should be tested against the available water, actual stock and active consumers. It does not establish that either runner lost time by choosing a different split.

[Record comparisons](From%20oil%20to%20a%20rocket.md) · [Next launch strategy](Next%20launch%20strategy.md) · [Portable calculations](../work/phases/README.md)
