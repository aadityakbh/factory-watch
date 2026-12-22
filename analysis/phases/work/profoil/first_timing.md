# First pickup timing for a five-drill iron row

This deterministic offline model compares one new installation from a common budget. It uses the synthetic charted patch in `test_ore_feed.sample`, the accepted input geometry in `input_first.py` and the local base-game recipe table. It does not simulate player controls or a particular map. The time values are game seconds.

**Choose the input-only row if the player needs loose plates and can leave the exit unbuilt.** With the same exit commitment, postponing installation until the first pickup loses 39 usable plates by 180 seconds against a working downstream consumer. If eight direct sites are available and powered, they outperform both five-drill layouts on iron after capital in the reference case.

## Same starting inventory

All options begin with five drills, eight stone furnaces, eight inserters, eleven small poles, thirty-five belts, 69 loose iron, 14 loose copper, 73 coal and 720 kW of existing spare electrical capacity. Assume the engineer can use all stock, has free inventory space and starts six seconds from the sites. Only the extra materials required by a chosen option are committed. The direct cases assume adjacent usable ore, each drill feeding one furnace without arms or belts. They need three and four poles respectively. The eight-site option crafts three extra drills.

Each deadline is an independent first-pickup trial. Each cell shows **delivered iron / delivered iron less committed iron**. A negative result means the committed iron has yet to pay back. Prebuilt components are valued at their replacement iron. This is different from available cash. The CSV's `liquid_delta` deducts only newly committed loose iron and never converts unused gear to plates.

| Plan | Iron / copper committed | kW / coal reserved | 60 s | 120 s | 180 s |
|---|---:|---:|---:|---:|---:|
| Input only, one manual sweep | 201 / 41 | 578 / 67 | 66 / −135 | 217 / 16 | 366 / 165 |
| Full, immediate exit | 257 / 53 | 706 / 72 | 69 / −188 | 219 / −38 | 369 / 112 |
| Full, first manual sweep then exit | 257 / 53 | 706 / 72 | 66 / −191 | 217 / −40 | 330 / 73 |
| Five direct pairs | 115 / 25 | 450 / 46 | 60 / −55 | 153 / 38 | 247 / 132 |
| Eight direct pairs | 184 / 38 | 720 / 73 | 71 / −113 | 220 / 36 | 372 / 188 |

Both full options commit and queue eight output arms plus sixteen belts from the outset. They add 56 iron, 12 copper and 26 seconds of handcrafting. The only treatment difference is when the exit is installed and whether the engineer takes an initial manual batch. For the 180-second deferred trial the engineer returns the first 217 at second 120, walks back, installs the exit by 132.88 and the downstream consumer accepts 113 more. For earlier deadlines the first sweep ends at the deadline. Each plate can be credited once.

## Timing and fuel assumptions

- At time zero the engineer starts one crafting queue. Queued parts become available by cumulative stage bill, preserving recipe batch leftovers. Walking and construction overlap the queue. Setup costs two seconds per group, 0.12 seconds per placed fixture and 0.30 seconds per furnace for manual coal. These are scenario parameters. The common build has 27, 20 and 20 fixtures. Full adds two groups of 12. Common ready time is 22.44 seconds. Immediate full finishes at 29.44 seconds. The first direct group of four starts as soon as its own bill is available.
- The input row has five miners at 0.5 ore/s each, with 3–15 belt tiles to the inlet. One lane runs at 1.875 tiles/s and up to 7.5 items/s. Dispatch is ideal round-robin across eight arms at offsets 1, 4, 5, 8, 9, 12, 13 and 16. Ore waits if a stage is unfinished. Each input swing takes 0.6 seconds and each furnace processes one plate per 3.2 seconds. Direct pairs receive one ore after two seconds at nominal duty. Finite belt buffers, priority effects, phased starts, mixed ore and brownouts can reduce practical output.
- A manual sweep costs 0.6 seconds per site including local movement. Earlier stations stop crediting production earlier. Allow six seconds each way to the point of use. The engineer may wait at the row until pickup. Optional off-site work gets no value. The automated exit has a 1.2-second arm cycle, belt transit and an existing consumer accepting 2.5 plates/s at the outlet. That is an optimistic use case for full automation. Plates entering this consumer count as usable for the intended task. They are not loose plates in the player's bag. If the task specifically requires hand stock, set `receiver=0` unless a collection route is available.
- Reserve five coal per furnace and an additional ceiling of 180 seconds at the entire electrical allowance, using 4 MJ/coal, 90 kW/drill and 16 kW/arm. This charges fuel availability before deployment. Actual burning depends on duty. Existing power generation, its delivery and wiring reach are prerequisites. No additional capital is included for generation, sink or terrain clearing. The simulation rejects a budget shortfall. Capital values exclude any iron assigned to copper, fuel or travel.

## Where the choice changes

One parameter varies at a time. The numbers are discrete sensitivities at 180 seconds, not measured game thresholds.

- At 27 seconds each way input only beats immediate full by 2 iron after capital. At 28 seconds it loses by 1.
- At 91% drill duty input only beats five direct pairs by 1 net iron. At 90% it loses by 3. The direct drills can drop to 62.5% steady duty before their stone furnaces become ore limited.
- With 17 seconds of preexisting queue work input only trails eight direct pairs by 1. With 18 seconds it leads by 1. Eight direct pairs also require 720 kW versus 578.
- At an outlet accepting 2.12 plates/s the two complete rows tie. At 2.10 first collection wins by 3, and at 2.14 immediate automation wins by 2. The manual sweep moves a batch around that constraint.
- With all components initially uncrafted, the same raw inventory for every option is 257 iron, 53 copper, 40 stone and 6 wood, plus the power and coal above. Handcrafting the input row takes 87.5 seconds, full takes 113.5. At 180 seconds input only yields +8 iron after capital, immediate full −104, five direct +83 and eight direct +91.

From this directory run `python3 -B first_timing.py` for the 45-case CSV and sensitivity printout. Run `python3 -B -m unittest test_first_timing` for the six test groups. No game, network or engine is used.
