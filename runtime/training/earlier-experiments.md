# Earlier practice experiments

These notes document earlier live agents and experimental plans. For the later accelerated launch and its limits, see [the evidence index](../../runs/replays/zaspar/README.md). Run shell examples from the directory containing `lab.py`.

## What the opening test established

Run 101 used a fixed sequence of ordinary actions learned from Run 105, then adapted to the materials it collected. It placed the 38 burner drills, 20 furnaces and one iron chest at all 59 distinct targets in JeHor’s recorded opening. The receipt check also matches the 38 drill directions. It uses normal placement requests through input 3990 and successful build results by six game minutes. Repeated input locations count once. An entity could have stopped or been removed later. This check covers placement alone.

| JeHor practice | Target sites matched | Iron / copper after 6 game minutes | Iron / copper after 6 elapsed minutes |
|---|---:|---:|---:|
| Prior challenger 6dbbc8ef | 32 of 59 | 666 / 51 | 358 / 4 |
| Source agent cb2f7bf3 | 56 of 59 | 545 / 85 | 338 / 6 |
| Full opening 1e4b5be7 | 59 of 59 | 656 / 121 | 359 / 9 |
| Blocked copper row 8e08490e | 54 of 59 | 635 / 161 | 408 / 11 |

Use the final complete observation at or before each cutoff. Elapsed time includes startup, slow simulation and planning. JeHor’s recovered production by six game minutes was 777 iron and 175 copper. The 59-site attempt still trailed by 121 iron and 54 copper. Rock drops and machine load varied. These observations do not isolate the effect of a single change.

Run `python3 evidence/opening.py` to read [the matched receipts](../evidence/opening.json). Supply one or more local run directories to rebuild the checks. Regeneration requires the original practice roster, player plan, job receipts, timing and telemetry. The included extract summarizes the observed events. It cannot independently authenticate the game saves.

At 12 game minutes attempt 1e4b5be7 had made 2 electric drills against JeHor’s 23. Its tenth drill appeared at 920.5 elapsed seconds, compared with 1,027.6 seconds in the prior challenger and 1,054.5 seconds in the source agent. These are first observations at a sampling interval of about two seconds. Drill production is a useful checkpoint. It says nothing by itself about whether the machines are powered or when a rocket will launch.

In 8e08490e a drill went down where the engineer was standing. Pickup 3029 failed. The agent mined the drill to get out and completed Automation in 495.2 game seconds, or 658.8 elapsed seconds. The earlier full opening reached it at 541.5 game seconds, or 657.6 elapsed. The faster research split vanished on the real clock. The operator retired 8e08490e at about 11 elapsed minutes. It never ran the intended lab experiment. The next version checks its position outside the planned copper row before building.

## Experimental JeHor controller

On JeHor practice with `--challenge`, [the transition controller](../agent/transition.py) tries to feed two labs while building three science assemblers. It checks for electric mining research, orders drills from visible inventory and attempts a line with 15 drills and 24 furnaces. The controller hands back to the same autonomous player on an unexpected receipt. The next trial also corrects ten misplaced fuel drops at two neighboring iron drills, puts steel and green research ahead of fast inserters, and adds direct red pack delivery to three labs after the mining unlock. These changes are bundled, so a measured improvement would apply to the whole opening. Compare actual iron output and consumed science alongside time to ten working drills. The [expansion plan](../agent/scale_jehor.jsonl) includes 11 groups compiled from successful player actions. Placing all groups would still require current materials, clearance, power and fuel.

[Green science](../agent/redgreen.py) and [engine supply](../agent/engine_budget.py) are planning helpers. Each uses proposed inputs or available inventory. A first batch of 75 blue science packs needs 38 crafts yielding 76 packs, with 76 engines, 114 advanced circuits and 38 sulfur. Start engines while researching oil products if steel is available. Keep enough components to supply existing labs. Check the resulting pack consumption in telemetry.

## Sustaining research while expanding

In practice attempt `4dd7cda8`, eight labs completed Advanced Oil Processing. Between the first observed blue pack use and the first observed unlock, the game recorded 75 more research units over 282.05 game seconds. It took 302.715 real seconds across those two samples. The eight-lab ideal for this technology at base speed is 281.25 game seconds. Samples come about two seconds apart, and research in progress can cross a sample boundary. This is a comparison for one technology only.

[Inspect the evidence](../evidence/blue.json) for 50 matching placement sites, the 32 deliveries, sample indices and job IDs. Each lab received 4, 2, 4 and 4 blue packs. That is 112 delivered and 80 reported consumed by the unlock. Pack counts and research units are different measurements. Audit a local copy with `python3 -B evidence/blue.py /path/to/4dd7cda8-run-directory`.

[The row helper](../agent/science_row.py) adapts the observed arrangement for future challengers. Choose a clear, visible area next to a powered small pole. Each single column needs 4 × 11 tiles with the green assembler at the top, the lab in the middle and a red assembler at the bottom. The column includes the pole aisle to the left of the green assembler. The layout leaves the lab reachable for later blue, purple and yellow deliveries. The helper requires two additional poles per column even when a nearby pole might suffice. An optional 8 × 11 version connects a second lab. That variant has only been tested offline.

```python
import science_row as sr

# Inspect before submitting anything. Supply a visible green assembler NW
# tile for the proposed site and the center of an existing powered pole.
preview = sr.install(client, origin, 2, pole_center, keep, visit=1)
requirements = sr.demand(2, unit_seconds=30, blue=True)
```

The player must check the dry run, power, stock, walkable space and clearance. Use `execute=True` for an actual visit. Reobserve after building. Use `sr.supply` with a fresh visit number and a reserve for later work. Inspect its receipts, replenish each assembler as needed and check for actual research progress. On a failed or partial action, reconcile all issued orders before trying again. A successful installation does not prove the row is working.

Eight base labs doing 30-second red, green and blue research use 16 sets per game minute at full speed. Sustaining that rate from new inputs takes 312 iron plates and 160 copper plates per minute, including steel production. The 16 engines per minute are part of this same budget. Check engines and copper before adding more labs. Enter actual lab speed with `speed=` if upgrades apply. The planner's upper bound can fall if any unmeasured input is short.

[The late-game calculator](../agent/finish_materials.py) works from remaining purple and yellow pack counts, whether a silo still needs building, and a full unbuilt rocket. For example, `finish_materials(1600, 1000)` prices 534 purple crafts and 334 yellow crafts plus the silo and rocket. Its gross targets include 16,020 rails and 534 electric engines before deducting stock. Refinery outputs must still be produced. The default gives no module discount. The optional `four_prod3=True` scenario includes the cost of producing four modules and assumes all four work from the first part. Use a separate calculation if some parts already exist or modules were added later.
