# How close is the practice route to Zaspar?

This is a historical record of separate checkpoint experiments. The compact snapshot includes measurements and manifests. The [replay guide](../../README.md) lists the optional raw archives. The [lab archive](../../packets/Lab%20replay%20logs.zip) is included in the compact checkout. The practice launcher uses a different controller.

## What carried over between runs?

**The agents reuse saved game states and exact game orders.** The controller also saves the outcome of each order and one decision per game tick. An agent can see where a delivery failed, change the plan and load the same save to test it. The chats choose which changes to combine. These experiments do not update a shared neural network.

The new plan keeps the first 3,196 orders of the combined route below. At 41:07.58 the team branched from the same save and tested changes to the factory. A fifth boiler and four labs raised capacity. The first supply plan still stalled at 99.36% of Advanced Oil Processing. All 15 labs lacked at least one science pack. Redirecting existing supplies let the factory finish that research by minute 69.

| Changes tested on the same map | Blue made at 72 min | Blue used | Green used | Research in progress at 72 min |
| --- | ---: | ---: | ---: | --- |
| Extra labs and power, limited deliveries | 80 | 76 | 992 | Advanced Oil 99% |
| Deliver supplies to idle labs | 80 | 76 | 1,057 | Advanced Material Processing 88% |
| Use the remaining 20 engines for blue packs | 100 | 76 | 1,049 | Advanced Material Processing 77% |
| Split engine pickups and queue research earlier | 100 | 76 | 1,060 | Advanced Material Processing 90% |
| Refill components while the first blue batch runs | 100 | 87 | 1,080 | Lubricant 18% |
| Refill circuit machines again and store less iron | 100 | 84 | 1,080 | Lubricant 13% |
| **Serve four labs before the furnace trip** | **100** | **90** | **1,082** | **Lubricant 22%** |

The third test made more blue packs and finished less research than the second. That is why the team checks the next technology, power, resource output and lab activity before keeping a route. These trials compare bundles of changes on a known map. The rows are not isolated estimates of each change’s effect.

**The other team's 11-lab route remains useful.** By minute 72 it had used 86 blue packs and reached 11% of Lubricant. It produced 3,050 circuits and 46,149 iron plates, ahead of the 15-lab route’s 2,392 and 45,293. Both had 48 drills mining at that sample. Advanced Oil was complete by 68 minutes on the 11-lab route and by 69 minutes on the 15-lab route. The earlier milestone alone would have picked a different plan.

**The gap to a launch is still large.** Zaspar had made 924 blue packs by minute 72. The 15-lab route had made 100 and had six labs working at that instant. The remaining required technologies amount to about 198,476 seconds of work for one unboosted lab. With 2,792 game seconds left to Zaspar’s victory, that would require at least 72 continuously supplied labs at base speed, or 80 with five minutes reserved for launch. Those counts assume perfect delivery and no speed bonuses. They are capacity estimates, not a prediction.

[Comparison by minute](labs/furnaces.csv) · [Route hashes and results](labs/study.json) · [Fresh replay verification](labs/manifest.json)

The selected plan ran from the original save through minute 72. All 4,854 orders finished. All five logs, including 258,449 tick decisions, matched the checkpoint sequence byte for byte. The controller used Factorio 2.1.28 on the migrated practice map. The human reference used 2.0.77. This test ended before a rocket launch. From this folder run `python3 -B "../../packets/Lab replay logs.zip"` to verify its contents offline.

## What did one run learn from another?

**A combined route kept 3,248 orders from one run and reused two blocks from another.** The agents selected the strategies. The code preserved the opening, added 56 orders to automate iron collection and 38 to collect copper, then checked the resulting route in Factorio. The [matching order ranges](combined/lineage.json) show exactly which steps carried over.

| At game minute 72 | Iron made | Copper made | Drills mining | Blue packs made | Blue packs used | First sample with Advanced Oil |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Research route · scale12-clear72 | 39,118 | 11,367 | 36 | 80 | 76 | 71 min |
| Furnace route · iron41-cu19 | 42,016 | 9,703 | 54 | 80 | 77 | 72 min |
| **Combined · bridge41-pairs** | **45,132** | **12,424** | **56** | **80** | **78** | **71 min** |
| Zaspar reference | 175,250 | 59,381 | — | 924 | 453 | — |

