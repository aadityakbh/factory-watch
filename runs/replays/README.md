# Replays and proof

Choose a question first. All commands below run from the project root. The supplied records can be checked offline. None of these commands launches Factorio.

| Question | Evidence or command |
| --- | --- |
| Did the six labs keep up with JeHor? | [Opening experiment](jehor/README.md) · `python3 -B runs/replays/jehor/verify.py` |
| Did sustained mining help research by minute 102? | [Timeline and evidence](east/README.md) · `python3 -B runs/replays/east/verify.py` |
| Did restarts preserve recorded actions? | [Save and resume](../../runtime/checkpoints/README.md) · `python3 -B runtime/checkpoints/verify.py` |
| What happened in the opening? | [First plate comparison](packets/Opening%20replay.html) · [25 opening trials](packets/Opening%20runs.html) |
| Which action changed a trial? | [29 linked traces](../README.md) · `python3 replay.py --json` |
| Did the scripted route win? | [Launch evidence](zaspar/README.md) · `python3 -B runs/replays/zaspar/verify.py` |
| How did production change? | [Checkpoint experiments](zaspar/search/README.md) · [swarm report](../../analysis/swarm/index.html) |
| Which continuous replays matched the checkpoint logs? | [26 recorded comparisons](../../analysis/swarm/replays.csv) · [comparison method](../../analysis/swarm/README.md) |
| Can I recheck the opening, industry, lab and ending studies? | [Packet guide](packets/README.md) · `python3 -B runs/replays/packets/verify.py` |

## Local raw logs

The local working folder includes eight optional log ZIPs in `runs/replays/zaspar/archives/`. Git and the compact project ZIP exclude that directory. The four archives listed in [archives.json](zaspar/archives.json) support the full launch audit, including 115,465 actions and 224 comparison segments. Four smaller ones cover oil, furnaces and the combined route.

```sh
python3 -B runs/replays/zaspar/verify.py --full
python3 -B runs/replays/zaspar/search/check_flow.py "runs/replays/zaspar/archives/First advanced oil replay logs.zip"
python3 -B runs/replays/zaspar/search/check_flow.py "runs/replays/zaspar/archives/Advanced oil replay logs.zip"
python3 -B runs/replays/zaspar/search/check_furnaces.py "runs/replays/zaspar/archives/Furnace replay logs.zip"
python3 -B "runs/replays/zaspar/archives/Combined replay logs.zip"
```

These ZIPs contain evidence logs. For a playable practice start use the [source replay preparation instructions](../../docs/running.md#start-one-new-game-on-macos).
