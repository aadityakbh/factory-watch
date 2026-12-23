# Start on a recorded map

Rebuild the starting world from either player's replay. Use this for practice on a known map. The converter only writes a save file. Running the original inputs, controlling a new engineer and verifying a launch are separate steps.

## Prepare the files

Use Python 3.9 or newer with the standard library. Get the original ZIP from the appropriate run page and keep it unchanged. These are the source files the converter accepts.

| Player and run | Original engine | Original replay | SHA-256 of the original ZIP |
| --- | --- | --- | --- |
| [JeHor, Any% in 1:42:41](https://www.speedrun.com/factorio/runs/y8ovjjwm) | 2.0.28 | [JeHor ZIP](https://drive.google.com/file/d/1HwDagBfgrG3b68EWJvjAU71JqA6pRHxt/view?usp=sharing) | `ff034f44b18eaad8e5db0ca9085df0164604f7f67e7f1d5eef6745785bc40063` |
| [Zaspar, Default Settings in 1:59:01](https://www.speedrun.com/factorio/runs/yvk04e8m) | 2.0.77 | [Zaspar ZIP](https://drive.google.com/file/d/1_DrGMQrdVoauBBQs6nahGS3fUh5UFkKW/view?usp=sharing) | `0b99342464fa2377bc6b320fdebd76df041c79a95d3264d3e1f6fb8b2fea3197` |

From the directory containing `lab.py`, replace the example source paths with your downloads. Run either command independently.

```sh
python3 practice/prepare.py zaspar /path/to/zaspar.zip --out-dir data
python3 practice/prepare.py jehor /path/to/jehor.zip --out-dir data
```

The script prints JSON with input and output hashes and creates `data/zaspar-practice.zip` or `data/jehor-practice.zip`. It refuses to overwrite a file. To repeat a conversion, choose a fresh output directory. A hash mismatch usually means you have a different submission, a recompressed archive or a download page saved as a ZIP.

For manual practice, copy the generated ZIP into your Factorio saves folder and load it with your own base game. Keep the original replay, conversion logs and scenario files outside any competing agent's workspace. The new save counts only as known-map practice.

## What carries over

The converter checks the complete source hash before opening it. It stores the exact `level-init.dat` world bytes in compressed 1 MiB blocks, copies the original scenario files unchanged and gives the engine a blank persistent script registry. The engine initializes freeplay. No final factory, finished research state, replay commands, observer code or extra items are imported.

A prior engine check of both generated saves under Factorio 2.1.28 on macOS observed 400 original chunks at tick 0 and a controllable character with normal reach, a burner drill, a stone furnace and wood at tick 751. Zaspar's map had already grown to 430 chunks by then. Additional terrain, startup timing and game mechanics may differ from the original versions. A verified input hash alone cannot prove that a new player followed the same route or won.

## Check your conversion

Run the offline tests with both original ZIPs, JeHor first. They create temporary files, compare the complete reconstructed world and scenario contents to the inputs, check the empty registry, and exercise rejected sources and overwrite protection. No game launches.

```sh
python3 practice/test_prepare.py /path/to/jehor.zip /path/to/zaspar.zip
```

Add `--exact` to also require identical compressed archives to the two previously tested saves. Compression libraries may encode the same content differently. The reference hashes were reproduced with Python 3.14.3 and zlib 1.2.12.

| Save | SHA-256 |
| --- | --- |
| `jehor-practice.zip` | `208617e37927094d1dec7f86ec541afdb990ae01e93b23535da7ea47115c6505` |
| `zaspar-practice.zip` | `e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19` |
