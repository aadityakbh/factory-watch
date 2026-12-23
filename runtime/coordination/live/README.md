# Live practice and the finish clock

Two controlled games can share the next move when they start from the same save and reach the same state. The receiver has a prechecked list of possible orders. It can activate a matching order after the scout succeeds. It cannot take free-form instructions or adopt an unrelated strategy.

[Late-game comparison](late-game.md) tracks the follow-ups at minute 178. [Measured outcomes](copper-results.json) include the transfer timing for each receiver.

## Verify a handoff

Run these commands here with Python 3.10 or later. They need no game, model, or network.

```sh
python3 -B receipts.py
python3 -B -m unittest discover -v
python3 -B endings.py ../../..
```

[The compact receipts](receipts.json) include both clocks, the broker events, the receiver's own log, action outcomes and hashes of the common history. The checker compares them and reports whether both games were running during every handoff. A buffered delivery can pass the action checks without qualifying as live. The hashes summarize the original logs. The checkout does not contain the underlying saves or all tick records. Tests requiring them skip when absent.

| Experiment | Measured outcome | Decision |
| --- | --- | --- |
| Copper and iron | Both engines ran together for 15.876 seconds. The receiver executed 21 shared actions, then 38 fuel deliveries. The first 4,496 tick decisions matched. | Compare the cheaper route again after the furnaces run out. |
| Seven versus eight coal | Both made 2,675 copper at minute 30. By minute 42 the seven-coal plan made 2,748 against 2,766. Six furnaces each stopped three plates short. | Keep eight for the longer route. |
| Resupply after minute 138 | Six attempts asked for at least 75 plates from a furnace holding 22. The adjacent chest supplied 95. That branch then ran short of coal. | Diagnose the next supply stop. |
| Steam supply | Three receivers executed the same two pickups and five deliveries each. One exchange was live. Two used buffered results. All three later ran short of coal. | The shared move worked. The route needs a different coal budget. |
| Last rocket part | The 6/8/6 circuit allocation launched from the same 99-part save as 8/6/6. Both launched on tick 18,295,650. The fastest prior ending launched 3,343 ticks earlier. | Keep the faster ending as the comparison. This was a practice continuation. |

[Trial analysis](evidence.json) records the initial hypotheses and the matched controls. [Later outcomes](outcomes.json) and the [ending receipt](final-part-result.json) record the follow-ups. A separate run from the original map matched five logs at 178 minutes. It used 830 blue packs, made no processors or rocket parts, and contained no launch order. That result establishes what the route can do at this clock.

## What the timer permits

The local Zaspar reference is tick 426,719 at 60 ticks per second. The extra hour ends at **tick 642,719 inclusive**, displayed as **2:58:32**. The reference remains the target. A finish in the extra hour is a practice finish.

When a sprint batch requests 118 through 178 minutes and includes a plan ending in an accepted rocket launch order, the queue reserves the minute-179 sample for the batch. An eligible plan submitted for 179 minutes gets the same guard. The final 28 seconds are for observation and bookkeeping only on those plans. No new movement, pickup, or launch order is allowed after the deadline. A native victory on time can still count when Factorio confirms the launch later. Short drills, batches without a launch order, and explicitly longer studies keep their own clocks.

[The finish check](finish_window.py) requires the order, the matching player and silo, native victory at ascent, 100 parts and one confirmed launch. An order alone is insufficient. A stopped action, a test ending at its scheduled time and a confirmed victory are different outcomes. Boundary tests include an 88-tick counter delay and reject a victory one tick late. No current sprint has reached that victory boundary in-game.

## How actions move between games

1. [The broker](relay.py) checks the common plan, saved game digest, step and tick. It binds one short-lived socket on loopback. Each engine gets a different session token.
2. [The receiver](exchange.lua) checks the previous receipt, including the clock, position, inventory and empty crafting queue. It must be standing still. A missing, late or inconsistent offer stops the handoff. Each accepted action still goes through the normal game controller.
3. A full immediate round of coal deliveries must fit in inventory before the follow-up starts. Only recorded transfers count. The receiver can still fail later.
4. [The idea selector](ideas.py) takes measured outcomes from the same minute. [The second experiment](scale.py) checks the selected plan against the tested orders before using it. This is a rule-based experiment loop. It does not update model weights.
5. [The analysis](feedback.py) checks source runs and the [Watch notes](watch_notes.py) expose verified findings in the local review. The linked runs are excluded from automatic promotion into the normal search. Their result needs an independent replay from the opening before adoption.

## Running the original experiments

The [queue integration](queue.patch) targets the matching private practice runner. It depends on the original controller, licensed Factorio 2.1.28 client, local archives and saved games. It is separate from the public-facing practice adapter. A clean checkout can verify the recorded transfers. It cannot launch these exact games by itself.

With the original inputs available, use the scripts from this folder. The arguments specify the patched runner, source data, and isolated practice directory. Each batch honors the existing queue and memory limits.

```sh
python3 -B copper.py "$SPRINT" "$COMBINE" "$CONTROL_RUNS"
python3 -B scale.py "$SPRINT" "$COMBINE" "$CONTROL_RUNS" "$FIRST_REPORT"
python3 -B late.py "$SPRINT" "$RESEARCH_RUNS" "$CONTROL_RUNS"
python3 -B extend.py "$SPRINT" "$RESEARCH_RUNS" "$CONTROL_RUNS"
python3 -B fuel.py "$SPRINT" "$RESEARCH_RUNS" "$CONTROL_RUNS" "$RESUPPLY_RESULTS"
python3 -B restart_copper.py "$SPRINT" "$RESEARCH_RUNS" "$CONTROL_RUNS"
```

Use the first run's `report.json` as `FIRST_REPORT` and the resupply batch's `runs.json` as `RESUPPLY_RESULTS`. [The isolated ending comparison](final_part.py) checks the original 26 ending trials by default. It requires the raw packets. Add `--run` to play one new ending under the normal admission checks.

```sh
python3 -B final_part.py "$SPRINT" ../../.. "$ENDING_OUTPUT"
python3 -B receipts.py --export "$CONTROL_RUNS"
python3 -B feedback.py "$CONTROL_RUNS" ../../..
```

The last two commands read the named historical attempts from the original workspace. New experiments receive new IDs. Never add checkpoint launches to the number of games won from the opening.

## Shorter restart for late copper tests

The original copper comparison resumed at 2:18:15. Future runs of `restart_copper.py` use the verified save at 2:56:51, after step 10,900. The runner checks the save, the final receipt and all 138,951 intervening decisions against the full replay. On restore, each player makes the first pickup locally to establish the current state. The scout can then share the next three.

The [repeat](resume-receipt.json) used buffered results. The scout and seven-coal branch took 1.57 and 1.51 seconds of execution respectively, excluding queue time. Both reproduced the earlier route suffix, tick decisions and final measurements exactly. Timing depends on system load.