The combined route still trailed the research route at minute 70. Advanced Oil Processing was 97.08% complete versus 99.50%. Both finished by the minute 71 sample. The combined route queued the next technologies and reached 19.81% of Advanced Material Processing by minute 72. Blue production stayed flat across all three plans. More metal alone did little to close the research gap.

Five variants used the same 41-minute save. The first logged 45 one-second samples with power warnings. Two others filled the engineer’s inventory during iron or copper pickup. Moving fuel deliveries and storing more iron before collection eliminated those warnings and freed space. The last variant changed lab deliveries and queued the next research. One of the five met the full comparison criteria and went through verification from the start.

That uninterrupted replay matched the checkpoint trial across all five logs, including 258,449 tick decisions and 4,530 completed orders. It ran 72 minutes of game time in 43.93 seconds of computer time. The test ended at the cutoff without a launch. It used the 2.1.28 controller on a known practice map. Zaspar’s reference used 2.0.77. See the [measurements](combined/furnaces.csv), [replay manifest](combined/manifest.json) and [automatic search checks](learning.json).

The separate `Combined replay logs.zip` includes the raw order plan, five logs, comparison table and a Python checker. To check the packet offline, extract it and run `python3 -B check_furnaces.py` inside the extracted folder. The check verifies the combined run’s internal consistency. A new game requires the engine, save and controller.

## Earlier furnace test at 72 game minutes

The new route completed Advanced Oil Processing between minutes 71 and 72. It still needs much more blue science to approach Zaspar’s pace. The test ended at 72 minutes with no launch.

| Game at 72 minutes | Iron made | Copper made | Drills mining | Blue made | Blue used |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Previous route](furnace-control.json) | 35,742 | 8,991 | 37 | 80 | 76 |
| [New furnace route](furnace-proof.json) | 42,016 | 9,703 | 54 | 80 | 77 |
| Zaspar on Factorio 2.0.77 | 175,250 | 59,381 | — | 924 | 453 |

The bot used Factorio 2.1.28 with the controller mod on a known practice map. The previous and new routes were both replayed from the same start. They used 66 electric drills. The table counts the ones actively mining at the sample. Blue use is the game’s consumption counter. Research completion is recorded separately.

The engineer added output chests and burner inserters to 14 iron furnaces, supplied boilers earlier and cleared 19 copper furnaces. The number of stone furnaces stopped by full output fell from 21 to two at minute 72. A separate test of the same 44 furnace visits in a different order reduced the trip from 91.43 to 59.13 seconds. Waiting for circuits then absorbed most of the time saved. The engineer started seven blue science assemblers with three circuits each and collected the remaining circuits during their first cycle. These changes were tested together in the final route. The overall result cannot be attributed to one change alone.

At minute 70 the previous route still led 70 to 68 on blue packs used. By minute 72 the new route had used one more. Both made only 80. The [measurements by game minute](furnaces.csv) separate that constraint from higher metal production. Empty cells indicate missing counters. The power interruption column counts one-second samples after the 41:01.82 checkpoint in which a drill had a power warning.

The new replay completed 4,425 orders. All five logs matched the joined checkpoint history byte for byte, including 258,449 consecutive tick decisions after the opening sequence. The 40.83 seconds spent executing this test on the computer have no leaderboard significance. Run `python3 -B check_furnaces.py "/path/to/Furnace replay logs.zip"` here to check the raw logs, order sequence and measurements against the manifest. The packet omits proprietary game files. The checker does not run the game.

## What carries over from one run to the next?

The [learning trace](learning.json) records three ways the team reused results on Zaspar’s map.

* **Reusing moves.** A trial kept the first 4,396 planned moves from the lab route and added 80. The next trial kept all 4,476 and added 222. Each started from the same save at 1:15:17.55. Actions before the save were already part of the factory.
* **Skipping a known failure.** One plan tried to deliver two coal with only one left. Another plan had the same save, controller, time limit and first 1,198 moves. The scheduler skipped it before starting Factorio.
* **Choosing the next tests.** In one two-round search, a replay of the selection algorithm with the first six scores reproduced all six second-round choices. With the same seed and those scores withheld, two plans changed. Both comparisons excluded previously tried plans. This checks the effect on selection. There was no additional game or measured reduction in launch time from this check.

The chats still decide which ideas to move between experiments. Each tree search starts fresh. The engine scores here reward intermediate results such as green science use and iron output. No shared model is being trained across maps.

At minute 90, three trials each made 136 blue science packs. The original used 121 and had zero drills mining. Both resupply variants used 128 and had 19 drills mining. Zaspar had made 2,126 blue packs by then. These are checkpoint results on a known map. The bot used Factorio 2.1.28 and the reference used 2.0.77.

