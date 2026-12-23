# Read the two human replays

This offline tool converts an original replay ZIP into one CSV row per recorded input. You can follow the opening, inspect a requested build, or look up the exact rocket launch request. **A request does not prove the game accepted it.** The exporter has no connection to a game, controller, or agent.

## Get the original files

Open a submission or its linked replay below and save the original ZIP. Renaming the ZIP is fine. Unpacking and repacking it will change its checksum. If your browser automatically extracts downloads, keep the original archive.

| Player | Category | Factorio | Published time | Player's replay link |
| --- | --- | --- | --- | --- |
| [JeHor](https://www.speedrun.com/factorio/runs/y8ovjjwm) | Any% | 2.0.28 | 1:42:41 | [JeHor ZIP](https://drive.google.com/file/d/1HwDagBfgrG3b68EWJvjAU71JqA6pRHxt/view?usp=sharing) |
| [Zaspar](https://www.speedrun.com/factorio/runs/yvk04e8m) | Default Settings | 2.0.77 | 1:59:01 | [Zaspar ZIP](https://drive.google.com/file/d/1_DrGMQrdVoauBBQs6nahGS3fUh5UFkKW/view?usp=sharing) |

The tool uses only Python 3.10+ and its standard library. It needs no game installation, package downloads, accounts, credentials or network access during conversion. No game assets, saves or third-party recordings are bundled here. Source material remains with its respective owners. Keep the ZIPs and generated data local unless you have permission to share them. Playing Factorio separately requires your own game installation.

## Export and inspect

From the directory containing `lab.py`, replace the example paths with your own. Each command works independently. A successful export replaces that player's CSV under the specified output directory. Keep a separate copy of any edits you want to test.

```sh
python3 records/export.py zaspar /path/to/zaspar.zip --out generated
python3 records/export.py jehor /path/to/jehor.zip --out generated
```

Open `generated/wr_zaspar_actions.csv` or `generated/wr_jehor_actions.csv`. Filter the `action` column for `launch_rocket`. Each file contains one such row. The final actions after that request are included too.

| Player | Inputs | Historical checkpoints | Launch input number | Launch tick | Byte in replay.dat |
| --- | ---: | ---: | ---: | ---: | ---: |
| JeHor | 85,450 | 6,160 | 85,418 | 368,453 | 1,591,232 |
| Zaspar | 120,993 | 7,112 | 120,929 | 425,557 | 2,404,836 |

- `input_no` starts at 1. The stable lookup key is the player and `replay_byte`, a zero-based byte offset in the uncompressed input stream. Rows preserve order within the same tick.
- `tick` uses 60 ticks per game second. The CSV clock describes when an input was requested. The submission times in the table above measure the published runs.
- `action` and `action_code` identify the input. `kind` groups selected activities. The category `other` includes movement and useful interactions. `phase` is an editorial navigation aid.
- `x` and `y` are target coordinates. `position_basis` distinguishes a direct target from a selection, GUI link or inferred cursor. `source_byte` identifies the underlying target input. These columns do not establish the engineer’s location. `direction` gives a compass heading for walking and a numeric game direction for building.
- `subject` comes from prototype IDs for crafting, recipe selection and research. A build click carries coordinates and direction but omits the item. The exporter infers the item using previous cursor actions, toolbar selections, a 15-second age limit and placement geometry. `item_basis` and `unresolved` explain those decisions. **1,271 JeHor builds and 3,224 Zaspar builds remain unnamed.**
- `model_outcome` distinguishes candidate, repeated, unresolved, and possible ghost or shift requests. It never asserts a successful placement. `end_state_entity_at_target` stays empty because the decoder uses no final factory state. This shared schema may differ from earlier JeHor analyses that used the final save.

For iteration, keep the original CSV unchanged. In a separate file record any proposed change with the player, source byte and new action. Compare actual job receipts and completion times in a running game. Feeding the entire CSV to the player as commands would include camera actions, menu events, repeats and unsupported inputs.

## Verify the decoder

Three tests exercise malformed data and target decoding without any downloads. Supply both original files to run the two integration tests as well. Each integration test checks the complete CSV digest, every input number and byte ordering, and the single launch request.

```sh
python3 -B records/test_export.py -v
JEHOR_ZIP=/path/to/jehor.zip ZASPAR_ZIP=/path/to/zaspar.zip python3 -B records/test_export.py -v
```

Expected SHA-256 of each original ZIP follows.

| Player | ZIP SHA-256 |
| --- | --- |
| JeHor | `ff034f44b18eaad8e5db0ca9085df0164604f7f67e7f1d5eef6745785bc40063` |
| Zaspar | `0b99342464fa2377bc6b320fdebd76df041c79a95d3264d3e1f6fb8b2fea3197` |

The decoder intentionally accepts only these two files. Each JSON manifest defines its version, expected ZIP and input digests, action names, payload widths, exceptions for variable-length records and phase boundaries. Some payloads remain opaque. The parser checks every record boundary and the timing of historical checksum entries. It does not compute new simulation checksums or verify a victory. An autonomous win needs separate evidence from a live game.

## Build practice guides

After exporting the two CSV files into `generated/`, run these commands from the directory containing `lab.py`. Each translation replaces only its selected JSONL output. It works offline and issues no game actions.

```sh
python3 records/guide.py jehor --out generated/guide_jehor.jsonl
python3 records/guide.py zaspar --out generated/guide_zaspar.jsonl
python3 -B records/test_guide.py -v
```

The guides translate selected historical inputs into proposed jobs for a practice player. Look up `input_no` in the original CSV for the source click. Keep that CSV for walking inputs, menu actions and cursor history. `record_tick` gives historical timing. The final `launch-rocket` job represents the human's request with an inferred target. Only fresh engine evidence can establish an agent victory.

| Guide | Jobs | Recorded | Inferred | Incomplete | Skips included in counts |
| --- | ---: | ---: | ---: | ---: | ---: |
| JeHor | 18,771 | 8,099 | 6,734 | 3,938 | 3,236 |
| Zaspar | 32,731 | 852 | 16,629 | 15,250 | 3,738 |

* `confidence` describes how the historical payload was recovered. `recorded` includes JeHor placements corroborated by the final save. `inferred` depends on an interpretation. `hole` means an unresolved payload or unsupported action. No confidence value proves that a job succeeded.
* Honor `skip` before processing payloads. Every non-normal build is a marker. The original guide suggested some hand placements for robots' ghosts. This version explicitly skips 311 additional JeHor and 3,737 additional Zaspar rows, including already incomplete jobs. Check prior success before acting on a conditional repeat.
* Check inventory, targets, reach and occupancy through the ordinary game API. In particular, `observe_first` identifies estimates that need verification. Mining targets can refer to where the player initially held the cursor. Previous practice observations are historical. Blueprint contents remain unresolved.
* The compact `guide_marks.json` binds annotations to exact CSV hashes. JeHor's hand labels use one-based input numbers. His build labels use one-based build ordinals and describe cursor choices and retrospective placement estimates. Zaspar's annotations include starter furnace and chest roles. These guides are for fixed-map practice only.

The tests compare ordered payloads, ticks, conditional repeats, source IDs, skip reasons and confidence against digests of Fable's original working guides. They separately check the added marker skips. Without local CSVs the two full comparisons are skipped.
