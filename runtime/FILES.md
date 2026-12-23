# Where the files go

Use [the quick start](README.md#start-here) for a first visit. The table below separates the human inputs, the software and the evidence they produce.

| Stage | Tracked input or code | Generated locally | Result to inspect |
| --- | --- | --- | --- |
| Read the two human records | [records](records/README.md) | User-supplied ZIPs outside this checkout, decoded data in `generated/` | [Zaspar](records/zaspar.json) and [JeHor](records/jehor.json) source descriptions |
| Prepare a practice map | [practice/prepare.py](practice/prepare.py) | `initial-practice/` | Starting save and its identity |
| Play a live attempt | [lab.py](lab.py), [game](game/README.md), [agent](agent/route.py) | `game/lanes/` and `game/history/` | [Live result checker](evidence/finish.py) |
| Compare search strategies | [Same-map study](../runs/replays/zaspar/search/README.md) | Local engine logs | [Trials](../runs/replays/zaspar/search/trials.csv) and [production](../runs/replays/zaspar/search/production.csv) |
| Check the Advanced Oil split | [Log checker](../runs/replays/zaspar/search/check_flow.py) | Optional Advanced Oil replay ZIPs | [Two replays](../runs/replays/zaspar/search/README.md#two-routes-replayed-from-the-start), [minute samples](../runs/replays/zaspar/search/flow.csv) and [lab capacity](../runs/replays/zaspar/search/lab-capacity.csv) |
| Review the accelerated win | [Evidence index](../runs/replays/zaspar/README.md) | Optional raw ZIPs in `../runs/replays/zaspar/archives/` | [Continuous timeline](../runs/replays/zaspar/continuous/timeline.csv) |
| Compare alternatives | [Training](training/README.md) | New attempts and local plan exports | [Six endings](../runs/replays/zaspar/endings/watch.csv), [20 follow-ups](../runs/replays/zaspar/endings/follow-up.csv), [opening tests](../runs/replays/zaspar/openings/tests.csv) |
| View results | [Portable viewer](watch/README.md) | Local server or a live run directory | [Opening sample](watch/opening.json) and [offline win report](../runs/replays/zaspar/report.html) |

## How to read a win

The [launch event](../runs/replays/zaspar/continuous/ascent.jsonl) reports victory first. The [last action](../runs/replays/zaspar/continuous/last-action.json) shows the counter reached one. The [checkpoint list](../runs/replays/zaspar/continuous/checkpoints.csv) divides the recorded plan into comparison segments. Those boundaries did not reload the world during the continuous verification run.

## How to test a change

1. Use the [source guide](records/README.md) to obtain your own original map recording. Keep that ZIP unchanged.
2. Follow the [preparation instructions](README.md#prepare-a-record-offline). Record the version, starting digest, policy change and target milestone.
3. When testing the live agent, compare one change from the same starting state. Use a new attempt directory. Check a successful action receipt and the output it was meant to enable.
4. For the recorded accelerated route, inspect the actor and chronological receipts in the full evidence bundle. Use [verify.py](../runs/replays/zaspar/verify.py) to audit the archived result. A new execution additionally requires the correct map save, licensed engine and compatible controller environment. The portable live launcher is a different controller.
5. Keep failed variants and their stop reasons. Once a checkpoint result improves, rerun the whole candidate from the start before counting a faster finish.

The [checkpoint module](checkpoints/README.md) explains how the experimental runner created a save and checked each resumed route. The [six-game monitor](watch/live/README.md) compares recorded trials or follows supplied log folders. See [the mechanics guide](../docs/mechanics.md) for the full path from launch to replay.

## Sharing

For a quick review send the compact evidence folder or the short ZIP. For all tick records send the full replay logs ZIP. Both can be read without Factorio. To add raw logs to a checkout, copy the four inner ZIPs into `../runs/replays/zaspar/archives/` and run `python3 -B ../runs/replays/zaspar/verify.py --full`. A source-only checkout includes the compact index. Original game saves and human replay archives stay with their owners.
