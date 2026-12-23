# Eastern routes through minute 102

**The combined route used 624 blue science packs by minute 102**, up 80 from the earlier eastern route. [JeHor’s Any% run](https://www.speedrun.com/factorio/runs/y8ovjjwm) used 2,987. Both automated replays started on the same Factorio 2.1.28 practice map. JeHor played 2.0.28 on a different map. The comparison uses game minutes. Neither automated route built a rocket part.

| Cumulative output or activity at minute 102 | Earlier | Combined | Change |
| --- | ---: | ---: | ---: |
| Iron plates | 60,523 | 64,680 | +4,157 |
| Copper plates | 14,298 | 14,122 | −176 |
| Green packs used | 1,640 | 1,715 | +75 |
| Blue packs used | 544 | 624 | +80 |
| Labs working | 0 | 8 | +8 |
| Drills mining | 0 | 0 | 0 |

## When the extra production reached the labs

The combined plan increased coal deliveries to three chests, supplied more plastic and distributed the last science packs across additional labs. Several orders changed together. These two full replays cannot isolate the effect of coal alone.

| Game minute | Earlier blue used | Combined blue used | JeHor blue used |
| ---: | ---: | ---: | ---: |
| 78 | 216 | 216 | 1,694 |
| 86 | 368 | 360 | 1,981 |
| 90 | 432 | 432 | 2,168 |
| 94 | 456 | 456 | 2,472 |
| 96 | 496 | 512 | 2,632 |
| 100 | 544 | 584 | 2,946 |
| 102 | 544 | 624 | 2,987 |

At minute 86 the combined route trailed by eight packs. The routes were level at 90 and 94. By minute 102 the combined route had used 80 more packs. Iron stopped increasing at minute 82 on the combined route, four minutes later than before. Copper stopped at 92. By 102, 92 drills were blocked and 128 of 151 stone furnaces had no fuel.

## Read or check the data

The [earlier CSV](minutes.csv) and [combined CSV](combined-minutes.csv) contain one row per minute. Plates, packs and completed commands are cumulative. Machine counts describe that instant. Blank cells indicate missing observations. The [JeHor archive](../../../runtime/watch/desktop/jehor-scale.json) has one sample every two minutes.

Run `python3 -B runs/replays/east/verify.py` from the repository root. The standard-library checker validates both exports, their checksums, the common starting map digest, the reference values and the sample coverage.

The [earlier receipt](proof.json) records 6,138 completed commands. The [combined receipt](combined-proof.json) records 6,397. Each original-map replay matched five logs from its saved segments, including all 366,449 decisions. A byte-for-byte replay check requires the original game logs. This folder contains their digests and the minute samples.
