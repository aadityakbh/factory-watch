# Practice lifecycle

Use [the top-level launcher](../README.md) from the repository root. A successful launch prints a run ID and a directory. Each lane uses one agent, stock starting items, standard reach, one character and normal game speed. The setup check requires the registered starting ZIP, game version, control mod and zero prior production. The game loads before the first job. Wall timing starts before game startup.

| Lane | World | Assignment |
|---|---|---|
| test105 | JeHor | Follow the recorded plan |
| test106 | Zaspar | Follow the recorded plan |
| test101 | JeHor | Optimize the recorded opening |
| test103 | Zaspar | Optimize the recorded opening |

The repo launcher supports the four plan-based lanes. The two strategy-only controls in the original operator experiment ran separately. Changing a helper changes the policy. Keep the exact source, plan and hash files if comparing results. This is a local research harness. Run it with trusted actors only.

## Save and stop a lane

Use the actual lane and ID printed when starting the run. Run the first command to inspect the selected ID. The second command **ends that timed attempt** and checks both copies of its save. The operator tool is separate from the agent. It never changes the player or game rules.

```sh
python3 game/stop.py test105 REPLACE_WITH_RUN_ID
python3 game/stop.py test105 REPLACE_WITH_RUN_ID --save-and-stop
```

The manager owns the game lifecycle and normally saves at a terminal outcome. Keep the whole local directory until both hashes and the ZIP check pass. A pending load, identity mismatch or missing save prevents the tool from shutting down the manager. The manager keeps its own credentials and private logs here. Do not publish the lane directory.

## Evidence hierarchy

The timeline is a list of intended inputs. For actions that used the route helper, join `workspace/links.jsonl` to `jobs.jsonl` by job ID. A queued recipe is a craft order. A successful placement has coordinates and a consumed item. Actual production comes from subsequent observations. A recorded launch requires a sampled victory, a positive rocket delta and a launch tick within the run. Inspect the terminal state and checkpoint as well. The first launch animation or a character's message is insufficient.

The runtime under `runner/dist` matches the source release manifest. Operator files, generated benchmarks, game files and authentication state are excluded. Changes to the sealed runtime require a new reviewed release. Agent experiments go in `agent/` and leave the scoring code intact.
