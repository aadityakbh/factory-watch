# Factorio practice runner and recorded evidence

The public checkout supports replay preparation, analysis and recorded playback. Live play, verification of a live adapter run and `--prepared` require the private, version-matched `game/runner` directory. The [offline checks](#check-the-code-offline) report which tests require additional files.

Run the commands below from the directory containing `lab.py`. From the integrated checkout, first run `cd runtime`.

| Goal | What runs | What you need |
| --- | --- | --- |
| Inspect the evidence or watch a recorded opening | Python checks and a local viewer | Python 3.10+ with its standard library |
| Generate practice inputs | Decoder, planner and starting-save converter | Python and the original [human replay ZIP](records/README.md). The private runner enables additional Node.js checks. |
| Start a new live attempt with the private runner | One agent and one game on a known map | A prepared replay, macOS, a licensed Factorio 2.1.28 client, Node.js and a signed-in Codex CLI |

The launch below came from an accelerated scripted run. The optional live adapter starts a different controller. Neither the viewer nor the live launcher replays the checkpoint selection experiment.

## Recorded result

[Live handoffs and the finish clock](coordination/live/README.md) covers two controlled transfers and the checks required before crediting a launch.

**One full practice win. No speedrun record.** A scripted engineer launched a rocket from the initial practice save on Zaspar’s known map. Factorio recorded the win after **84:42:07 in game**. Accelerated verification took **49:38** on the computer. The human reference finished in [1:59:01 real time](https://www.speedrun.com/factorio/runs/yvk04e8m).

[Compare checkpoint strategies](../runs/replays/zaspar/search/README.md) · [Read the launch evidence](../runs/replays/zaspar/README.md) · [Open the report locally](../runs/replays/zaspar/report.html) · [Follow the timeline](../runs/replays/zaspar/continuous/timeline.csv) · [Check all six endings](../runs/replays/zaspar/endings/watch.csv)

The six final panels replay alternatives from the same save with 99 of 100 parts built. Four launched and two stopped. Count the uninterrupted run **once**. The earlier practice agents and the human replay are separate experiments. The accelerated script used a known 2.0.77 starting world migrated to 2.1.28. It has yet to win on an unseen map or beat a human time.

## Start here

Use Python 3.10 or newer. The first command runs the offline checks. The second starts the viewer.

```sh
python3 -B check.py
python3 -B watch/serve.py
```

Tests requiring unavailable replay files, archives or local game data report a skip. The viewer serves a recorded opening over loopback. Visit [Factory Watch](http://127.0.0.1:8765) and press Ctrl+C in the terminal to stop the server. To audit raw logs use the [full verification instructions](../runs/replays/zaspar/README.md#verify-offline).

## Repository map

| I want to… | Where to start | What lives there |
| --- | --- | --- |
| Watch an agent | [watch/](watch/README.md) | Local player, a recorded opening and the job log format |
| Check the win | [Launch records](../runs/replays/zaspar/README.md) | Continuous launch, checkpoint endings, opening tests and verification |
| Understand the human routes | [records/](records/README.md) | JeHor and Zaspar sources, decoders and annotations |
| Prepare a starting map | [practice/prepare.py](practice/prepare.py) | Converts a supplied source into a local practice start |
| Start or stop one attempt | [lab.py](lab.py) and [game/](game/README.md) | Launch commands, isolated game runner, saves and stop procedure |
| Check a saved branch | [Checkpoint mechanics](checkpoints/README.md) | Save and restore hooks, prefix validation and two recorded restart windows |
| Test one shared next action | [Synchronized decision](coordination/README.md) | Offline examples where recorded players can accept or must reject a proposed action |
| Change how the agent plays | [agent/route.py](agent/route.py) | Follows an opening and checks whether requested actions succeeded |
| Compare a strategy | [training/](training/README.md) | Offline tests, assumptions and [earlier experiments](training/earlier-experiments.md) |
| Review a live run | [evidence/finish.py](evidence/finish.py) | Checks the live adapter’s terminal run directory |

The repository tracks small evidence files and checksums. Local generated actions, licensed saves, credentials and large archives stay outside Git. The [file guide](FILES.md) distinguishes inputs, generated files and outputs. The portable viewer, live adapter and accelerated script have different entry points. Running the viewer plays a sample. Starting the live agent runs a new attempt. Verifying logs checks a finished attempt.

## Watch an opening in one minute

Use the local server above. No account, package installation or game is needed for this example. The included recording is the opening of an actual independent practice attempt on Zaspar’s map. Pause and inspect a job. Scrub to the end to see what the factory produced. Close the server with Ctrl+C.

This portable edition shows the timeline, production and jobs for one game. The [six-game monitor](watch/live/README.md) includes a local mode to inspect recorded trials. The original operator application uses separate live folders. [Watch controls and live log format](watch/README.md)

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

Run `python3 -B training/opening.py` to compare science refills with drill orders across recorded inventory balances, then stress the plan with travel and transfer delays. [How the test works and what changed](training/README.md). The JeHor challenger uses the scheduling rule. Live game speed and player movement stay unchanged.

## Prepare a record offline

Use Python 3.10 or newer. Obtain the unmodified original ZIP from the [two source links](records/README.md). Keep it outside the checkout. Supply one ZIP per command. These commands only prepare the inputs.

```sh
python3 lab.py zaspar "/path/to/Zaspar.zip"
python3 lab.py jehor "/path/to/JeHor.zip"
```

The practice launcher checks the exact bytes of the newly compressed starting save. If a different compression library produces a digest mismatch, see the [preparation notes](practice/README.md#check-your-conversion) for the tested Python and zlib versions. Keep your original ZIP unchanged.

The command checks the archive digest, extracts the original initial world, creates a fresh practice save, decodes replay inputs into CSV, and compiles the request plan in `generated/`. With the private runner and Node.js installed it also verifies the adapter release and map binding. The ZIPs, generated plans and live game directories are ignored by Git. See [practice save preparation](practice/README.md) and [decoding details](records/README.md).

| Human reference | Version | Inputs | Meaning of the evidence |
|---|---|---:|---|
| [Zaspar, Default Settings, 1:59:01](https://www.speedrun.com/factorio/runs/yvk04e8m) | 2.0.77 | 120,993 | Native replay completed. An observer copy reported victory at tick 426,719 after a launch request at tick 425,557. |
| [JeHor, Any%, 1:42:41](https://www.speedrun.com/factorio/runs/y8ovjjwm) | 2.0.28 | 85,450 | Launch request at tick 368,453. Full native replay on that version remains unverified here. |

**Practice uses base Factorio 2.1.28.** The recorded initial world is migrated to this version. Changes from migration and later terrain generation are possible. Zaspar’s map is still a known map. Neither practice map qualifies as a fresh Default attempt.

## Run a practice agent on macOS

The live adapter currently requires macOS, a licensed graphical Factorio 2.1.28 installation, Python 3.10+, Node.js with native fetch (tested on 25.9.0), and a signed-in Codex CLI supporting `exec --json`. The checked build is excluded from this public checkout. The runner expects the standard Mac Steam location. Override `FACTORIO_BIN` and `FACTORIO_DATA` for another installation. The agent uses your Codex quota and the game consumes CPU and memory. Start one run first.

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

For previous practice runs, see [opening choices and laboratory experiments](training/earlier-experiments.md). For the later scripted finish, see [the replay evidence](../runs/replays/zaspar/README.md).

### Verify a live adapter run

Use the following command for the live adapter format. For the accelerated log format use `python3 -B ../runs/replays/zaspar/verify.py`.

Run `python3 -B evidence/finish.py "/path/to/terminal/runDir"` on a private practice run or its archived folder. The verifier checks registration, map and release hashes, starting player settings, job receipts, sampled victory, the launch event, milestone ledger, elapsed time and both final save copies. Exit codes are 0 for a corroborated practice finish, 1 for a recorded DNF and 2 for missing or inconsistent evidence.

Local logs cannot independently prove sole agent control or detect changes between observations. Keep the original data for a separate replay audit. All practice results are ineligible for a fresh-map time.

### How practice adapts

- The reference agent uses the public order and resolves uncertain inputs from visible observations. The challenger also uses orders compiled offline from earlier practice jobs. Only these known starting worlds may use the plans.
- The JeHor plan starts after the first iron pair. It skips ghost markers and uses the later ordinary boiler placement. The Zaspar plan starts after the second drill and targets 16 iron pairs plus a ten-drill coal loop. In attempt 27891ceb the engine rejected the first eight coal placements as outside visibility. The autonomous player walked to the patch, then placed all ten. The next policy moves there first and checks placement before requesting the batch. This automatic change has only been tested offline. Misplaced buildings, incomplete receipts and shortages require recovery by the agent playing the same game.
- The current source includes later changes to cap furnace orders by inventory and demand, preserve coal, feed an available first batch of at least four red packs, and collect from both corrected smelters. The 59-site attempt had to fix a stone shortage during play. Its results do not validate the later changes.
- Both source guides retain uncertainty. There are 3,938 unresolved JeHor actions and 15,250 unresolved Zaspar actions. A human engine replay, an agent following the plan and a fresh autonomous race are separate results.

## Check the code offline

`python3 -B check.py` verifies the release manifest and compact evidence, then runs the viewer, planning, decoder, agent and evidence test suites. The viewer tests briefly bind an ephemeral loopback port. The optional live manager is never started.

For the full input checks with the private runner installed, set both paths to your local originals and run the following from this directory. The final command also checks the reference and challenger configurations with Node.js. These commands write the generated plans and starting saves locally. They do not launch a game or consume model quota.

```sh
export JEHOR_ZIP="/path/to/JeHor.zip"
export ZASPAR_ZIP="/path/to/Zaspar.zip"
python3 -B practice/test_prepare.py "$JEHOR_ZIP" "$ZASPAR_ZIP" --exact
python3 -B lab.py jehor "$JEHOR_ZIP"
python3 -B lab.py zaspar "$ZASPAR_ZIP"
python3 -B check.py --prepared
```

Three further tests depend on external fixtures. `SCIENCE_DEMO` points to the earlier eight-lab trial, `FACTORIO_RECIPES` to the extracted recipe file, and `FACTORY_WATCH_ARCHIVE` to an archived unfinished run. Git excludes these private fixtures and the optional [raw log archives](../runs/replays/README.md#local-raw-logs). Use `python3 -B ../runs/replays/zaspar/verify.py` for the compact launch checks alone.

## Provenance

The private game adapter uses a modified [Ryan Madden Autorio](https://github.com/ryanmadden/autorio/tree/9e4e677e0bd6d7d7c01b594f8c99958393a8a186) runner, including the player client and control mod. The opening annotations were built with Claude and Codex from the human replay data. Game binaries, personal credentials, videos and the two original saves are excluded from version control. Check rights to the upstream code and replay materials before distributing a fork.
