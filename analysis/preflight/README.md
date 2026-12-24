# Factory launch preflight

The early gear change worked. Moving two 90-plate inputs forward eliminated a 42.02-second wait on the next gear pickup. At the second gear receipt, r182 and r183 were 43.50 seconds ahead of r181. Checking later steps changed the verdict.

| Guide practice | What happened | What it means |
|---|---|---|
| r181 | Collected 446 belts. The lowest balance before the next collection was 3. | Repeating the downstream receipts requires at least 443 belts in that draw. |
| r182 | Collected 406 belts and ran out at step 2488. | This pickup was 37 short of the amount needed for the full interval. |
| r183 | Collected 406 belts, withdrew 96 iron and queued 20 belt pairs. | Reached the same placement with 39 belts in hand, 16.47 seconds earlier than r181. |
| r183, later | Collected 230 magazines instead of 234 and had 27 of 30 at the fifth turret. | Three more would have paid this order. Four would have restored the previous one-magazine reserve. |

This comparison uses equivalent placements on one Guide map. The material differences were measured in native play. The estimate of 443 belts holds other transactions and craft completions fixed. Other supplies also changed, so the comparison cannot isolate every cause. The inventory checks were developed from these runs. They were not blind predictions of r182 or r183.

## What cleared the turret

r184 used 16 extra iron for four more magazines. It delivered all 30 at step 6044 with one in reserve, 21.73 seconds ahead of r181 at the same turret. The next failure was an enemy attack. The chest at (42, −107) supplied 140 and 120 steel before it was destroyed at tick 340318. The next 170-plate pickup found no chest. Protect the steel line or prove a replacement before relying on more withdrawals. Neither a stock delay nor a longer timeout can restore a destroyed building.

## The gap to a launch

At minute 103 in r180, 2 of 36 labs were working. Processing Unit was 43.45% complete. The route still needed 175,939 base lab-seconds for mandatory research. Eleven required technologies with a science cost and the launch order were missing from the plan. The reference is the specified Zaspar replay at tick 426719. Human playbacks and Guide attempts are separate.

| Assuming every lab is fed continuously from minute 103 | Fed labs needed for research alone before Zaspar | Seconds left at 150 minutes after research | Blue pack equivalents per minute to 150 |
|---|---:|---:|---:|
| Remain at research speed 2 | 126 | −438 | 66.9 |
| Complete the queued speed 3 | 106 | 89 | 72.2 |
| Also add speed 4 immediately | 94 | 390 | 82.9 |

These scenarios finish the current technology, apply upgrades at their actual prior speeds and assume all missing required technologies can run when needed. No delays for construction, power, routing, material shortages, or the launch itself are included. Labs have no module or beacon bonuses. The table assumes 36 labs for the 150-minute column. More labs, speed upgrades or different production systems change the comparison. Ordinary parts alone take 300 seconds at base speed. Even a four-speed-3-module silo without beacons takes 100 seconds for 100 parts with no shortages.

The factory made 292 blue packs from minute 84 to 103, averaging 15.37 per minute. Pack equivalents measure remaining research work. They do not subtract stock in storage or labs. The practical priority is earlier automated production and delivery. An extra speed upgrade increases demand before it pays back. Reaching a science color does not establish record pace.

## Waiting and overlap

r180 spent 56,177 ticks on stationary shortages during pickups that eventually succeeded. The crafting queue was already empty for 20,564 ticks, busy for 35,137 and uncertain for 476. All 14,137 steel wait ticks at (−34, −26) overlapped crafting. Iron and gears had 8,712 ticks of confirmed empty queue between the two largest sources. These are observed delays. Only matched later receipts show how much time a change actually saves.

## Reproduce the checks

Extract this folder and run the commands with Python 3.9 or later. No engine, login or network is required.

```sh
python3 -I -B control/check.py
python3 -I -B control/check_pickups.py
python3 -I -B control/check_clock.py
```

The package includes six inventory examples, five blocked stock draws and a separate chest loss, selected receipts, recipe and technology data, clock comparisons, and the timestamped reviews. The checks recompute the examples and research scenarios and reconcile stored wait totals. Rebuilding the original waits requires the complete native logs, which remain on the original machine. The broader cost.screen function likewise needs the archives. Paths in this copy are relative to the package.

## Evidence limits

- The 35 historical outcomes include 17 stock shortages in the world and three character inventory shortages. This selected sample cannot estimate the failure rate of all attempts. The magazine shortage in r171 could be reproduced from r170 and the proposed orders. Variable transfers required later receipts for two other inventory examples.
- Reviews in the reviews folder were recorded during attempts using only previous controls and proposed plans. In r177, previously short pickups succeeded but a different chest failed with 20 of 82 circuits. In r178, the four-chest review included the actual failed order but did not predict its shortage. r179 collected 328 circuits. A later iron pickup saw 39–40 plates across 57 fresh readings, with a final timeout repeating the last reason. r180 and r181 then stopped on the second circuit batch at 49 and 67 of 82. No blocked order earns supply credit.
- A read-only review is a request to inspect a source. Direct alerts can succeed. Unreached orders provide no evidence of success or failure. Original saved reviews are preserved, including any legacy repeated terminal reason. Recomputed checks count fresh wait events only. Unix seconds record review and exit times.
- firstGap models bag costs assuming draws succeed and crafting is instantaneous. stoppedAt marks incomplete coverage. ifPriorDrawsRepeat is a separate scenario matching earlier variable draws at the same place in the same order. controlBuffers reports the observed low before the control's next pickup of that item or the end of its recorded interval. It gives no credit to the candidate.
- shortAtControlSnapshots shows the first request above prior receipts and three recent steady machine readings. recheckAfterPlannedChange separates sources with proposed inputs or recipe changes. Neither is an admission rule. Missing stock data stays unknown. The tool does not change a run, actor, guard or scoreboard.

All 42 host checks passed. Five of nine human recordings had verified native wins in the playback snapshot. No new autonomous launch was verified.
