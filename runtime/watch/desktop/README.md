# Factory Watch desktop cards

These are the Watch modules used by the installed six-slot desktop display. For a standalone viewer that runs from this checkout, use the [portable monitor](../live/README.md). It includes the 29 recorded trials.

## Read a card

**185 vs 713 · 25.9%** means the practice run used 185 blue packs by game minute 78. Zaspar used 713 by that minute. The percentage measures consumption of that one item. It cannot tell you the fraction of the game completed or the chance of winning.

- The game clock advances with the run. The score uses the latest sampled minute at or before that clock. During playback it follows the replay cursor.
- [Scoring](pace-score.js) chooses the first positive reference count in this order — blue packs used, green packs used, iron plates made. An absent count leaves the score blank. A recorded zero is valid. Switching metrics can change the score abruptly.
- The bar uses green at 100% or more, amber from 85%, orange from 50% and coral below 50%. Those are display thresholds. The fill stops at 100% and the number can exceed it. A gray bar marks the last matched reading of a stopped run. A computer failure gets no score.
- The five buttons are milestones. Their widths say nothing about duration. Select one to see the recorded target. Select the comparison or **Log** for the run evidence, decisions and move grades.
- The header compares the best verified blue pack consumption from the start at minute 72. For example, **29.1% of Zaspar** is 132 packs used by our labs divided by 453 in his replay. Checkpoint trials can have higher counts on their cards and remain excluded from this record. Full wins require a recorded victory.
- **Full wins** counts uninterrupted victories. **Checkpoint launches** shows two batches from a save with 99 rocket parts. Four of the first six and 17 of the next 20 launched. The second batch includes repeated attempts. [See the receipts](../../../runs/wins/README.md).
- The footer shows a current action, the research in progress or a reason the attempt stopped. Select **Log** to inspect the evidence.

## Memory and live updates

The desktop loads the analytics script and stylesheet only on `#swarm`. That page reads the scheduler's own game clocks and recent trials from `/api/swarm`. The heavy game renderer and its background requests run on Watch or Archive. Switching back starts a fresh view at the latest sample. The viewer never pauses a running game.

On the same Mac, a short Chromium test of the two page versions received eight analytics responses each. After garbage collection, JavaScript heap in use went from 21.8 MiB to 3.0 MiB. Six hidden canvases became zero. These are single-page measurements. They exclude native memory and other apps.

To check this in a running host, load `/wall#swarm` in a fresh tab and inspect requests over several updates. Expect `/api/swarm` and no `/wall.js`, `/api/live-only`, `/api/board` or `/cast.json`. Open the trial log, return to Watch, then check Archive and Watch again. A RAM limit shown by the scheduler reflects operating system pressure across the computer.

## Build and check

From this directory, use Python 3.10+ and Node.js 18+.

```sh
python3 -B build_pace.py
node --check pace.next.js
node --test score-test.cjs
```

[build_pace.py](build_pace.py) assembles the [viewer integration](strategy-base.js), [score](pace-score.js), [race summary and phases](pace.inc.js), [cards](pace-card.inc.js), CSS and two reference files. It writes `pace.next.js` and `pace.next.css` here. Running it leaves the installed dashboard unchanged. The tests check the recorded 72-minute reference, missing data, zero, rounding and threshold behavior.

The native host supplies its existing wall renderer, archive, live feed and Swarm tab. They are separate from these modules. The live feed provides arrays of active and recent runs. Each run has a game tick and a time-ordered `scale` array. Each observation has `minute`, `us` and `zaspar` fields. The two objects hold cumulative counts for the same game time. [record-scale.json](record-scale.json) contains the reference measurements and [verified-studies.json](verified-studies.json) identifies two from-start comparisons. The viewer has no control over game actions or scheduling.
