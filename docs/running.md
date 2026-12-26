# Running Factory Watch

Start in the folder with `replay.py`. On Windows the offline commands can use `py -3` in place of `python3`. Use Python 3.10 or newer. No Python dependencies are required.

## Verify the public checkout

```sh
python3 -B verify.py
```

This runs the search, swarm report checks, practice and checkpoint tests, launch evidence, the five-phase study, inventory checks and all six follow-up studies. Allow about 200 MB of temporary space for decompressed evidence. The viewer tests briefly bind a loopback port. Node.js enables the desktop card tests. Tests needing the private player client, original saves or other external fixtures report skips. The suite starts no game and makes no model calls.

For optional rebuilds, see the [C++17 capacity and opening experiments](../runs/replays/packets/README.md) and [Lua 5.2 construction tests](../analysis/campaign/transport/robot-v1/README.md). The [phase study](../analysis/phases/README.md), [preflight](../analysis/preflight/README.md) and [campaign](../analysis/campaign/README.md) also have individual checks.

## Reproduce the search

```sh
python3 replay.py
python3 replay.py --json
python3 -m unittest -q
```

Expect 29 distinct trials, 12 matched selections, 60,000 tree visits and 3,143 distinct plans. A checksum mismatch stops the replay. For a counterfactual, supply six scores in first-batch order.

```sh
python3 replay.py --scores 0 0.999 0.999 0 0.999 0.999
```

The result includes proposed routes. Measuring a new proposal requires playing it. This command leaves the recorded results untouched.

## Check a finished game or watch a recording

```sh
python3 -B runs/replays/zaspar/verify.py
python3 -B runtime/check.py
python3 -B runtime/watch/serve.py
```

The first check reads the launch evidence. The second runs the adapter tests and reports missing optional fixtures as skips. The third serves a recorded opening at [127.0.0.1:8765](http://127.0.0.1:8765). Stop the server with Ctrl+C. Open [the launch timeline](../runs/replays/zaspar/report.html) or [the swarm report](../analysis/swarm/index.html) directly in a browser for a server-free view.

## Compare six games in Factory Watch

```sh
python3 -B runtime/watch/live/monitor.py
```

Open [the monitor](http://127.0.0.1:8766/) to play the 29 recorded segments in groups. [The swarm archive](http://127.0.0.1:8766/swarm) uses the same fixed cutoff as the standalone report. For local game folders and optional live queue data, see [the monitor instructions](../runtime/watch/live/README.md). Stop the monitor with Ctrl+C.

## Check that a game resumed correctly

```sh
python3 -B runtime/checkpoints/verify.py
```

The [two restart tests](../runtime/checkpoints/README.md) cover 7,319 and 6,479 decisions after loading the saves. The command compares recorded bytes and never starts the game. [Follow the code](mechanics.md) for how a checkpoint is made and restored.

## Start one new game on macOS

> This section documents the original setup. Live play and `--prepared` require the private, version-matched `runtime/game/runner` directory. The public checkout can prepare replay inputs offline and view recorded runs.

Use a licensed base Factorio 2.1.28 installation, Node.js, a signed-in Codex CLI and one unmodified [source replay ZIP](../runtime/records/README.md). Keep that ZIP outside the checkout. Check [settings](settings.md) before starting. The following command prepares the practice world without launching the game.

```sh
python3 -B runtime/lab.py zaspar "/path/to/Zaspar.zip"
```

Use the command below to launch. It uses your Codex quota. Replace the sample path. For JeHor use `jehor` and his corresponding file. The optional `--challenge` flag lets the live agent change the opening.

```sh
export PRACTICE_CLI="$(command -v codex)"
python3 -B runtime/lab.py zaspar "/path/to/Zaspar.zip" --play
```

Use the run directory printed by the launcher. For the default Zaspar lane, inspect the run ID and then save and stop it with the matching ID.

```sh
python3 -B runtime/watch/serve.py --run-dir "/path/to/printed/runDir"
# In a second terminal from this same checkout
python3 -B runtime/game/stop.py test106 REPLACE_WITH_RUN_ID
python3 -B runtime/game/stop.py test106 REPLACE_WITH_RUN_ID --save-and-stop
```

Check the [lane table and stop procedure](../runtime/game/README.md) if you chose a different mode. The last command ends the attempt. Keep the private run directory until the save checks pass. The live agent follows or adapts a recorded opening. It does not run the archived swarm or recreate the scripted victory.
