# How six red packs changed the 28-minute result

**At minute 28 the aligned route had used 192 green packs against JeHor’s 190. Every lab was waiting for supplies.** Steel production was 120 against 30, while red packs used and iron production both trailed. This was a temporary advantage on two measures of a saved-game test. No rocket or finish time was measured.

Each pair shows **practice / JeHor** at the same game minute. The first two comparisons use the same opening, equipment and total science deliveries. The third plan changes supply orders earlier in the run.

| Plan | Minute | Red used | Green used | Steel made | Iron made | Labs working |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Split | 28 | 398 / 417 | 186 / 190 | 120 / 30 | 11,524 / 23,914 | 0 / 12 |
| Aligned | 28 | 404 / 417 | **192 / 190** | **120 / 30** | 11,524 / 23,914 | 0 / 12 |
| Aligned | 30 | 404 / 517 | 192 / 289 | 120 / 265 | 11,525 / 28,929 | 0 / 12 |
| Third batch | 28 | 398 / 417 | 186 / 190 | 120 / 30 | 11,524 / 23,914 | 12 / 12 |
| Third batch | 30 | 449 / 517 | **240 / 289** | 120 / 265 | 11,525 / 28,929 | 12 / 12 |

## The six-pack comparison

The **split** plan gave each of the six eastern labs 17 green packs and 16 red packs. Each needed one more red pack to use its final green. At game time 25:08.25 the **aligned** plan began sending one red to each eastern lab. It paid for those six by reducing a delivery to each of the six older labs from three red packs to two. The other requests matched after renumbering. Both plans sent 366 red and 192 green packs to the labs after the save.

The redistribution raised consumption by six red and six green. It left the factory with no unused green packs. Both plans also put 60 iron plates into each of ten stone furnaces. That batch produced 120 steel by minute 26. No additional steel appeared through minute 30 on the aligned route. JeHor produced another 235 between minutes 28 and 30.

## Why the extra supply fell short

The **third batch** branched at order 1,543, before the last of the six initial labs was installed. It added copper pickups and component refills. At minute 28 it had consumed 186 green packs, six below the aligned run. Subtracting 192 from its later score would mix two different games.

Between 28 and 30 the third plan consumed **54 more green packs**. JeHor consumed **99**. The deficit grew from 4 to 49. The last green delivery arrived at 29:34.17. At the cutoff the factory had delivered all 288 green packs, used 240 and still had 48 unused. All 12 labs were working. Making a third batch helped, but total production was already one short of JeHor’s consumption, and many packs had yet to be used. The data do not isolate one cause of the slower research.

Iron output rose by just one plate during those two minutes. All 40 drills were blocked at minute 30. A follow-up could compare earlier deliveries and extra lab capacity separately, with the same fuel and furnace unloading schedule.

## Reproduce the comparison

Run `python3 -B runs/replays/jehor/verify.py` from the project root. The [checker](twelve.py) reads the [compressed evidence](twelve.json.gz), the [shared opening receipt](receipt.json) and the [JeHor reference](../../../runtime/watch/desktop/jehor-scale.json). It checks the branch point and transfers, then prints every two-minute comparison from 26 through each cutoff.

| Trial | Local attempt ID | Orders including the opening |
| --- | --- | ---: |
| `jr-watch-split28` | `checkpoint-0txehyrz` | 1,959 |
| `jr-watch-align` | `checkpoint-e1zq1cf_` | 1,965 |
| `jr-watch-third` | `checkpoint-l3__q9lv` | 2,185 |

The three attempts resumed `checkpoint-k9gwyynk` at 11:00.48 on the [JeHor practice map](README.md). The archive includes every completed order after the save as `[step, game tick, action, request, moved, entity]`, the minute observations from 20 onward, machine status counts and hashes of the raw logs. Transfers use the measured quantity moved. The steel comparison uses the first 15 complete two-minute steel production intervals from the separate JeHor item export. Its CSV digest and those intervals are in the archive.

A separate six-lab test, `jr-watch-steel26`, has a from-start replay, `jr-master-steel26-start`. At export the original and restored plans matched, as did the five concatenated logs, including 92,849 decisions through minute 26. That replay used 78 green packs and made 120 steel. Only the digests and final science observation for that check are included. It does not verify any of these twelve-lab plans. All trials used Factorio 2.1.28 for practice against [JeHor’s 2.0.28 reference](https://www.speedrun.com/factorio/runs/y8ovjjwm).
