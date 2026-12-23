# Saving and resuming a Zaspar route

Run these from the repository root with Python 3.10 or newer. Both commands run offline.

```sh
python3 -B runtime/checkpoints/verify.py
python3 -B -m unittest discover -s runtime/checkpoints
```

[verify.py](verify.py) reads the [checkpoint packet](../../runs/replays/packets/Zaspar%20checkpoint%20tests.zip) directly. Each test compared a continuous run with a run stopped after a completed action and resumed for 35 more actions. Steps are zero-based. The driver began at map tick 751.

| After step | Saved tick | Resumed ticks, inclusive | Decisions | Event rows | Queued crafts at save |
| ---: | ---: | --- | ---: | ---: | ---: |
| 16 | 2,728 | 2,729–10,047 | 7,319 | 46 | 0 |
| 1,055 | 103,367 | 103,368–109,846 | 6,479 | 50 | 11 |

For each window the verifier joins the pre-save and resumed files and compares every byte of `decision.txt` and `route.jsonl` against the corresponding prefix of the uninterrupted run. It checks tick continuity, completed steps, planned actions, save receipts and console markers. The packet has matching recorded save digests but omits the saves themselves. The evidence covers these logged windows only. The [minute 68 search](../../docs/experiment.md) used a different checkpoint.

## What the controller did

[checkpoint.py](checkpoint.py) extracts the relevant Python and Lua from the research scripts. It omits the queue manager, profile setup, telemetry and game launcher. The standalone packet tests above use the early `starter.py` and `fork_test.py` protocol, which allowed pending crafts. The code below describes the stricter later path.

1. **Save a copy.** The `materialize.py` routine locates a completed step with no movement or queued crafts. It copies the parent mods and save into a fresh directory. The Lua hook runs after the action index advances. It stores the next index, clock, position and milestone data in Factorio's persistent `storage.cut`, then flushes the decision log. The engine advances the private save through the cut using `--until-tick <cut tick + 1> --load-game <copy>`.
2. **Check the copy.** The parent save must retain its SHA-256 digest. The copy must change, pass ZIP integrity checks and reproduce the reference events and decision bytes through the cut. Only then does the routine write `checkpoint.json`.
3. **Fork the plan.** The `resume_blue.py` routine compares the route moves through the saved step and checks the final completed event. Later moves may change. On the first tick, the Lua hook from `cut.py` checks the saved step, next tick, single connected engineer, position tolerance and next action. It restores the local cursor and clock and consumes the saved marker.
4. **Test an unchanged route.** The default `compare_log` mode requires complete equality, as in `lab_resume.py`. The two shorter packet tests explicitly request a prefix comparison. A deliberate branch can produce different logs after the cut.

## Integration boundary

The private helpers expect trusted, isolated research profiles. `materialize(parent, destination, step, runner=...)` needs a new destination outside the source and a callback accepting the directory, flags, copied save and timeout in seconds. The callback supplies the private Factorio configuration, worker lock and engine. `prepare_resume(checkpoint, branch, step)` needs a separate fresh branch with the original uninstrumented research driver and proposed `route.lua` under `mods/one-engineer_1.0.0`. It prepares a copy and installs the hook without launching the engine.

Those game inputs and the full research driver are outside this module. The [practice launcher](../README.md) uses a different controller. The unit tests exercise the Python file handling with synthetic ZIP containers and a stand-in runner. They do not run Lua or simulate Factorio.
