# Factory Watch desktop cards

These are the Watch modules used by the installed six-slot desktop display. For a standalone viewer that runs from this checkout, use the [portable monitor](../live/README.md). It includes the 29 recorded trials.

## Read a card

**Green packs used · 34 min** compares consumption at that game minute. If we used 213 and Zaspar used 61, the label reads **152 packs ahead**. This describes green packs alone. It cannot establish how soon the rocket will launch.

- The game clock advances with the run. The score uses the latest sampled minute at or before that clock. During playback it follows the replay cursor.
- [Scoring](pace-score.js) chooses the first positive reference count in this order — blue packs used, green packs used, iron plates made. An absent count leaves the score blank. A recorded zero is valid. Switching metrics can change the score abruptly.
- Both bars share a scale on each card. The larger count fills the track. Our bar uses green when we match or exceed the reference, amber from 85%, orange from 50% and coral below 50%. These are display thresholds. A gray bar marks the last matched reading of a stopped run. A computer failure gets no score.
- The five buttons are milestones. Their widths say nothing about duration. Select one to see the recorded target. Select the comparison or **Log** for the run evidence, decisions and move grades.
- The footer shows a current action, the research in progress or a reason the attempt stopped. Select **Log** to inspect the evidence.

## Read the header

**On screen** counts live games and recent results separately. Watch can show six cards even when the queue is empty. **Queued** counts plans still waiting for a start. The two hourly totals count tests that reached their assigned goal or stopped early. A successful short test can end long before a rocket launch.

**Earlier practice win** shows the verified continuous game in hours, minutes and seconds. Its clock is separate from the live experiments. **Zaspar’s win** is the launch target. Both use the in-game clock. A checkpoint is a saved game that allows multiple attempts at the same section. The launch tests in **Team review** began with 99 of 100 rocket parts. [See the receipts](../../../runs/wins/README.md).

**Team review → How the teams share actions** requests the latest verified example of one route extending another from the same save. Running games execute fixed plans. The scheduler can use completed results to reorder queued alternatives. A changed order only establishes which plan ran next when a matching start is recorded.

A card showing **321 packs behind** at minute 72 means that our labs consumed 132 blue packs while Zaspar’s consumed 453. Each gap describes one resource. Practice can continue after Zaspar’s launch. The card labels the last available shared minute, or shows that the run passed Zaspar’s finish if no shared measurement is available.

## Memory and live updates

The desktop loads the analytics script and stylesheet only on `#swarm`. The Watch page makes one data request for shared actions when you expand that section in Team review. That page reads the scheduler's own game clocks and recent trials from `/api/swarm`. The heavy game renderer and its background requests run on Watch or Archive. Switching back starts a fresh view at the latest sample. The viewer never pauses a running game.

On the same Mac, a short Chromium test of the two page versions received eight analytics responses each. After garbage collection, JavaScript heap in use went from 21.8 MiB to 3.0 MiB. Six hidden canvases became zero. These are single-page measurements. They exclude native memory and other apps.

To check this in a running host, load `/wall#swarm` in a fresh tab and inspect requests over several updates. Expect `/api/swarm` and no `/wall.js`, `/api/live-only`, `/api/board` or `/cast.json`. Open the trial log, return to Watch, then check Archive and Watch again. A RAM limit shown by the scheduler reflects operating system pressure across the computer.

## Build and check

From this directory, use Python 3.10+ and Node.js 18+.

```sh
python3 -B build_pace.py
node --check pace.next.js
node --test score-test.cjs
```

[build_pace.py](build_pace.py) assembles the [viewer integration](strategy-base.js), [score](pace-score.js), [race summary and phases](pace.inc.js), [cards](pace-card.inc.js), CSS and two reference files. It writes `pace.next.js` and `pace.next.css` here. Running it leaves the installed dashboard unchanged. The tests check the recorded 72-minute reference, missing data, zero, bar lengths, count differences and threshold behavior.

The native host supplies its existing wall renderer, archive, live feed and Swarm tab. They are separate from these modules. The live feed provides arrays of active and recent runs. Each run has a game tick and a time-ordered `scale` array. Each observation has `minute`, `us` and `zaspar` fields. The two objects hold cumulative counts for the same game time. [record-scale.json](record-scale.json) contains the reference measurements and [verified-studies.json](verified-studies.json) identifies two from-start comparisons. The viewer has no control over game actions or scheduling.
