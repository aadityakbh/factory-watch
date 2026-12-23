# Practice launch audit

**One uninterrupted practice run reached victory.** Its controller started at step 0 on map tick 751. The rocket triggered victory at map tick 18,295,630 (84 h 42 min 7.17 s on the map clock). The final route receipt and production log both confirmed one launch 88 ticks later.

| Starting point | Victory events | Later counter at 1 | Final launch action complete |
| --- | ---: | ---: | ---: |
| Initial practice save | 1 | 1 | 1 |
| Restored checkpoint | 28 | 24 | 23 |
| Total | 29 | 25 | 24 |

Each [CSV row](launches.csv) represents one recorded execution, including repeats. The controller writes an ascent event on the game’s rocket-launch callback. All 29 events report a finished game for player 1. The force counter still read zero at that instant. Four checkpoint routes ended on a wait before a positive counter appeared. Another ended blocked despite a positive later counter. A completed launch requires the final action, matching silo and launch ticks, 100 rocket parts and a subsequent counter of one.

## Checks

The continuous run was `checkpoint-j71f3l8j`. Its initial save matched the known practice file by SHA-256. We checked every decision tick from 0 through 18,294,967 and every completed action from 0 through 115,464 for gaps. Rehashing the decision log reproduced the stored digest. The other continuous status record, `checkpoint-156z1rhb`, stopped at step 63,732 with zero launches.

All 28 shorter runs loaded the same save as `checkpoint-rxt47gek` at tick 18,268,780. Their first decisions followed one tick later at step 115,251. In two cases the metadata file was absent. The save digest and first step still identify the checkpoint independently.

The CSV uses map ticks (60 per game second) and zero-based steps. On this map, decision tick 0 corresponds to map tick 751. The first route receipt can come later than the first decision. A run ID beginning with `checkpoint-` alone tells you nothing about its start.

## Coverage

On 22 December 2026, from 19:24:12 to 19:24:52 UTC−05:00, we scanned 6,493 experiment folders across the ten monitored roots. We checked ascent events, first and last readable route records (6,449 logs), final readable production records (5,301 logs) and both continuous status files. The only additional final launch action lacked a victory event, ended on a wait and showed zero launches. It began at the same late checkpoint.

No other continuous victory appeared in the available evidence. The scan covered a changing local archive. Missing or incomplete logs and runs outside these roots remain unverified. The CSV summarizes checks on the original files. It cannot reproduce the game or independently verify the omitted raw logs.
