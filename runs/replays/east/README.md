# Eastern route · 102 game minutes

**The labs used 544 blue science packs.** [JeHor’s Any% run](https://www.speedrun.com/factorio/runs/y8ovjjwm) used 2,987 by the same game minute. The Eastern replay used Factorio 2.1.28 on the Zaspar practice map. JeHor’s archived run used 2.0.28 on a different map. These samples compare production at the same game clock.

## Where production stopped

| Game minute | Iron plates | Copper plates | Blue made | Blue used | JeHor blue used |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 78 | 60,523 | 12,479 | 288 | 216 | 1,694 |
| 88 | 60,523 | 14,298 | 416 | 400 | 2,057 |
| 96 | 60,523 | 14,298 | 544 | 496 | 2,632 |
| 102 | 60,523 | 14,298 | 544 | 544 | 2,987 |

Iron output stayed flat after minute 78 and copper after 88. From minute 89 onward, each sample showed zero electric drills mining. At minute 102, 92 of 99 drills were waiting for space at their destination and 125 of 151 stone furnaces had no fuel.

The labs kept drawing on earlier production. They used the last 48 blue packs between minutes 96 and 99. Every sample from minute 99 through 102 showed all 21 labs missing science packs.

## Read or check the data

[minutes.csv](minutes.csv) has one row per game minute. Plates, packs and completed commands are cumulative. Machine counts describe that instant. Blank cells mean no observation. The [JeHor archive](../../../runtime/watch/desktop/jehor-scale.json) has one sample every two minutes.

Run `python3 -B runs/replays/east/verify.py` from the repository root. It checks the CSV and archive checksums, all 51 reference samples, sample coverage and production totals. It needs only Python’s standard library.

[proof.json](proof.json) records the original-map replay `east66-chip544-start`. All five logs matched the route assembled from ten saves and its final segment, including 366,449 tick decisions and 6,138 completed commands. Repeating that byte comparison requires the original logs. The portable check uses the exported data only.
