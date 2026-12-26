# Practice lifecycle

These instructions describe the local experiment setup. The public checkout excludes the modified game runner. For recorded runs, use the [offline instructions](../../docs/running.md).

Use [the top-level launcher](../README.md) from the directory containing `lab.py`. A successful launch prints a run ID and a directory. Each lane uses one agent, stock starting items, standard reach, one character and normal game speed. The setup check requires the registered starting ZIP, game version, control mod and zero prior production. The game loads before the first job. Wall timing starts before game startup.

| Lane | World | Assignment |
|---|---|---|
| test105 | JeHor | Follow the recorded plan |
| test106 | Zaspar | Follow the recorded plan |
| test101 | JeHor | Optimize the recorded opening |
| test103 | Zaspar | Optimize the recorded opening |

The repo launcher supports the four plan-based lanes. The two strategy-only controls in the original operator experiment ran separately. Changing a helper changes the policy. Keep the exact source, plan and hash files if comparing results. This is a local research harness. Run it with trusted actors only.

## Save and stop a lane

The stop tool also covers test102 and test104 when the operator has registered those independent practice lanes. Use the actual lane and ID printed when starting the run. Run the first command to inspect the selected ID. The second command **ends that timed attempt** and checks both copies of its save. The operator tool is separate from the agent. It never changes the player or game rules.

```sh
python3 game/stop.py test105 REPLACE_WITH_RUN_ID
python3 game/stop.py test105 REPLACE_WITH_RUN_ID --save-and-stop
```

The manager owns the game lifecycle and normally saves at a terminal outcome. Keep the whole local directory until both hashes and the ZIP check pass. A pending load, identity mismatch or missing save prevents the tool from shutting down the manager. The manager keeps its own credentials and private logs here. Do not publish the lane directory.

## Evidence hierarchy

The timeline is a list of intended inputs. For actions that used the route helper, join `workspace/links.jsonl` to `jobs.jsonl` by job ID. A queued recipe is a craft order. A successful placement has coordinates and a consumed item. Actual production comes from subsequent observations. A recorded launch requires a sampled victory, a positive rocket delta and a launch tick within the run. Inspect the terminal state and checkpoint as well. The first launch animation or a character's message is insufficient.

The runtime under `runner/dist` matches the source release manifest. Operator files, generated benchmarks, game files and authentication state are excluded. Changes to the sealed runtime require a new reviewed release. Agent experiments go in `agent/` and leave the scoring code intact.

## Repeat a completed experiment

The optional archive tool moves a terminal attempt and its benchmark into `game/history/RUN_ID/`. It refuses an active manager, mismatched benchmark, missing checkpoint or damaged save. Close the manager with the stop command first. Then run the following command with the same lane and run ID.

```sh
python3 game/archive.py test105 REPLACE_WITH_RUN_ID
```

This frees the seat for another explicit launch with a new run ID. The stored save, jobs and timestamps stay with the old attempt. There is no automatic game replacement in this portable version.

## Agent turns

The actor permits up to 72 consecutive productive turns within the same timed game, subject to the manager's 16-hour limit and account quota. A new planning turn carries forward the existing Codex session. Errors, an explicit stop, missing work, or a terminal report end the loop. A planning turn never resets the game timer. Inferred single-target mining gets a progress check after six seconds. Three equal positions across two further checks usually cause a cancellation request. For a confirmed visible huge rock the player allows six unchanged intervals because mining can take longer than twelve wall seconds during slowdowns. This heuristic can interrupt unusually long mining jobs. The agent must inspect the receipt. The route helper also rejects a physical build for a recorded shift or ghost marker.