## Earlier Advanced Oil milestones

**The bot unlocked Advanced Oil Processing between 73 and 74 game minutes.** Zaspar finished that research at 1:02:13.27 (tick 223,996), so the gap at this milestone was roughly **10:47 to 11:47**. Both new practice replays ended before a rocket launch. The separate [full launch](../README.md) took 84:42:07 in game.

## Two routes replayed from the start

The bot started engine production earlier and supplied the plastic plant in two deliveries. This let it keep producing advanced circuits while the first batch of blue science packs was in use. At minute 70 the revised route trailed by three packs used. Four minutes later it led by 30. Cutting the trial at 70 would have discarded the earlier unlock.

| Route | Blue packs used by 68 min | By 70 min | By 74 min | First sample with Advanced Oil | Replay length |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Original delivery](first-flow-proof.json) | 15 | 38 | 46 | 77 min | 82 min |
| [Revised delivery](flow-proof.json) | 9 | 35 | 76 | 74 min | 77 min |

Each route completed 4,205 orders from the same practice start in Factorio 2.1.28. In each case five logs matched the corresponding checkpoint sequence byte for byte. The revised run took 206 seconds of computer time and recorded 276,449 tick decisions. Its last order completed 190.3 game seconds earlier. Research completion is sampled once per game minute, so the precise unlock difference is unknown. See the [minute samples](flow.csv). `verifiedFromStart=1` identifies the two continuous replays.

Run `python3 -B check_flow.py` in this directory to check the compact report. To verify the orders and all five logs, pass the path to either `Advanced oil replay logs.zip` or `First advanced oil replay logs.zip`. The checker reads existing records. Running a new trial requires Factorio, the controller and the starting save.

## Why the route still falls short

At minute 74, the [remaining research](remaining-research.csv) cost 201,050 base lab-seconds. The route had built 11 labs. With uninterrupted supply at base speed those labs alone would need about 5 hours 5 minutes. Matching Zaspar’s in-game victory tick of 426,719 would require [76 continuously working base-speed labs](lab-capacity.csv) from that point, or 85 with five minutes reserved for launch. These estimates assume immediate installation, full power and no research speed bonuses. They measure capacity needed for research only.

In a separate checkpoint comparison, automatic collection from 17 copper furnaces yielded 12,011 total copper plates by minute 82, versus 10,256 from the route with seven automatic collectors. Both had made 34,901 iron plates and reached 13.47% of Modules research. The extra copper had yet to improve research at that cutoff. See `copper7-powered` and `copper17-full` in the [minute samples](flow.csv).

## Keeping labs working at minute 82

**Moving finished packs and refueling the boilers raised Modules research from 13.47% to 81.49%.** These numbers measure one technology. All six branches had consumed 76 blue packs at the cutoff. The winner still needs another blue production cycle. Its new ending has only been tested from a checkpoint.

| Change to the 17-furnace plan | Modules research | Working labs out of 11 | Drills with power out of 66 |
| --- | ---: | ---: | ---: |
| Original plan | 13.47% | 2 | 66 |
| Move 12 red and 12 green packs to three idle labs | 25.47% | 2 | 66 |
| Order another 72 pairs of inputs in four batches | 42.03% | 0 | 38 |
| Combine both changes | 52.38% | 0 | 39 |
| Also put 72 carried coal into boiler supply chests | 59.44% | 6 | 66 |
| Also move 24 more pairs to the three labs | **81.49%** | **9** | **66** |

The last branch had all 11 labs working at minutes 80 and 81. At minute 82 two labs needed more packs, 25 drills were mining and the boilers held 10 coal. Power and pack delivery both need checking through the next cycle. The [per-minute readings](lab-supply.csv) include two earlier failed trials. Those stalled at minute 76 because crafting 72 inserters ahead of the belts delayed the first belt delivery beyond the wait limit. Making each machine’s inputs together fixed that delay.

### Restart verification

The plans share 4,344 orders through game time 1:15:17.55. I saved the game at tick 271,053, after the engineer stopped walking and the crafting queue emptied. Replaying the unchanged combined plan from there reproduced all five logs exactly. The [restart comparison](lab-restart.json) accounts for all 93,230 tick decisions since the 56-minute checkpoint. Future tests of this ending need 24,146 decisions each, saving 69,084 repeated decisions per test. The two runs took 120.25 and 9.29 seconds on the computer under different machine loads. The reduction in repeated decisions is the reliable comparison.

