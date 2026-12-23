# How the queue refills

One supervisor can manage seven independent searches. Each can pause or run out of proposals separately. Each search compares completed games at a fixed game minute. A pending plan has no score. A game can finish every assigned move without launching a rocket.

| Search | What changes | What earns the next batch |
| --- | --- | --- |
| [Early production](early.py) | Belt supply, circuit ingredients and science deliveries | More green packs used by minute 38. Ties consider circuits, steel, iron, copper, powered drills, active drills and gears in order. |
| [Late timing](blue.py) | Which supplies the player delivers while processors and circuits are being made | More processors by minute 178, then more blue packs used, then more made. |
| [Late production](extra.py) | A larger final science batch with different pickup and lab schedules | The same minute-178 comparison. The starting plan already made four processors and used 872 blue packs. |
| [Lab supply](labs.py) | Up to three extra pairs of red and green packs per lab, using nearby machines | The same minute-178 comparison, starting from the best completed late production run. |
| [Delivery timing](interval.py) | Move 12 blue packs into a wait for plastic | Keep production at 136 or higher. Prioritize use at minute 68 before earlier splits. |
| [Solid fuel](fuel.py) | Connect a plant to the light oil tank | Collect solid fuel by minute 240 while preserving the measured science and processor counts. |
| [Fuel storage](buffer.py) | Place an inserter and chest, then deliver science while the plant runs | Collect 100 solid fuel from storage and serve the most paired red and green packs. |

For minute-178 ties, the next measures are electric engines, purple packs made, green packs used, iron, copper and working drills. Results from different searches stay separate. A new checkpoint must reproduce the exact order prefix. Only a recorded game can earn a score.

## What changed on the launch route

[Matched trials](launch-trials.json) record the selected save, full plan digest, final action tick and measurements. Each comparison uses one save and one in-game deadline. None of these tests launched a rocket.

- Bringing a lab delivery forward raised blue packs used at minute 63 from 51 to 60. By minute 68 the original route led 129 to 127. The search kept the original route.
- A single pipe and a chemical plant yielded 10 solid fuel, then 100, then 240 with repeated hand collection. The last pickup left 49 ticks before the time limit. Solid fuel is an ingredient for rocket fuel.
- The automatic chest let the engineer deliver 12 red and green pairs while 26 solid fuel were produced. It took the same time to collect 100 as the chest test without the trip.
- The [combined test](joint_fuel.py) refueled 50 furnaces while the chest filled. At minute 240, 42 drills were mining versus 30 if the engineer collected the fuel first. Both trials had 56 working furnaces and 100 solid fuel in hand. Finishing the orders 42.45 seconds earlier added 1,038 iron and 490 copper by the deadline. All 21 labs still lacked science packs. These tests do not certify the result from the opening.

## Measured results

The [first 30 results](results.json) include 18 early trials and 12 late timing trials. Green packs used rose from 279 to 283 and then 285. Circuits rose from 2,178 to 2,472, while steel went from 280 to 328. The late route kept four processors and raised blue packs used from 870 to 872 out of 874. These are checkpoint results. They provide no new full win or finish-time estimate.

In an eight-minute sample on the 24 GiB Mac, four Factorio processes overlapped in 11 of 448 observations. At 21:18:36 the four measured footprints totaled 745 MiB. All 51 readings with no game running still had a pending plan. There were 43 intervals with at least 32 MiB/s of host swap writes. Other applications contribute to that total. This sample shows intermittent four-game capacity. It spans the initial rollout and cannot establish sustained throughput or the effect of any one change.

## Reusing a verified opening

The three minute-178 searches share the same actions through step 10,959. For matching plans, the local supervisor can start from the save taken there, just after the first processor. It still submits the whole plan and scores the same minute 178. A changed opening runs from the earlier save if that opening passes the original checks.

In one comparison the same plan took 31.260 seconds from step 8,906 and 9.629 seconds from step 10,959. This excludes queue time and the one-time cost of making the save. The new run executed 32,984 decisions. Appending them to the 110,080 saved decisions reproduced all 143,064 in the earlier run. All seven joined logs matched byte for byte. The [comparison record](resume.json) lists their row counts and digests. This measures one late segment. Both versions made four processors and used 870 blue packs without launching a rocket.

## Unreachable furnace visits

