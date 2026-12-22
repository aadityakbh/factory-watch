# Starting inventory on the two practice maps

The local 2.1.28 observations agree with the first-player kit in both historical freeplay scripts. Each character carried one burner mining drill, stone furnace, wood and pistol, plus two magazines. Neither carried iron plate. The scripts allocate eight magazines to the main ship and eight iron plates across randomly selected wrecks. The test counted one ship per map and did not inventory any wreck. The exact locations and recoverable quantities remain unverified.

## Implications for a trial

* A second newly created player would receive the complete kit, including eight iron plates and ten magazines. Only the first player has the ship and debris stock deducted. Multiple planners need to share one character for a solo comparison. A respawn gives a pistol and ten magazines.
* The native observer saw the cutscene through tick 720 and the vulnerable character at tick 751. The human archives already contain movement inputs by ticks 42 and 28. Record the effective start tick and elapsed wall time separately. Check normal character control and vulnerability if the intro is skipped. The regular freeplay branch in `race/runner/src/benchmarks.ts` preserves starter items.
* Both archives carry the exact initial world bytes in compressed chunks and a 13-byte empty script header. Both started with 400 chunks. Zaspar's probe counted 430 by tick 751. Additional terrain and crash-site placement on 2.1.28 can differ. The observer profiles did not include the gameplay controller, so no claim about that controller or launch completion follows.
* The historical and installed crash-site generation and silo victory libraries match byte for byte. JeHor's freeplay Lua differs only in victory artwork paths, and the crash-site prototypes differ only in sound settings. Zaspar's freeplay script matches the installed version.

## Reproduce

Run `python3 -B starting_kit.py` from this directory. The script compares both historical tarballs, the original ZIPs, each `initial-practice/*-practice.zip`, archived stock logs and the installed 2.1.28 Lua files. It reads the previously checked movement summaries for the human comparison. No game is launched.
