# Where the records lost time

**Test purple science earlier on JeHor’s map. Protect copper supply on Zaspar’s.** In both cases Claude Fable found a problem in the runner’s commentary. I checked it against the action sequence and the saved production history. The clocks below are game time. Each production sample covers 12 seconds. The video references use the player’s video clock and can be a few seconds off.

## JeHor’s four-minute pause

JeHor queued the last four technologies in less than two seconds. Then from **1:21:48 to 1:25:48** the research counter stayed at 4,965. Across all twenty samples, the factory consumed zero science packs. During the same four minutes it produced 205 red, 220 green, 358 blue, 39 purple and 141 yellow packs. The first three research requests in that final group required purple. Only the fourth required yellow.

| What happened | Evidence | Game time |
|---|---|---:|
| Selected rails | Input 74253 | 1:20:45.5 |
| Selected purple science | Input 74488 | 1:21:11.4 |
| Selected yellow science | Input 74518 | 1:21:16.7 |
| Requested beacon research, two module technologies and the silo | Inputs 74747–74750 | 1:21:42.6–1:21:44.0 |
| First three electric furnaces made | Saved output | 1:22:36–1:22:48 |
| Selected iron sticks | Input 76460 | 1:24:12.1 |
| First 38 sticks made | Saved output | 1:24:12–1:24:24 |
| First 70 rails made | Saved output | 1:24:24–1:24:36 |
| First 210 rails consumed | Saved usage | 1:24:48–1:25:00 |
| First nine purple packs made | Saved output | 1:25:12–1:25:24 |
| Research counter rose by three | Saved output | 1:25:48–1:26:00 |
| First four purple packs counted as used | Saved usage | 1:26:00–1:26:12 |

[JeHor notices the missing sticks](https://www.youtube.com/watch?v=UYXo0P8adpE&t=5049s) and [connects the delay to beacons](https://www.youtube.com/watch?v=UYXo0P8adpE&t=5149s). Research increments and pack usage can fall into different samples. The counter later gained exactly 1,675 units, the sum of 75 for beacons, 300 each for the two module technologies and 1,000 for the silo. It finished at 6,640.

**Move the first stick supply ahead of the rail setup.** One batch of three purple packs needs one electric furnace, one productivity module and 30 rails. Those rails need 15 sticks, 15 steel and 15 stone. Eight iron plates can make 16 sticks. Check the first batch actually reaches the labs before spending extra time expanding yellow science. On a future matched run, compare the first purple pack consumed, progress on beacon research, yellow stock before the silo and actual launch. Earlier sticks alone cannot recover the entire gap. Electric furnaces also arrived late, and transporting the other ingredients still takes time.

Two other plausible mistakes have weaker evidence. [At about 52 minutes](https://www.youtube.com/watch?v=UYXo0P8adpE&t=3130s), JeHor noticed an empty research queue. During the 24 seconds around the refill, the counter still advanced by 26 units with 28 red and 30 green packs used. A short interruption could fit between samples. [Near 1:38](https://www.youtube.com/watch?v=UYXo0P8adpE&t=5885s), he noticed shortages in some labs. From 1:35 to 1:38 his factory made 302 red and 293 green packs and consumed 216 and 242. Check delivery to each lab before assigning speed modules to increase total production.

## Zaspar’s copper warning

[Zaspar describes a lost pole](https://www.youtube.com/watch?v=2PwyPjjoOJo&t=6846s). At 1:45:46.2, input 110844 marked a rectangle for removal. At 1:53:38.3, input 117712 requested a replacement power pole at (−0.5, −344.5), inside that rectangle. This was a ghost request. The replay does not give the exact time a robot changed the connection.

| Two-minute interval | Copper ore mined | Copper plates made | Iron ore mined | Low-density structures made |
|---|---:|---:|---:|---:|
| 1:44–1:46 | 9,767 | 9,784 | 17,562 | 112 |
| 1:46–1:48 | 2,657 | 9,804 | 17,535 | 115 |
| 1:48–1:50 | 2,697 | 9,819 | 17,451 | 116 |
| 1:50–1:52 | 2,700 | 6,453 | 17,397 | 118 |
| 1:52–1:54 | 3,815 | 2,702 | 17,393 | 31 |
| 1:54–1:56 | 10,558 | 2,700 | 17,044 | 43 |

**Copper mining fell 73% while smelting still looked healthy.** The first 12-second interval after 1:46 recorded 286 ore, down from 961 in the preceding interval. The first full interval after 1:53:48 recorded 1,070 ore. Iron mining remained close to its earlier pace. This pattern supports the lost-pole explanation. It cannot distinguish every other change or establish how many seconds the pole cost.

For a future player, check which poles supply the mines before removing structures. After the change, use ordinary observations of powered drills and incoming ore. An ore drop with steady plate output is a reason to inspect the mine while the smelters still have stock. A warning based on plates alone would have arrived several minutes later here.

## Evidence and scope

The original [JeHor Any%](https://www.speedrun.com/factorio/runs/y8ovjjwm) and [Zaspar Default Settings](https://www.speedrun.com/factorio/runs/yvk04e8m) runs are separate benchmarks. Their starting maps migrated to 2.1.28 are practice. This analysis uses archived data. Neither change has been tested through a new victory.

[Inspect twelve-second counts](../work/practice/record_windows.csv) · [Check the receipt and history scripts](../work/practice/READ-EVIDENCE.md) · [Decode the source replays](../../../runtime/records/README.md) · [See what reached the practice players](Opening%20findings.md)
