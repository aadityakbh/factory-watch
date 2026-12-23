# A copper trip during an inserter wait

**The engineer spent 90 coal and collected 464 copper plates without delaying the remaining 21 orders.** At minute 34, copper production was up 194 plates. Green science use stayed at 466. This is a measured supply improvement on JeHor’s practice map. It gives no evidence of a faster launch.

## What carried over

All four plans kept the exact first 2,068 orders from `jr-link8-start`. Watch and Player also used the same 20 copper orders at different points in their routes. Each sent nine coal to each of ten burner drills and collected plates from ten furnaces. The 13 electric drills are a separate count. Twelve were mining at minute 34 in each trial.

| Trial | Last order tick | Copper made | Copper held | Coal held | Steel made | Green used |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Player · `jr-renew34-gears` | 120,800 | 2,702 | 100 | 205 | 100 | 466 |
| Player · `jr-renew34-metals` | 120,800 | 2,896 | 564 | 115 | 100 | 466 |
| Watch · `jr-watch-west34` | 122,382 | 2,936 | 482 | 643 | 130 | 468 |
| Watch · `jr-watch-hot34` | 120,743 | 2,846 | 482 | 643 | 140 | 468 |

Held items come from the final action receipt. Production and consumption are cumulative readings at tick 122,400, the 34-minute cutoff. All four factories made 8,614 iron plates. The first extension orders arrived before minute 32, so the shared action prefix is a more precise boundary than the minute-32 reading.

## Why it worked

**Player isolated the trip.** Removing orders 2,114–2,133 from the metals route and renumbering the rest reproduces the gears plan. Both engineers needed four inserters. The control encountered the empty supply at tick 117,050. The metals route finished the copper pickup at 118,142 and still had to wait. Both completed that delivery at 118,793. Every remaining order finished at the same tick in both tests.

**Most of the pickup was existing stock.** The factory had made 2,702 copper plates by minute 32 and 2,746 by minute 33. The engineer collected all 464 between those readings, so at least 420 were already available somewhere in the factory by minute 32. Counting the pickup as 464 additional plates produced would overstate the benefit.

**Watch tested a tradeoff.** West ran the same copper orders first, starting at order 2,091. Hot ran them after supplying steel, beginning at 2,165. West made 90 more copper and 10 less steel. It also supplied 15 iron plates per steel furnace against Hot’s 20. The two tests changed both timing and quantity. They cannot isolate the effect of timing. The logs establish identical orders across plans without establishing who originated them.

## Earlier power shortages

**All five electric drills reported low power at minutes 20 and 21.** The minute readings still counted five powered drills because each had some energy. None was mining. By minute 22, four were mining. The 13-drill reading at minute 34 describes the later factory.

The uninterrupted metals replay, the original opening and the shared save recorded the same **100 one-second samples** with at least one low-power or unpowered drill. The final warning came at 21:22, before the save at 21:58.42. These samples belong to the common opening, so they cannot explain the differences between the copper routes.

| Game time, inclusive | First and last game ticks | Samples | Drills flagged per sample |
| --- | ---: | ---: | ---: |
| 13:33–13:34 | 48,780–48,840 | 2 | 5 |
| 19:12 | 69,120 | 1 | 5 |
| 19:13–19:15 | 69,180–69,300 | 3 | 4 |
| 19:16–20:11 | 69,360–72,660 | 56 | 5 |
| 20:34 | 74,040 | 1 | 5 |
| 20:36 | 74,160 | 1 | 5 |
| 20:47–21:22 | 74,820–76,920 | 36 | 5 |

The [portable data](evidence.json.gz) includes minute-level power and mining counts. The table summarizes the separate local `power-gap.txt` readings. Their SHA-256 was `464deb3c10cc20bc72d79f63d699a85edb7482cef99bb219b91c1b1afa543866` in all three logs. To reproduce the byte sequence, expand each row in steps of 60 ticks and write each tick and drill count as two decimal integers separated by one space, followed by a line feed. The readings count sampled conditions. They do not establish 100 distinct outages or an exact time loss.

## Recheck offline

Run `python3 -B runs/replays/jehor/handoff/verify.py` from the repository root with Python 3.10 or newer. The [checker](verify.py) needs only the [compressed observations and plans](evidence.json.gz). It reconstructs plan hashes, compares requests and actual amounts moved, checks action clocks and rebuilds the production and science logs against the uninterrupted metals replay.

| Evidence | Local ID |
| --- | --- |
| Original opening · `jr-link8-start` | `checkpoint-2d5ipf_p` |
| Shared save at tick 79,105, after zero-based order 1,344 | `checkpoint-ncxakpgz` |
| Gears and metals tests | `checkpoint-qn7_6tvl`, `checkpoint-63b_e3ry` |
| West and hot tests | `checkpoint-30ly17m8`, `checkpoint-p1938ncc` |
| Uninterrupted metals replay · `jr-renew34-metals-start` | `checkpoint-31xtc4e8` |

During export, the opening and metals replays each matched five original logs against the saved prefix plus resumed section. The metals replay covered 2,155 orders and 121,649 decisions, including 43,294 after the save. Its last order also finished at tick 120,800. The portable evidence includes hashes and selected events for the larger logs. Repeating the full byte comparison requires those local files. Gears, West and Hot remain checkpoint tests here. These Factorio 2.1.28 practice results carry no eligibility claim.
