# Factory Watch

A local, read-only viewer for a single agent run. You need Python 3.9 or later and a modern browser. The recorded example works without Factorio, an account, an API key or any extra packages.

## Watch the example

From the directory containing `lab.py`, run this command.

```sh
python3 watch/serve.py
```

Open **[http://127.0.0.1:8765](http://127.0.0.1:8765)**. Press **Pause**, drag the timeline to the beginning and open the first **Mine** receipt. The miner picked up coal and stone. Those resources help build and fuel the first furnaces. Jump to **End** to see 246 iron plates made and three red science packs used.

The example starts 85 seconds into the recording at 12× speed. The slider measures time since the player started. Replay settings only change the presentation. Use **Ctrl+C** in the terminal to stop the server. If the port is busy, add `--port 8766` and use that port in the browser.

## Watch your run

Pass the directory for **one run**, where `run.json`, `telemetry.jsonl` and `jobs.jsonl` live. For example, replace the path below with your own.

```sh
python3 watch/serve.py --run-dir "./runs/my-attempt"
```

Refreshes happen every two seconds while the tab is visible. The same command works for a stopped run. The viewer shows the last observations and up to 40 recent completed jobs. Expand a job to inspect up to 24 results. The chart and transcript show logged game data. No camera, game engine, agent or connection to the player API is required.

The server binds only to `127.0.0.1`. It serves a fixed set of assets and selected metrics at `/data`. Keep it local and point it only at your own trusted logs. It reads up to 2 MiB from the metadata file and the last 256 KiB of each event log. A partial line may appear after the next update.

## Read the screen

- **Elapsed** includes setup when the runner records a practice or draw clock. Otherwise the page labels it **Player elapsed**. **Game time** counts 60 simulated ticks per second. On a slow computer these clocks can diverge.
- **Production** counts items made, including anything consumed later. Furnaces made and furnaces actively smelting are different measurements. The chart shows cumulative iron plates over the visible window. Its rate is the change over approximately one game minute.
- **Science** shows packs made and packs used. Red unlocks basic automation. Green supports logistics. Blue enables more complex research. Purple and yellow help unlock the rocket silo. A large stockpile alone cannot advance research.
- **Action receipts** report tool results. A craft request can succeed while the item is still queued. An OK receipt says nothing about whether that choice was fastest.
- **Launch** requires a finish flag, a rocket count above baseline and a launch tick within the sampled interval since baseline. This display cannot certify a speedrun or assign a completion percentage.

## Data and tests

The bundled `opening.json` contains selected fields from agent practice **104**, the opening of an independent 2.1.28 attempt on Zaspar’s migrated starting terrain. It includes 180 observations and 107 finished jobs ending at game time 5:51. It represents the agent’s own actions. There is no human replay or successful launch in that excerpt.

For compatible logs the viewer uses these fields.

| File | Fields |
| --- | --- |
| `run.json` | `state`, ISO `started_at`, optional `baseline.tick` and `baseline.rockets` |
| `telemetry.jsonl` | ISO `observed_at`, `wall_seconds`, `game_ticks`, `production`, `consumption`, optional `practice_wall_seconds` or `draw_wall_seconds`, `finished`, `rockets`, `launch_tick`, `tick` |
| `jobs.jsonl` | `phase` of submitted or finished, ISO `at`, `job_id`, `action`, optional `payload.item`, `status`, `results` |

Run the Python tests from the directory containing `lab.py`. The HTTP test uses a temporary loopback port and shuts down automatically.

```sh
python3 -B -m unittest discover -s watch -v
```
