# How many trials helped?

**Pair independent trials when ready. Keep the maps visible.** Pairs delivered 1.53× the simulated time per real second of solo runs. Six JeHor games overlapped for about 1.6 seconds. That brief peak leaves sustained capacity unknown.

## Throughput

December 23, 2026, 14:14–14:30 EST (UTC−05:00). Of 106 JeHor starts, 74 reached their target minute, 29 stopped early and three were still running. Reaching a cutoff counts as a pass, separate from winning.

**Successful 20-minute trials from one save** delivered 210.4 simulated seconds per real second across five pairs versus 138.0 across seven solo runs. Removing the fastest and slowest episode in each group gave 1.47×. Median time to an individual result rose from 3.39 to 5.14 seconds.

Including cuts and 24-minute targets changes the comparison. An episode combines overlapping trial runtimes and counts each busy second once. Peak concurrency may be brief.

| Peak games | Episodes | Passes at 20 / 24 min | Cuts | Busy seconds | Simulated seconds per real second |
|---:|---:|---:|---:|---:|---:|
| 1 | 18 | 7 / 2 | 9 | 61.61 | 86.6 |
| 2 | 6 | 11 / 0 | 1 | 31.79 | 186.7 |
| 3 | 1 | 3 / 1 | 1 | 29.23 | 82.0 |
| 4 | 2 | 6 / 1 | 2 | 50.88 | 78.9 |

Each pass contributes (endpoint tick − 39,629) / 60 seconds beyond the save. Cuts contribute zero. Of 56 matching trials, eight overlapped other workloads and four lacked confirmed overlap. The table excludes both groups.

**These are correlations.** Routes, pass rates and host load varied. Only three comparable episodes reached three or four games. Before adding workers, check coal transfers and red science stocks. Together they accounted for 11 of 17 cuts.

## Concurrency and memory

| Exact game count | Host, first 8 min | Host, last 8 min | JeHor only, full 16 min | Peak combined game footprint |
|---:|---:|---:|---:|---:|
| 3 | 103.1 s | 25.8 s | 25.8 s | 537.7 MiB |
| 4 | 38.3 s | 17.5 s | 17.5 s | 712.8 MiB |
| 5 | 0.8 s | 15.6 s | 15.6 s | 797.1 MiB |
| 6 | 0.0 s | 1.6 s | 1.6 s | 947.5 MiB |

Samples at 14:29:20.843 and 14:29:21.617 matched the same six JeHor processes. Counts include startup and shutdown. Median physical footprint per sampled game was 159.5 MiB. The native Watch process peaked at 170.7 MiB excluding children.

System swap writes totaled **442.48 MiB before 14:22 and zero afterward**. Every increase occurred between 14:20:29.547 and 14:20:31.847 with zero sampled games. System counters cannot identify the cause.

### Follow-up during active JeHor trials

On December 23, 2026, from 15:00:40.469233 to 15:02:45.380147 EST, **at least three JeHor processes overlapped for 82.240 of 124.911 seconds (65.84%)**. Exactly three ran for 72.258 seconds, four for 7.427 and five for 2.556. Peak combined physical footprint was 798.9 MiB. The system recorded zero swap writes.

The [152 native samples](active.csv) include only processes matched to [20 JeHor starts](active_starts.csv) by anonymous ID and time. Five were already running. This separate check holds each count until the next reading, skipping gaps over 1.5 seconds. The total uses unrounded intervals. Process overlap includes startup and shutdown. Without endpoint results it cannot show how much useful work finished.

## Map costs in headless WebKit

| Experiment | Visible | Hidden | Visible minus hidden |
|---|---:|---:|---:|
| Four fresh browser pairs | 390.2 MiB | 319.2 MiB | 70.9 MiB |
| Two sessions switching modes | 437.1 MiB | 423.1 MiB | 14.0 MiB |

The four fresh pairs saved 71.9, 69.0, 72.9 and 58.8 MiB. Switching in place gave mixed results. With V for visible and H for hidden, VHVH gave −13.7 MiB and HVHV gave +65.3 MiB. **Native desktop savings remain unmeasured.**

The browser replayed six 350 × 175 maps at 1440 × 900 and 2× pixel density. Hidden periods skipped drawing and cleared existing buffers. Each cell uses the median of four period medians, calculated from polls 4–10. Differences use unrounded values.

## Recompute offline

From this folder with Python 3.10 or newer and only the standard library, run

```sh
python3 -B measure.py
python3 -B overlap.py
python3 -B -m unittest -q
```

- [Host samples](host.csv) use microseconds from 14:14 EST. Overlapping logs split at 14:22. Each half includes one extra observation on each side to bound cumulative swapouts. Durations use the nearest observation, skipping gaps over 1.5 seconds (4.68 seconds missing).
- [Trial records](trials.csv) pair starts and outcomes by experiment. Anonymous engine labels link physical footprints to trials. Only matching passes retain endpoint and last-action ticks. Partial runs count toward concurrency only.
- [WebKit readings](webkit.csv) combine browser, page, network and GPU footprints. The tests check data hashes and arithmetic without launching games or browsers.