## Earlier 70-minute baseline

On the known practice map the initial route used eight blue packs by 68 minutes. Over the next two minutes the bot produced zero more packs, red circuits or iron plates. Zaspar produced 140 more blue packs, 446 red circuits and 8,955 iron plates. The bot’s action plan had ended, so this measures what the factory could sustain unattended.

| Check | Evidence | Limit |
| --- | --- | --- |
| A rocket can launch | [One earlier full game](../README.md) took 84:42:07 in game | Separate, much slower script |
| A new route can be repeated | [Three from-start runs](replays.json) matched five recorded files each, including 251,249 tick decisions in the 70-minute run | Same starting map, version and controller |
| A better checkpoint | [24 tests and 6 follow-ups](trials.csv) started from the same 58:33 save | A checkpoint pass only means the assigned moves completed on time |
| A fast enough factory | [Output by game minute](production.csv) shows 8 blue packs versus 790 at minute 70 | The first batch did not sustain production |
| Performance on unknown maps | No held-out maps tested for these routes | No estimate of Default win rate |
| Cooperation inside one world | Each game has one engineer, with different plans in parallel | No test of multi-player cooperation |

The bot uses Factorio 2.1.28 in accelerated test mode. Zaspar’s reference uses 2.0.77. Each comparison uses the map clock, including the opening sequence. The first blue pack appeared in our 66–67 minute interval and in Zaspar’s 58:12–58:24 interval, so the gap was at least 7:36. A controller mod issues actions from prior route knowledge. It checks normal reach, inventory, recipe availability and placement. These are practice measurements. See the [published run](https://www.speedrun.com/factorio/runs/yvk04e8m) for its real-time result.

## What changed

The [paired study](study.json) compares two groups on the same map with 12 engine trials apiece. The preset group tried fixed visit orders. Tree search ranked 3,143 distinct plans using travel, waiting and supply estimates. It tested six and used the measured outcomes to choose another six. The 60,000 tree visits include repeated evaluations. This is heuristic PUCT without a trained policy or value network.

Eight preset plans and ten search plans finished their orders by minute 68. The best advanced circuit research readings were 87.5% and 93.1%. Among completed plans the medians were 86.3% and 92.3%. The groups also varied supply amounts and furnace counts. The comparison measures the whole search procedure and gives no isolated estimate of the value of PUCT. All results come from one map.

Six follow-ups completed the eight combinations of visit order, input amount and furnace count. In the CSV, the three bits after `cross68-` select 16 or 19 supply sets, 12 or 24 furnaces and the original or revised visit order. With the revised order and 24 furnaces, increasing the supply quantity raised green science use from 816 to 828. At 19 sets and the revised order, drawing from 24 furnaces raised iron production from 29,933 to 30,757. The later blue route also redistributed science and changed assembly and collection. It is a different experiment.

## How to select the next route

1. Keep the fastest verified full launch as the score to beat. Report checkpoint results separately.
2. Compare plans from the same save for the same game time. Count early stops, crashes and passes separately. Record each queue wait and each test’s computer time.
3. Require an improvement that survives the next production cycle. Compare packs made and used, actual research progress and metal production. A first batch can drain a stockpile. Inspect the resource that stopped first.
4. Repeat the selected plan from the original start. Compare the decision, action, supply, machine and technology files. Hashes here summarize the local files checked. The compact snapshot alone cannot replay the game.
5. For transfer, freeze a policy that picks sites from visible ore, distance, power and congestion. Hold out unseen Default maps before tuning. Run a baseline and candidate on the same maps and time budget. Report all starts, completed launches, interruptions, time to each shared milestone and each finish time. Keep failures in the denominator and explain missing data.
6. For cooperation, use a separate shared-world experiment. Compare one controller, a team without shared notes and a team with shared notes at fixed total compute on the same unseen maps. Log which acquired resources each teammate delivered, duplicated work, blocked tasks and recoveries. Credit the team for launching. Score any effect of communication with paired outcomes.

The last two tests are proposals. [FactoryBench](https://github.com/sachinkesiraju/factorybench) measures shared production objectives. [Faldor and colleagues](https://arxiv.org/abs/2610.22319) describe four Minecraft players in a shared world. [Melting Pot](https://github.com/google-deepmind/meltingpot) evaluates generalization with held-out scenarios. These references inform the design. They did not supply these Factorio measurements.
