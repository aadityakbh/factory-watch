# What a trial records

A trial starts from the same known Factorio checkpoint at tick 210,757. The controller has already issued 3,713 requests. The first new request, numbered 3,713 from zero, begins one tick later. Minute 68 is tick 244,800.

## Files

- [trials.json](trials.json) contains the original 12 preset trials and 12 search trials. The search rows are ordered by batch and selection within each batch.
- [controls.json](controls.json) lists only the additional routes needed for the follow-up. A route shared by two batches reuses a single observation. Run `python3 replay.py --json` from the project root to see which trials each batch uses.
- [traces](traces/) contains one JSON Lines file per trial, keyed by name. Each file covers the checkpoint segment and ends with a measurement. The earlier game, per-tick movement and full factory state are outside this archive.
- [stops.json](stops.json) contains planned player positions for travel estimates. Repeated points encode separate operations at a single location. Positions measured during play can differ.
- [checkpoint.json](checkpoint.json) records the build, save and controller identifiers, checkpoint step and tick, and hashes of the six raw files matched during a repeat run. The original binaries, saves, controller and full raw files remain outside this package.
- [SHA256SUMS](SHA256SUMS) lists the exported data files. The verifier detects missing, added or altered records before reading scores. These checks protect against accidental changes. They cannot authenticate the source of the archive.

## Reading a route

The first two entries are the quantity of each input per science assembler and the number of furnaces to visit from a fixed list. Seven groups of actions follow. A stopped plan can list groups the engineer never reached.

| Stop | Requested actions |
| --- | --- |
| green | Supply belts and inserters to four green science assemblers |
| red | Supply gears and copper to four red science assemblers |
| plates | Fuel the selected furnaces and collect a total of 780 iron plates |
| steam | Deposit coal at four boiler supply points |
| plastic | Collect plastic and supply coal |
| sulfur | Set the recipe and collect four sulfur |
| engines | Collect 12 engines at each of two machines |

The engineer queues three handcrafting requests before visiting those stops. The final request queues chemical science research. The reported progress tracks the current technology, **advanced circuits**. Requesting the next technology does not complete the current one.

## Reading a trace

The export joins the game event to its request using the step number. A `done` event advances the plan. A `wait` keeps the same step, and `blocked` ends the attempt. For a completed transfer, `moved` comes from the controller’s record of the actual quantity moved. The verifier checks it against the requested quantity. For crafting and research, `done` means the request was accepted.

In [uct68-1-2](traces/uct68-1-2.jsonl), step 3,776 requests 12 engines. At tick 222,377 the controller hits its action limit with only 11 available. The final event reports `short:engine-unit:11/12`. The last whole-minute sample is tick 219,600. The trial counts as a timeout, and its minute 68 measurements are null.

The last line combines the last production and research sample with sulfur held at the last action. Game counters for green science use, iron, engines and sulfur are cumulative. Research progress is a fraction in the trace and a percentage in the summary. Search rows include an estimated score (`model`) and a measured reward (`score`). The other rows have no recorded search reward.
