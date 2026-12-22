# Factory Watch

Watch an agent build a Factorio factory, inspect the decisions behind each action, then try a change on a recorded starting map.

**Current result**  •  Two human runs decoded. One human replay independently simulated through victory. Six practice agents have played on the two migrated maps. One agent has placed all 59 sites in JeHor’s initial mining setup. **No autonomous rocket launch has been verified.** No leaderboard result is claimed.

## See a run in one minute

With Python 3.9 or newer, open a terminal in the repository and run

```sh
python3 watch/serve.py
```

Open [Factory Watch](http://127.0.0.1:8765). No account, package installation or game is needed for this example. The included recording is the opening of an actual independent practice attempt on Zaspar’s map. Pause and inspect a job. Scrub to the end to see what the factory produced. Close the server with Ctrl+C.

This portable edition shows the timeline, production and jobs for one game. The six-camera Mac operator display is a separate local app. [Watch controls and live log format](watch/README.md)

## What is the agent trying to do?

Launch a rocket. Drills dig up ore. Furnaces turn it into metal plates. Assemblers turn those plates into machines, components and science packs. Labs consume packs to unlock new technology. The factory must keep expanding while the player travels, crafts and connects machines.

| What to watch | Why it matters |
|---|---|
| Fuel, powered drills and iron plates per minute | More usable metal means more machines can be built. Placing a machine alone does not prove it is productive. |
| Red automation and green logistics science | Unlock the production and transport systems. |
| Oil, plastics and blue chemical science | Open the route to advanced oil processing and higher technology. |
| Purple production and yellow utility science | Required for the technologies leading to the rocket silo. |
| Rocket silo and 100 rocket parts | Build the silo and feed it processing units, low density structures and rocket fuel. Verify the launch in the game. |

There is no linear percentage from plates or research to a win. Compare output at the same **game minute**. Compare a finish against **real elapsed time** including startup and agent thinking. Pausing or speeding up the viewer never changes the game clock.

## Try the opening offline

Run `python3 -B training/opening.py` to compare science refills with drill orders across recorded inventory balances, then stress the plan with travel and transfer delays. [How the test works and what changed](training/README.md). Only the scheduling rule is used by the next JeHor challenger. Live game speed and player movement stay unchanged.

## Prepare a record offline

Use Python 3.10 or newer. Obtain the unmodified original ZIP from the [two source links](records/README.md). Keep it outside the checkout. Supply one ZIP per command. These commands only prepare the inputs.

```sh
python3 lab.py zaspar "/path/to/Zaspar.zip"
python3 lab.py jehor "/path/to/JeHor.zip"
```

The command checks the archive digest, extracts the original initial world, creates a fresh practice save, decodes replay inputs into CSV, and compiles the request plan in `generated/`. With Node.js installed it also verifies the adapter release and map binding. The ZIPs, generated plans and live game directories are ignored by Git. See [practice save preparation](practice/README.md) and [decoding details](records/README.md).

| Human reference | Version | Inputs | Meaning of the evidence |
|---|---|---:|---|
| [Zaspar, Default Settings, 1:59:01](https://www.speedrun.com/factorio/runs/yvk04e8m) | 2.0.77 | 120,993 | Native replay completed. An observer copy reported victory at tick 426,719 after a launch request at tick 425,557. |
| [JeHor, Any%, 1:42:41](https://www.speedrun.com/factorio/runs/y8ovjjwm) | 2.0.28 | 85,450 | Launch request at tick 368,453. Full native replay on that version remains unverified here. |

**Practice uses base Factorio 2.1.28.** The recorded initial world is migrated to this version. Changes from migration and later terrain generation are possible. Zaspar’s map is still a known map. Neither practice map qualifies as a fresh Default attempt.

## Start a real practice agent

The live adapter currently requires macOS, a licensed graphical Factorio 2.1.28 installation, Python 3.10+, Node.js with native fetch (tested on 25.9.0), and a signed-in Codex CLI supporting `exec --json`. The checked build is included. The runner expects the standard Mac Steam location. Override `FACTORIO_BIN` and `FACTORIO_DATA` for another installation. The agent uses your Codex quota and the game consumes CPU and memory. Start one run first.

```sh
export PRACTICE_CLI="$(command -v codex)"
# Optional when the CLI default is unavailable. Use a model your account supports.
# export PRACTICE_MODEL="your-supported-model"
python3 lab.py zaspar "/path/to/Zaspar.zip" --play
```

For JeHor replace the record and the path. Add `--challenge` to allow the agent to optimize the public route. Each command launches one game. The launcher prints the run directory and returns after the manager accepts the job. Loading can take over a minute. Wait for `running` and the first job. In another terminal use the exact directory printed by the launcher.

```sh
python3 watch/serve.py --run-dir "/path/to/printed/runDir"
```

Each isolated lane stores a single attempt. To repeat an experiment use a fresh local clone and repeat the preparation command. Finish or stop the prior attempt first so it releases its ports. The manager uses the loopback interface, ports 39460–39512 for these lanes, and separate credentials for operating and playing. Keep the private game folder local. See [how to stop a run](game/README.md).

## Reproduce, measure and improve

1. Start from a clean checkout and keep the source ZIP, commit ID, lane, model, plan hashes, `run.json`, `jobs.jsonl`, `telemetry.jsonl`, `workspace/links.jsonl` and final save together locally.
2. Check the first mismatch. The compiled opening uses ordinary inventory, walking, mining, crafting, placement and transfer jobs. The player maps actions to source input numbers. A request can fail or have no effect. Some actions are combined, skipped or inferred. At ambiguity the adaptive player takes over from the live state. It may depart from the recording. Later jobs without a link remain unmatched.
3. Change one decision in [agent/route.py](agent/route.py). Keep the starting world, other settings and timing rule fixed. Run the same checks, then measure the next confirmed output and the launch time. The model and timing can vary. This is a repeatable protocol, without a promise of deterministic gameplay.
4. Inspect a real example with `python3 evidence/compare.py`. The second drill was ordered at Zaspar input 397. In run 106 the first placement at 418 failed because crafting was still in progress. In 103 the agent checked actual stock first. The manager recorded 21.001 s and 2.717 s from queue acceptance to placement, respectively. Different roles and machine load confound the comparison. The 18.284 s difference describes that interval alone.
5. Verify a sampled win, launch tick, increased rocket count, original baseline and final checkpoint. A launch button press alone earns no win. The eventual personal test is faster than 6,161 elapsed seconds on fresh Default starts without the recorded plan. Repeat on new maps to test generalization.

### What the opening test established

Run 101 used a fixed sequence of ordinary actions learned from Run 105, then adapted to the materials it collected. It placed the 38 burner drills, 20 furnaces and one iron chest at all 59 distinct targets in JeHor’s recorded opening. The receipt check also matches the 38 drill directions. It uses normal placement requests through input 3990 and successful build results by six game minutes. Repeated input locations count once. An entity could have stopped or been removed later. This check covers placement alone.

| JeHor practice | Target sites matched | Iron / copper after 6 game minutes | Iron / copper after 6 elapsed minutes |
|---|---:|---:|---:|
| Prior challenger 6dbbc8ef | 32 of 59 | 666 / 51 | 358 / 4 |
| Source agent cb2f7bf3 | 56 of 59 | 545 / 85 | 338 / 6 |
| Full opening 1e4b5be7 | 59 of 59 | 656 / 121 | 359 / 9 |
| Blocked copper row 8e08490e | 54 of 59 | 635 / 161 | 408 / 11 |

Use the final complete observation at or before each cutoff. Elapsed time includes startup, slow simulation and planning. JeHor’s recovered production by six game minutes was 777 iron and 175 copper. The 59-site attempt still trailed by 121 iron and 54 copper. Rock drops and machine load varied. These observations do not isolate the effect of a single change.

Run `python3 evidence/opening.py` to read [the matched receipts](evidence/opening.json). Supply one or more local run directories to rebuild the checks. Regeneration requires the original practice roster, player plan, job receipts, timing and telemetry. The included extract summarizes the observed events. It cannot independently authenticate the game saves.

At 12 game minutes attempt 1e4b5be7 had made 2 electric drills against JeHor’s 23. Its tenth drill appeared at 920.5 elapsed seconds, compared with 1,027.6 seconds in the prior challenger and 1,054.5 seconds in the source agent. These are first observations at a sampling interval of about two seconds. Drill production is a useful checkpoint. It says nothing by itself about whether the machines are powered or when a rocket will launch.

In 8e08490e a drill went down where the engineer was standing. Pickup 3029 failed. The agent mined the drill to get out and completed Automation in 495.2 game seconds, or 658.8 elapsed seconds. The earlier full opening reached it at 541.5 game seconds, or 657.6 elapsed. The faster research split vanished on the real clock. The operator retired 8e08490e at about 11 elapsed minutes. It never ran the intended lab experiment. The next version checks its position outside the planned copper row before building.

### The next experiment

On JeHor practice with `--challenge`, [the transition controller](agent/transition.py) tries to feed two labs while building three science assemblers. It checks for electric mining research, orders drills from visible inventory and attempts a line with 15 drills and 24 furnaces. The controller hands back to the same autonomous player on an unexpected receipt. The next trial also corrects ten misplaced fuel drops at two neighboring iron drills, puts steel and green research ahead of fast inserters, and adds direct red pack delivery to three labs after the mining unlock. These changes are bundled, so a measured improvement would apply to the whole opening. Compare actual iron output and consumed science alongside time to ten working drills. The [expansion plan](agent/scale_jehor.jsonl) includes 11 groups compiled from successful player actions. Placing all groups would still require current materials, clearance, power and fuel.

[Green science](agent/redgreen.py) and [engine supply](agent/engine_budget.py) are planning helpers. Each uses proposed inputs or available inventory. A first batch of 75 blue science packs needs 38 crafts yielding 76 packs, with 76 engines, 114 advanced circuits and 38 sulfur. Start engines while researching oil products if steel is available. Keep enough components to supply existing labs. Check the resulting pack consumption in telemetry.

### Sustaining research while expanding

In practice attempt `4dd7cda8`, eight labs completed Advanced Oil Processing. Between the first observed blue pack use and the first observed unlock, the game recorded 75 more research units over 282.05 game seconds. It took 302.715 real seconds across those two samples. The eight-lab ideal for this technology at base speed is 281.25 game seconds. Samples come about two seconds apart, and research in progress can cross a sample boundary. This is a comparison for one technology only.

[Inspect the evidence](evidence/blue.json) for 50 matching placement sites, the 32 deliveries, sample indices and job IDs. Each lab received 4, 2, 4 and 4 blue packs. That is 112 delivered and 80 reported consumed by the unlock. Pack counts and research units are different measurements. Audit a local copy with `python3 -B evidence/blue.py /path/to/4dd7cda8-run-directory`.

[The row helper](agent/science_row.py) adapts the observed arrangement for future challengers. Choose a clear, visible area next to a powered small pole. Each single column needs 4 × 11 tiles with the green assembler at the top, the lab in the middle and a red assembler at the bottom. The column includes the pole aisle to the left of the green assembler. The layout leaves the lab reachable for later blue, purple and yellow deliveries. The helper requires two additional poles per column even when a nearby pole might suffice. An optional 8 × 11 version connects a second lab. That variant has only been tested offline.

```python
import science_row as sr

# Inspect before submitting anything. Supply a visible green assembler NW
# tile for the proposed site and the center of an existing powered pole.
preview = sr.install(client, origin, 2, pole_center, keep, visit=1)
requirements = sr.demand(2, unit_seconds=30, blue=True)
```

The player must check the dry run, power, stock, walkable space and clearance. Use `execute=True` for an actual visit. Reobserve after building. Use `sr.supply` with a fresh visit number and a reserve for later work. Inspect its receipts, replenish each assembler as needed and check for actual research progress. On a failed or partial action, reconcile all issued orders before trying again. A successful installation does not prove the row is working.

Eight base labs doing 30-second red, green and blue research use 16 sets per game minute at full speed. Sustaining that rate from new inputs takes 312 iron plates and 160 copper plates per minute, including steel production. The 16 engines per minute are part of this same budget. Check engines and copper before adding more labs. Enter actual lab speed with `speed=` if upgrades apply. The planner's upper bound can fall if any unmeasured input is short.

[The late-game calculator](agent/finish_materials.py) works from remaining purple and yellow pack counts, whether a silo still needs building, and a full unbuilt rocket. For example, `finish_materials(1600, 1000)` prices 534 purple crafts and 334 yellow crafts plus the silo and rocket. Its gross targets include 16,020 rails and 534 electric engines before deducting stock. Refinery outputs must still be produced. The default gives no module discount. The optional `four_prod3=True` scenario includes the cost of producing four modules and assumes all four work from the first part. Use a separate calculation if some parts already exist or modules were added later.

### Verify a terminal run

Run `python3 -B evidence/finish.py "/path/to/terminal/runDir"` on a private practice run or its archived folder. The verifier checks registration, map and release hashes, starting player settings, job receipts, sampled victory, the launch event, milestone ledger, elapsed time and both final save copies. Exit codes are 0 for a corroborated practice finish, 1 for a recorded DNF and 2 for missing or inconsistent evidence.

Local logs cannot independently prove sole agent control or detect changes between observations. Keep the original data for a separate replay audit. All practice results are ineligible for a fresh-map time.

### How practice adapts

- The reference agent uses the public order and resolves uncertain inputs from visible observations. The challenger also uses orders compiled offline from earlier practice jobs. Only these known starting worlds may use the plans.
- The JeHor plan starts after the first iron pair. It skips ghost markers and uses the later ordinary boiler placement. The Zaspar plan starts after the second drill and targets 16 iron pairs plus a ten-drill coal loop. In attempt 27891ceb the engine rejected the first eight coal placements as outside visibility. The autonomous player walked to the patch, then placed all ten. The next policy moves there first and checks placement before requesting the batch. This automatic change has only been tested offline. Misplaced buildings, incomplete receipts and shortages require recovery by the agent playing the same game.
- The current source includes later changes to cap furnace orders by inventory and demand, preserve coal, feed an available first batch of at least four red packs, and collect from both corrected smelters. The 59-site attempt had to fix a stone shortage during play. Its results do not validate the later changes.
- Both source guides retain uncertainty. There are 3,938 unresolved JeHor actions and 15,250 unresolved Zaspar actions. A human engine replay, an agent following the plan and a fresh autonomous race are separate results.

## Check the code offline

```sh
python3 -B -m unittest discover -s watch
python3 -B practice/test_prepare.py "/path/to/JeHor.zip" "/path/to/Zaspar.zip"
JEHOR_ZIP="/path/to/JeHor.zip" ZASPAR_ZIP="/path/to/Zaspar.zip" python3 -B records/test_export.py
# After preparing both original ZIPs with lab.py
python3 -B -m unittest discover -s agent
python3 -B -m unittest discover -s evidence
python3 -B -m unittest discover -s training
python3 -B evidence/compare.py
python3 -B evidence/opening.py
python3 -B records/test_guide.py
```

## Provenance

The private game adapter uses a modified [Ryan Madden Autorio](https://github.com/ryanmadden/autorio/tree/9e4e677e0bd6d7d7c01b594f8c99958393a8a186) runner, including the player client and control mod. The opening annotations were built with Claude and Codex from the human replay data. Game binaries, personal credentials, videos and the two original saves are excluded from version control. Check rights to the upstream code and replay materials before distributing a fork. This checkout has no remote.
