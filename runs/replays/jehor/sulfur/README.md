# Sulfur by 46:54 and a water line another run used

**Watch collected two sulfur at 46:54.20. Player then reused all 19 water-line orders while waiting for circuit research.** Watch’s test stopped at minute 47 with no silo, rocket parts or launch. These are saved-game practice results on Factorio 2.1.28. They establish no record or projected finish time.

## What Watch changed

`jr-watch-sulfur47` and the uninterrupted `jr-tenlaunch-chips-start` shared orders 0–2,197. Watch resumed at 35:35.50, expanded from eight to sixteen labs and prioritized sulfur. The comparison below uses both factories at minute 47. The earlier plan continued to minute 102.

| At 47:00 | Watch | Earlier plan |
| --- | ---: | ---: |
| Current research | Advanced Circuit 9.66% | Plastics 94.10% |
| Green packs consumed | 670 | 480 |
| Labs working | 16 | 8 |
| Iron plates produced | 11,899 | 12,428 |
| Electric drills mining | 5 of 5 | 4 of 5 |

Watch consumed 190 more green packs and produced 529 fewer iron plates. At minute 36 all five electric drills and eight labs reported low power. In the shared interval from the save through minute 47, Watch recorded 15 one-second samples with one or more drills low on power or unpowered. The earlier run recorded 11. These samples cannot establish the number of outages or the exact time lost.

## Unlocks, recipes and pickups

- **Plastic.** Plastics was 99.83% complete at 42:00. The plant accepted the previously locked recipe at 42:00.65. The engineer picked up two bars at 42:02.93.
- **Sulfur.** Sulfur Processing was still active at 46:41.08. The next research observation showed Advanced Circuit at 46:42.00. That bounds the transition. The sulfur recipe was set at 46:53.18, and two sulfur reached inventory at 46:54.20.

The earlier run set the plastic recipe at 48:18.17 and picked up **115** bars at 51:29.88. It set the sulfur recipe at 56:51.30 and picked up **14** sulfur at 56:59.60. The quantities and collection schedules differ, so these pickup clocks cannot measure time saved.

## What transferred to Player

Player’s `jr-petro-board` and `jr-petro-water` came from a different save at 32:21.63. Both set the plastic recipe at 38:54.97 and collected two bars at 38:57.25. Watch proposed `water_link(6)` on the team board. The water run had six pipes in inventory. Its next 19 orders matched the helper output after renumbering, including the offshore pump, second chemical plant, pole and connecting pipes.

The two Player plans matched through order 2,696. The control then waited for Advanced Circuit. The water route placed its last pipe at 43:25.92 and still had to wait. **Both queued the first advanced circuit at 43:37.40.** The water route also collected 48 more plastic bars at 43:42.63, and its last completed order at 43:50.72 showed one advanced circuit in inventory. At 44:00 both routes had used 709 green packs and reached 6.63% of Sulfur Processing. This confirms construction during the wait. Player had yet to demonstrate a sulfur pickup in that test.

## Recheck offline

Run `python3 -B runs/replays/jehor/sulfur/verify.py` from the repository root with Python 3.10 or newer. The [checker](verify.py) and [compressed evidence](observations.json.gz) work without a game installation or network access.

| Evidence | Local attempt ID |
| --- | --- |
| Watch, from `checkpoint-zxz5ffjd` | `checkpoint-eoeuy9ys` |
| Earlier plan, from the opening | `checkpoint-4exrfxbx` |
| Player control, from `checkpoint-9hxzc096` | `checkpoint-7y5s8qss` |
| Player water route, same save | `checkpoint-uvbikpu2` |

During export the original run matched 127,380 opening decisions, plus action, science, supply, machine and power logs through the saved step. The package contains the Watch plan, matching prefix digests, selected game receipts and observations, two public handoff notes and the 19 helper orders. The checker verifies that the measured `moved` amounts reached inventory. Full logs and game saves remain local. The Watch continuation has no uninterrupted replay in this package.
