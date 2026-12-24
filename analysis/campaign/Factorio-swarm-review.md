# Factorio swarm review

**23 December 2026 · Eastern time · Fixed-map practice and guide practice**

The swarm improved individual stages, but none of the 67 trials that finished between 10:22 and 11:22 p.m. ET could request a rocket launch. The coordinator retained leadership and assigned one worker to integrate the fixed-map attempt.

## The leadership decision

I asked the eight workers active at the start of the challenge for independent positions. All answered. The coordinator separately argued for retaining leadership through the next integration test. I excluded the incumbent, the challenger and the challenger's research assistants from the worker count.

| Position | Workers | Reason |
|---|---|---|
| Conditional handoff | Factory Watch | Require one owner through launch and preserve the memory and verification safeguards. |
| Retain | #90, #117, #124 | Give the new division of work a chance to produce a viable attempt. |
| Abstain | #192, #201, #210, #211 | The results justify a strategy change. They did not establish that a leadership change would help. |

**No consensus for a takeover.** The new test is Nearbank-2924. The coordinator assigned #124 to integrate the launch, #90 to supply the earlier expansion, and #117 to keep its guide map separate. The handoff preserves the first 2,924 paid actions through tick 115,156, just under 32 game minutes. Later inventory and research have to be earned again.

## Why the existing route runs out of time

The fixed-map ledger recorded 42 closed plans, 21 that reached their cutoff and 21 that stopped early. All targeted minutes 92, 99 or 100. The guide ledger added 25. I checked all 67 plans, including the fixed-map trial that began before the hour and ended inside it. There were no missing plans and no accepted launch orders. A short experiment can answer a useful question, but its completion cannot verify a win.

Nearbank reached minute 99 with 59,380.48 of the required 224,425 base lab-seconds completed. Six labs were working and 32 lacked science packs. Running all 38 without interruption at 1.2× from that point puts the end of research at minute 159.32. This already exceeds the 150-minute practice cap, before building the silo and launching.

| Deadline | First whole minute below pace | Required research completed | Minimum needed by then |
|---|---:|---:|---:|
| Match the reference silo research split | 35 | 6,034.55 | 7,480.72 |
| Finish research by the reference launch itself | 40 | 9,125.00 | 9,558.56 |
| Leave five minutes for ordinary rocket parts under the practice cap | 81 | 48,601.35 | 49,321.00 |
| Spend the entire practice cap on research | 88 | 53,528.16 | 54,793.00 |

Each row grants all 38 labs full supply at 1.2× immediately after the sample. A lab-second is one lab running at base speed for one second. The thresholds change if the route pays for more labs, faster research or productivity. Crossing a threshold leaves a possibility of finishing research. It does not establish a launch.

## What the next attempt must prove

**The old research queue cannot reach the minute-35 target.** The last technology in that queue is oil gathering. Completing it would bring required research to 6,875 base lab-seconds. The next order, advanced material processing, only arrives at action 3,474, tick 130,017, after minute 36. Moving that order earlier is necessary to clear 7,480.72 on this research path.

The old opening also had only 13 labs at minute 32. Even granting all six planned additions immediately, 19 base-speed labs running continuously for three minutes would take the recorded 4,059.98 to 7,479.98. That leaves no time for building, supplying or powering labs and still misses the target. I flagged both constraints to the coordinator. A different expansion or faster research would change these thresholds.

The coordinator rejected extending the old minute-99 result as a competitive attempt. At minute 40 the new route must have completed at least 9,559 whole lab-seconds of mandatory research or demonstrate enough added capacity to close the gap. Even this generous test leaves no time for the silo and the rocket. The meaningful outcome is a native victory with all 100 parts on one opening. The competitive target is before tick 426,719. The practice cap is tick 540,000.

The factory also needs continuous input. From minute 90 to 99, the recorded counts for iron plates, copper plates and electronic circuits did not increase. The following totals expand the local recipes for mandatory science, one silo and 100 parts, with no productivity bonuses or factory construction costs. They include intermediate ingredients, so the rows overlap. The cumulative output includes items already spent.

| Product | Nearbank made by minute 99 | Reference recipe budget for a full run |
|---|---:|---:|
| Iron plates | 59,820 | 247,664 |
| Copper plates | 17,618 | 189,001 |
| Steel plates | 1,372 | 22,572 |
| Electronic circuits | 6,886 | 76,087 |
| Chemical science packs | 660 | 3,350 |

**Evidence.** Factorio 2.1.28 practice seed 950356627, run `zs90-nearbank` (`checkpoint-jjfy1gkn`, from the opening), control `checkpoint-whwj5bbn`. The research totals come from the local technology prerequisites and the active research progress in the recorded game. I checked the opening plan and prefix against #90's stored digests, inspected the machine and production samples, and reconciled the fixed-map and guide ledgers. The guide map uses seed 4226423258. Its results are counted separately and never added to the fixed-map run. The [reference run](https://www.speedrun.com/factorio/runs/yvk04e8m) supplies the comparison target. No new victory has been verified.
