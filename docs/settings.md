# Versions and settings

| Component | Recorded setting | Where to verify |
| --- | --- | --- |
| Search | Python 3.10+, standard library, seed 22, batches of six | [experiment.py](../factorio_search/experiment.py) |
| Practice map | Zaspar 2.0.77 initial world migrated to base Factorio 2.1.28 | [map metadata](../runtime/records/zaspar.json) |
| Other live input | JeHor 2.0.28 source, separate map | [map metadata](../runtime/records/jehor.json) |
| Controlled trial | Build 88205, checkpoint tick 210,757, target tick 244,800, 60 ticks per game second | [save and controller hashes](../runs/data/checkpoint.json) |
| Action limit | 3,300 ticks including travel, timeout on the next tick | [event checks](../factorio_search/evidence.py) |
| Search estimates | 8.3 tiles/s, 53 s maximum estimated wait, 505 s estimated route budget | [planner.py](../factorio_search/planner.py) |
| Live adapter | macOS, graphical client, Node.js with native fetch, Codex CLI supporting `exec --json` | [runner setup](../runtime/README.md#run-a-practice-agent-on-macos) |
| Swarm export | December 22, 2026 at 18:39 Eastern, nine queues | [snapshot](../analysis/swarm/snapshot.json) |

The search seed determines tie breaking. It is separate from the identity of the saved world. The planner’s time estimates filter candidates. The actual controller enforces its own action limit.

## Local settings

The Mac runner defaults to a Steam installation. Set `FACTORIO_BIN` to the executable and `FACTORIO_DATA` to the data directory if needed. Set `PRACTICE_CLI` to the Codex executable. Leave `PRACTICE_MODEL` unset to use the CLI default or supply a model available to your account. The viewer uses loopback port 8765. The game manager uses separate local ports. Keep lane credentials, original saves and generated attempts out of Git.

If conversion rejects a replay, compare its ZIP hash to [the expected source and compression details](../runtime/practice/README.md). With the private runner installed and both maps prepared, `python3 -B runtime/check.py --prepared` verifies the extra adapter configurations without starting a game.

## Changing an experiment

1. Record the Git revision, game build, starting save hash, controller hashes, route, seed, deadline and scoring rule with the new results. For live attempts record the model and generated plan as well.
2. Keep the original dataset frozen. Give distinct attempts their own IDs. Reuse a measurement only when the comparison actually refers to the same observed trial.
3. Run `python3 -m unittest -q`, `python3 replay.py` and `python3 -m analysis.swarm.build --check`. Run `python3 -B runtime/check.py` for changes affecting the game adapter.
4. Rebuild the dashboard with `python3 -m analysis.swarm.build` when updating its inputs. Identify new captures by timestamp. Keep source and derived counts consistent.
