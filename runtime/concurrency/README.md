# Parallel practice runs

The scheduler on the original Mac can start six isolated games under normal conditions. A short proof or a single route still requests one slot. The budget is an upper bound and does not create work. When pressure is high, expect fewer games.

See [the rolling queue](rolling/README.md) for the current experiment loop, its measured improvements and why an idle screen can still have work waiting.

## JeHor opening experiments

[Compare independent trials and map rendering costs](measurements/README.md). In the measured 20-minute sample, successful pairs advanced 53% more total game time per real second than solo trials. Higher concurrency sometimes slowed the group. The evidence supports pairing independent experiments when ready and keeping the maps visible.

## Measured behavior

Four groups replayed the same four distinct routes from a saved factory to minute 64 on a 24 GiB Mac. The first pair used an isolated candidate scheduler. The last pair used the installed scheduler. The checks used one game process per plan. They did not contribute to the practice score.

| Check | Peak simultaneous controls | Time all four overlapped | Sampled control footprint | Host swap written during sample |
| --- | ---: | ---: | ---: | ---: |
| First trial | 2 | 0 s | 372 MiB | 101 MiB |
| Staggered starts | 4 | 3.66 s | 736 MiB | 175 MiB |
| Installed, busier host | 2 | 0 s | 361 MiB | 440 MiB |
| Installed, quieter host | 4 | 2.46 s | 733 MiB | 0 MiB |

All 16 runs matched their archived route's state, checkpoint, final step, last game tick, decision log digest and measurement. [Per-run results](verification.json) include process overlap and the checked fields. Controls count only the four requested games. The busier installed test also observed four games across the whole host, including unrelated practice runs. The shorter samples cannot establish sustained capacity. Six concurrent games were not tested in this series.

## Admission rules

The desktop scheduler checks macOS pressure, processor load, reserved seats and the global lock before starting a game. Critical pressure blocks new starts. At warning level the scheduler uses [Admission](rehearsal_memory.py) to allow one more slot per three quiet seconds, up to four. It spaces starts by at least a second within each batch during a warning. After a warning, the existing gradual recovery to six applies.

When swap writes reach 32 MiB/s during a warning, new starts pause. Sampling threads share the same observation for 750 ms. This prevents two nearly simultaneous reads from treating a short write spike as a full second of sustained traffic. A hard cooldown lasts at least eight seconds. With nine quiet seconds, at least 320 MiB free or speculative, 3 GiB file-backed and 14 GiB of disk free, recovery can add one seat every three seconds after the cooldown. Otherwise the shared scheduler keeps the slower ramp. Running games keep their seats.

The warning budget checks free and speculative pages, file-backed pages, available disk space, swap traffic and page-outs. The thresholds are local operating choices for this Mac. Missing samples, a long sampling gap, low headroom or high traffic drop the admission ceiling to one. Existing games can finish. The controller never terminates another application to free RAM.

The module and deterministic tests are portable source. The system sampler calls macOS vm_stat. The private scheduler, checkpoint saves and Factorio installation are separate. This checkout does not include the original multi-game launch environment.

```sh
python3 -B -m unittest discover -s runtime/concurrency
```
