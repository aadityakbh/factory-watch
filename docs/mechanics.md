# How a run works

**A checkpoint lets a game continue. A replay checks what happened. Factory Watch displays what the game recorded.** The controller is responsible for playing. The viewer reads logs and can be closed independently.

| To inspect or change | Start with | What to look for |
| --- | --- | --- |
| Game setup | [lab.py](../runtime/lab.py) and [practice/prepare.py](../runtime/practice/prepare.py) | Validate the original replay ZIP, create a practice start and compile its opening |
| Live player | [agent/start.mjs](../runtime/agent/start.mjs) and [agent/route.py](../runtime/agent/route.py) | Select the lane and translate planned steps into requests |
| Game lifecycle | [game/adapter.mjs](../runtime/game/adapter.mjs), [manager.mjs](../runtime/game/manager.mjs) and [stop.py](../runtime/game/stop.py) | Start a practice game, check its identity and save a terminal attempt |
| Save a checkpoint | [checkpoints/checkpoint.py](../runtime/checkpoints/checkpoint.py) | `materialize` operates on a copy and installs the save hook |
| Resume or fork | [the same module](../runtime/checkpoints/checkpoint.py) | `require_prefix` checks prior actions and `prepare_resume` installs the restore hook |
| Verify a restart | [checkpoints/verify.py](../runtime/checkpoints/verify.py) | Join the logs on both sides of the save and compare them with a continuous run |
| Replay a human opening | [records/export.py](../runtime/records/export.py) and [records/guide.py](../runtime/records/guide.py) | Decode recorded inputs and preserve source references |
| Replay a search | [replay.py](../replay.py) and [experiment.py](../factorio_search/experiment.py) | Regenerate the selected routes from geometry, seed and measured feedback |
| Verify a win | [verify.py](../runs/replays/zaspar/verify.py) and [check_launch_zip.py](../runs/replays/zaspar/check_launch_zip.py) | Check one uninterrupted launch, including the victory event and rocket counter |

## Factory Watch

[How the scheduler sets capacity](../runtime/concurrency/README.md) explains RAM limits and the four-game verification. Slot counts reflect real concurrent games. A visible card may also show a completed run.

- [Single-game viewer](../runtime/watch/README.md) reads a sample or a live adapter run. [serve.py](../runtime/watch/serve.py) serves the data. [watch.js](../runtime/watch/watch.js) handles the timeline, playback and job details.
- [Six-game monitor](../runtime/watch/live/README.md) can play the 29 recorded trial segments in groups. [monitor.py](../runtime/watch/live/monitor.py) serves the display, [stream_data.py](../runtime/watch/live/stream_data.py) reads samples and [current.js](../runtime/watch/live/current.js) renders each card. The trails connect recorded positions. They cannot recover every step between samples.
- [Desktop cards](../runtime/watch/desktop/README.md) run inside the original operator app. [Pace scoring](../runtime/watch/desktop/pace-score.js) compares counts at the same game minute. Use the six-game monitor above to view the recorded trials on a new machine.
- [Swarm tab](../runtime/watch/live/swarm/swarm.js) reads the scheduler feed when configured. [The offline report](../analysis/swarm/index.html) embeds a frozen capture so anyone with the report sees the same comparison. Its [builder](../analysis/swarm/build.py) checks the time of capture and regenerates search results before inserting the data.

The full operator app on the original machine has additional archived games and private feeds. This checkout includes the portable monitor and its adapters. The viewer has no command for controlling or resuming a game.

## Follow a real checkpoint

In the [later of two restart tests](../runtime/checkpoints/README.md), the driver finished step 1,055 and saved at tick 103,367. The restarted engineer had to resume at tick 103,368 with the next action. A different earlier plan would invalidate the starting state. For the next 35 completed actions, the two sets of logs matched across 6,479 decisions and 50 event rows.

```sh
python3 -B runtime/checkpoints/verify.py
```

This command reads the packet in [runs/replays/packets](../runs/replays/packets/README.md). The save hashes and event logs are included. Creating a new checkpoint needs the private research driver, an isolated game installation and the matching save. The [stop tool](../runtime/game/README.md#save-and-stop-a-lane) ends a live attempt. Use the checkpoint hooks to study how the experiments branched.

## Follow a search decision

[Live practice](../runtime/coordination/live/README.md) follows the order from one running game to another. It includes the in-game checks, what happens if a message arrives late, and the timing rule for a confirmed victory.

The minute-68 study began from a different saved factory. [Choice four](../runs/data/traces/uct68-2-3.jsonl) put boiler fuel ahead of red science. [The alternative](../runs/data/traces/withheld-4.jsonl) reversed those stops. Both used 18 inputs and 24 furnaces. Their labs consumed 825 and 824 green packs respectively.

Run `python3 replay.py --json` to see the exact trial IDs under `comparison`. It rebuilds the choices and reads the measured outcomes. The experiment used a separate scripted controller. Starting a live agent today creates a new game.
