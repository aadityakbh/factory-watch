# One synchronized decision

See [the stopped replay and action analysis](continuous/README.md) for evidence that can inform the next test without advancing the win counter.

See [live practice](live/README.md) for the separate in-game experiment, the action receipts and a check you can run without Factorio.

Run from this directory with Python 3.10 or later. The included fixtures require only the standard library. The last two commands intentionally exit with status 1.

```sh
python3 -B choose.py
python3 -B choose.py --evidence
python3 -B -m unittest -v
python3 -B choose.py --donor-tick 405097
python3 -B choose.py --tick 412091
```

**What the demo selects.** Two recorded Factorio 2.1.28 games restored the same checkpoint at tick 376,037. Through tick 405,124 they matched for 397 completed actions, 433 receipts including waits, and 29,087 tick decisions. Both engineers had stopped after retrieving four advanced circuits. Both crafting queues were empty.

At step 7,648 the recipient `labs104-one` proposed four transport-belt crafts. The designated donor `labs104-two` proposed eight. The offline selector substitutes the donor's proposal. No command is sent to a running recipient. The choice tests synchronization and makes no claim that eight was better.

**What the game recorded.** After selection, the demo reads `donor-405125.json`. The donor's own installed order, decision and receipt confirm that it queued eight recipe executions on the next tick. The two queue entries do not count finished belts. This receipt covers only the donor's original run.

**When to refuse.** The earlier offer is stale. At tick 412,091 both engineers have the same step, position and next request again, but one has 17 belts and the other has 32. The selector rejects that handoff.

**Audit.** Each `offers-*.json` holds the last observation and decision, hashes of the origin and completed histories, and one proposed order per available game. The demo trusts these recorded inputs. With the original practice archive, run `python3 -B choose.py --root PATH --evidence` to rebuild them from the save, build, controller, configuration, installed orders and recorded events. Compare the JSON with the bundled run. Matching observations cannot guarantee equality of every hidden game variable. A live controller would need to recheck feasibility and record the order it actually executed.
