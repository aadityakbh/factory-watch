# Default launch decision

**Reject another run of the existing launch plans.** Anvil has the lowest whole-route time floor among the six recorded terminal plans. Regrouping its deliveries reduces the movement floor by 59.6%. The revised route still requires at least 2,611,284 ticks from the opening, against 539,249 available after tick 751. These are lower bounds. No game was booked.

## Which launch route came closest?

The review scanned 2,948 saved experiment plans for a final accepted launch order. All six matching files trace back to the same seed, 950356627. Two are identical Wire6 plans. The old Three Cells receipt records a real native launch from a late practice checkpoint at tick 18,295,064, about 84.7 game hours. It does not establish a fresh autonomous victory within 150 minutes.

| Route | Orders | Forced craft ticks | Minimum movement ticks between transfers | Larger bound |
|---|---:|---:|---:|---:|
| Anvil | 135,436 | 2,057,580 | 6,461,395 | 6,461,395 |
| Nearbank 2924 | 132,735 | 2,022,240 | 6,651,699 | 6,651,699 |
| Earlywest | 132,735 | 2,022,240 | 6,652,062 | 6,652,062 |
| Three Cells, late practice | 115,470 | 7,444,350 | 2,071,050 | 7,444,350 |
| Wire6, two copies | 115,469 | 7,444,350 | 2,071,624 | 7,444,350 |

This comparison applies a common movement model to the saved orders. Anvil used a different historical cutoff and stopped at step 7802 while walking to steam. Its repricing is conditional on the reviewed 150-minute controller. There was no change to the original actor. For each pair of required transfer stands the calculation allows 0.23 tile at each end and movement up to 0.25 tile per tick. Handcraft costs include only explicit crafts forced by a later empty-queue check and omit adjustable furnace batches. The test takes the largest of movement, handcraft and command bounds because these activities overlap.

## Where the time goes

The last common inventory used for the changes is step 7798 at tick 331,451 with an empty queue and 138 coal. There are 208,549 ticks left to the ceiling and 95,267 to beat the human replay. The remaining forced handcraft floor alone is 1,901,730 ticks.

| Anvil pricing | Whole movement floor | Remaining movement floor | Peak modeled bag |
|---|---:|---:|---:|
| Original | 6,461,395 | 6,377,933 | 61/80 |
| Batch 346 boiler trips | 4,691,722 | 4,608,287 | 61/80 |
| Batch and regroup nearby transfers | 2,611,284 | 2,527,849 | 80/80 |
| Keep 8 inventory slots open | 2,621,286 | 2,537,851 | 72/80 |
| Keep 16 inventory slots open | 2,636,766 | 2,553,331 | 64/80 |
| Automatic steam only, hypothetical | 4,270,482 | 4,187,354 | 61/80 |
| Automatic steam plus local groups, hypothetical | 2,287,786 | 2,204,658 | 61/80 |

**Use the 64-slot version as a planning reference.** It gives up only 25,482 ticks of the modeled saving in exchange for 16 spare slots. The four actual permutations retain all orders, counts, stands, per-entity order, launch request and craft barriers. Only transfer requests move within contiguous transfer blocks. Repricing the bag from the measured inventory gives no negative balance. This static calculation assumes every future transfer succeeds. It cannot certify source availability, timing, access, stack fragmentation or the absence of power failures.

The automatic steam scenarios remove 2,422 boiler deposits and the corresponding volume from source pickups. No successful belt supply is assumed for promotion. Even this optimistic change leaves 50,330 coal to collect, down from 268,100. Four completely full iron chests and eight unmodified drills producing continuously at 0.5 coal per second yield only about 20,300 by the deadline, ignoring lost production and allowing full opening chests. These numbers describe the specified western supply, not all possible coal on the map.

## Production first

The remaining Anvil orders request 220,288 iron plates, 170,560 copper plates and 22,250 steel plates. At 3.2 seconds per iron or copper plate and 16 seconds per steel plate, meeting all those draws from new production would need about 463 stone-furnace equivalents on average in the remaining time. This is a scale estimate before subtracting on-site stock. It is not a lower bound on machine count. The minute-92 sample showed 111 stone furnaces. Construction and continuous feeding both matter.

The measured manual fallback uses ten drills and a belt line to supply 12 furnaces. All 12 were working at minute 21 with 125 plates still inside. The next policy must measure extraction and consumption as well as production. Use the included flow checks for observed ore supply, funded fuel, plate removal and demand. Each new map needs its own placement and route checks.

The separate stationary construction design requires a powered roboport, a provider chest, a robot and a real build item. The initial proposal has no native evidence. The next calibration must prove a real ghost request, a robot delivery, a physical entity and the corresponding debit. The current game controller remains unchanged.

## Reproducing the offline checks

From the repository root, run `python3 analysis/campaign/verify.py transport`. [How verification works](../README.md).
