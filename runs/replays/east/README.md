# Eastern routes through minute 102

**The best of these three runs used 640 blue science packs and built no rocket parts.** At the same game minute [JeHor’s Any% run](https://www.speedrun.com/factorio/runs/y8ovjjwm) had used 2,987 packs and built 91 parts. The best route still needed 2,347 more packs to match that research volume.

All three replays began on the same Factorio 2.1.28 practice map. JeHor played 2.0.28 on a different map. Separate practice games using JeHor’s starting map are outside this comparison. The figures below use game time. They establish neither record eligibility nor a projected launch time.

| At minute 102 | Earlier | Combined | Sustained mining |
| --- | ---: | ---: | ---: |
| Rocket parts built | 0 | 0 | 0 |
| Blue packs used | 544 | 624 | 640 |
| Green packs used | 1,640 | 1,715 | 1,733 |
| Iron plates made | 60,523 | 64,680 | 81,883 |
| Copper plates made | 14,298 | 14,122 | 14,122 |
| Labs working | 0 | 8 | 8 |
| Drills mining | 0 | 0 | 32 |

## What changed

The combined plan supplied three coal chests, increased plastic production and distributed science to more labs. The third plan retained its first 4,762 orders, added a turret at the western coal field and sent more coal and science to the factory. Several changes ran together, so these replays cannot isolate the effect of the turret or fuel alone.

**Iron recovered before research did.** By minute 94, the third factory had made 72,684 iron plates. The combined factory had stopped at 64,680. Both had used 456 blue packs. The third factory pulled ahead in science by minute 100 and finished the test with 17,203 more iron plates and 16 more packs used. Copper output stopped increasing at minute 92 in both. At 102, 101 of the third factory’s 151 stone furnaces had no fuel and 73 of 113 drills were blocked.

| Game minute | Earlier blue used | Combined blue used | Sustained mining blue used | JeHor blue used |
| ---: | ---: | ---: | ---: | ---: |
| 78 | 216 | 216 | 216 | 1,694 |
| 86 | 368 | 360 | 360 | 1,981 |
| 90 | 432 | 432 | 432 | 2,168 |
| 94 | 456 | 456 | 456 | 2,472 |
| 96 | 496 | 512 | 512 | 2,632 |
| 100 | 544 | 584 | 600 | 2,946 |
| 102 | 544 | 624 | 640 | 2,987 |

## Check the evidence

Run `python3 -B runs/replays/east/verify.py` from the repository root. The standard-library checker validates the CSV files and their checksums, the common starting map digest, distinct plans, reference values, sample coverage and supplemental item counts.

| Replay | Commands | Minute samples | Replay receipt | Supplemental observations |
| --- | ---: | --- | --- | --- |
| Earlier · `east66-chip544-start` | 6,138 | [CSV](minutes.csv) | [JSON](proof.json) | [Items](progress-items.jsonl) |
| Combined · `east56-fuel624-start` | 6,397 | [CSV](combined-minutes.csv) | [JSON](combined-proof.json) | [Items](combined-progress-items.jsonl) |
| Sustained mining · `grid66-deep-start` | 6,463 | [CSV](sustained-minutes.csv) | [JSON](sustained-proof.json) | [Items](sustained-progress-items.jsonl) |

Plate, pack, command and rocket part counts are cumulative. Machine counts describe that instant. Blank cells mark missing observations. The [JeHor archive](../../../runtime/watch/desktop/jehor-scale.json) records complete two-minute intervals.

Each uninterrupted replay matched five logs from the corresponding saved segments, including all 366,449 decisions. The portable receipts include the digests. Repeating the byte comparison requires the original game logs. The supplemental item files record rocket parts at minutes 60–102 from each uninterrupted replay. They are separate from the five matched logs. The checker compares their blue science counts with the matched science samples wherever both exist.