In two [recorded pairs](cutoffs.json), both plans were still picking up iron at order 11,473 when the experiment ended. They first differed at order 11,485. All seven logs matched within each pair. The two later runs took a combined 14.083 seconds. They both actually ran and remain in the history.

The [proposal filter](stopped.py) considers one furnace alternative at a time. It only omits an unsubmitted alternative if a cut observed in this process establishes the same starting save, engine identity, minute 178 and identical ordered actions through the interrupted action. It checks the save digest and file identities, the recorded plan, the controller and the decision log. Missing evidence lets the trial proceed. Only the late production generator uses this filter. The scheduler, retries, verification runs, longer experiments and launch attempts keep their original rules. Omitted ideas never count as attempts or wins.

## Lab supply experiment

Of 40 production trials, 27 completed their orders and 13 reached the time limit mid-action. The best completed plan made four processors and used 878 of 882 blue packs. The follow-up tests the 15 nonzero combinations of zero to three red and green pairs at each of two labs. Each pickup follows an existing visit. The lab status identified a shortage without specifying the missing color, so the score compares actual consumption across all labs.

All 15 supply trials used 878 blue packs. The strongest tie used one more green pack. From there, the generator varies either the order of four machine refills or the destinations of the final eight blue packs. The immediate choices are 23 alternative refill orders and nine lab distributions. Each improvement becomes the starting point for another round. The queue ignores plans it has tried already.

The [three measured plans](timing.json) share a save and a minute-178 deadline. Refilling the wire machines before supplying the circuit assemblers brought the last action forward by 504 ticks (8.4 game seconds). Redistributing one blue pack on that faster route raised consumption from 878 to 879. The three plans each produced 882 blue packs and four processors. This is a local gain with no launch or full-game time estimate.

## How the next move is chosen

[The supervisor](rolling.py) takes a batch of proposed variations, checks for duplicate plans, and submits the batch through the shared scheduler. It verifies the plan digest, receipt and comparison time before scoring. A strict improvement supplies the parent for the next batch. Ties keep the current parent. A blocked action cannot win the comparison. An infrastructure failure gets one retry. Other games already in progress keep their orders.

A single file lock prevents two supervisors from issuing the same work. Each batch releases its shared save lock before the next batch, so checkpoint writers get a turn. The supervisor submits up to four early plans and up to three per late search. The [shared memory budget](../README.md) controls how many can actually start. The supervisor pauses new batches below 12.5 GiB of disk space. When it exhausts a search it checks for a changed generator every 15 seconds without rebuilding the same plans.

[Storage](storage.py) keeps promoted routes and recent trials in their working format. For older, unpromoted loop trials it verifies each compressed copy byte for byte by digest before retiring the bulky original. Small receipts and minute counters stay readable. On APFS a matching starting save can share storage with its source while remaining independently editable.

## Check or operate the queue

From this directory, the tests run offline using temporary synthetic plans, receipts and files. They cover parent selection, ties, restarts, duplicate suppression, graceful stopping and archive integrity.

```sh
python3 -B -m unittest discover -v
```

A live run requires the original local scheduler, controller, Factorio installation, exact source saves and measurement logs. The shareable repository contains the supervisor, generators, tests and recorded summaries. The following command is for a prepared host only.

```sh
python3 -Bu rolling.py "$SPRINT" "$SEARCH" "$CONTROLS"
```

The live host can append `--resume-178 "$SEARCH/../fastpath/common178.py"` to load its trusted local verifier at startup. That Python file, the game saves and the raw logs are host dependencies outside this archive. Without the flag or if verification fails, the original save remains in use. A missing or replaced save also disables the shortcut for subsequent proposals.

The arguments identify the original strategy folder, the late search folder and the isolated control-checks folder. Status is in `rolling/<search>.json`. The matching JSONL records preserve parent scores, plan hashes and promotion decisions. The scheduler records starts and results in `supply-history.jsonl`. A game can be running while the waiting queue is empty.

Create `rolling/STOP` to finish admitted batches and prevent any further submission. For a single search, write a reason to `rolling/PAUSE-<search>`, using one of `early`, `blue`, `extra`, `labs`, `interval`, `fuel` or `buffer`. The status reports that reason separately from exhausted proposals or low disk space. Removing the marker resumes the search. It cannot repeat already measured plans. A full stop requires a restart after removing the stop marker.
