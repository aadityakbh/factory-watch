# Factory Watch desktop cards

These are the Watch modules used by the installed six-slot desktop display. For a standalone viewer that runs from this checkout, use the [portable monitor](../live/README.md). It includes the 29 recorded trials.

## Watch the current game

Open `/wall#live-chat` on the installed host. Running games take the first slots. Completed attempts and recordings can fill the rest. The live count excludes recordings and queued plans. A hold on new starts still allows games in progress to finish.

| Sidebar tab | What it tells you |
| --- | --- |
| **Live chat** | How close the selected route is to [JeHor’s Any% run](https://www.speedrun.com/factorio/runs/y8ovjjwm), what changed across verified replays and what the team will test next. The messages are strategy notes deliberately published for Watch. |
| **Team** | Who owns each route and which games are running or queued. Open `/wall#team` to check the start limit and the share of recent wall time spent idle, running one game or running two or more. Expand a route for its latest result and the next test. |
| **Game log** | The current game clock, waiting plans, action notes and recent results. Interrupted attempts are unscored. Expand **Recent replays** here or in Live chat to watch up to three recent attempts. |

**Read the research gap separately from launch progress.** At minute 102 the [third eastern replay](../../../runs/replays/east/README.md) had used 640 blue packs and made no rocket parts. JeHor had used 2,987 packs and made 91 parts. With a baseline of 432 packs, the improvement was 208 out of an initial gap of 2,555. That closes 8.1% of the blue science gap. It cannot predict a finish time. The three archived eastern routes used the earlier practice map. Games starting on JeHor’s map form a separate experiment.

**Read Team in real time.** The activity bar measures elapsed seconds. A minute with three simultaneous games adds one minute to the “2+ games” section. The peak is the most games running together at any instant in the reporting window. A completed plan can end at its assigned clock without winning. Median simulation speed uses game seconds advanced per real second on completed plans in the last hour. It excludes queue time and play skipped by loading a save.

[Team](team-view.inc.js) checks running and queued names against the current feed. The [agent report](agent_feed.py) expires after 45 seconds. When it expires, the game cards and log can still update independently. The host supplies `agentView.strategy` and `agentView.operations` on `/api/live-only`. [Live chat](watch-chat.inc.js) shows only strategy messages tagged `race`. The separate log combines [public board entries](board_feed.py), [ideas linked to experiments](idea_feed.py) and automatic game results. None of these views can issue game orders.

## Read a card

**JeHor map.** Each card lines up cumulative iron plates produced, gears produced and red science consumed at the same completed two-minute reading. A dash means missing evidence. A zero is a measured count. The game clock can be ahead of the comparison clock. Clicking a phase shows the first two-minute sample with positive output or consumption, which gives an upper bound on its timing. The highlighted phase estimates the factory’s next task.

**Older practice map.** The comparison below applies where there is a recorded split. Those split times retain the identity of the reference runner.

**Split** labels the last comparable action. An early stop reports the resource problem or the game clock limit. A memory cooldown affects new starts. It does not imply a running game has stopped. Linked games can show a scout or the count of shared actions executed.

**Place electric drill #25** shows when each player placed that drill. If we placed it at 16:31 and Zaspar did at 15:41, the card reads **50s behind (5.3%)**. The gap applies to that action alone. A faster drill placement can still lead to a slower rocket launch.

- The two bars share one scale. A shorter bar means less time. The [score](pace-score.js) divides the time difference by the named player’s time for that action. It uses the original game clock even for resumed runs. The clocks round to seconds. Green means earlier or even, amber up to 10% later, orange up to 25% later, and coral beyond that. Stopped games have gray comparisons.
- An **≈** marks the first recorded sample past a production or research threshold. The actual crossing happened between observations. **Order unclear** means the intervals overlap. A missing reference leaves the comparison blank.
- The five steps show the current task, from drills through launch. Select a step for the reference target. Each step takes a different amount of time.
- **Now** shows the player's activity. **Last** shows the most recent completed action. An early stop shows its reason. Completed late tests show actual packs used, packs made if none have been consumed, or physical rocket parts once production begins. These values come from the latest in-segment observation within one game minute. See the log for the final move. **From save** means the player loaded a save. **Verified from start** means an independent run from the opening matched the recorded logs.
- Choose a replay speed to review recent observations. The comparison follows the replay cursor. If a live game takes the front position, your replay keeps its clock, speed and pause state as it moves. Each replay uses one of the six slots. Six live games take priority over all recordings. **Follow** releases the slot and returns to current results. Select the comparison or **Log** for the full move, earlier splits and grades.

**Research** replaces the last timed split when labs have used purple or yellow packs. The card shows the current technology’s progress from the game and the fraction of labs working at the latest sample. The pack count is cumulative for the game. A lab can consume a pack before it finishes the corresponding research unit. For example, a run at minute 366 had used 245 purple packs while Productivity Module 3 was 81.5% complete. That technology requires 300 units. Open **Log** to see the earlier timed comparison. During a replay, the card only uses splits available at the playback clock.

**Rocket silo** shows the percentage of silo research complete and how many yellow packs the labs have consumed across the game. The game reports these separately. A lab can take its next pack before completing its current work. **Log** lists rocket fuel made and rocket parts assembled out of 100. Only a recorded launch counts as a win.

**Game log** compares production with JeHor when a sample exists at the same game minute. Green and blue science splits use the first complete two-minute interval that reached the required quantity. The original Zaspar comparison remains available for placements, historical studies and splits without a JeHor sample. Look for the name beside the second bar.

Earlier cards follow drill placements and then green and blue pack use. An early chemical plant can reflect a different build order. **Log** keeps the individual times and measures seconds gained or lost between matching placements. See the [action analysis and controlled tests](../../coordination/continuous/README.md).

If a full replay is active, its card shows the game clock, real elapsed time, average simulation speed, moves and physical rocket parts. Playback controls affect the viewer only. A deliberately retired replay leaves the grid and keeps its matched observations in Team Review.

## Read the header

**Live games** separates running games from recent results. Watch fills the remaining slots with past runs. The circular arrow replays recorded actions. Pausing a view only freezes its display. **Queued** counts requested games that have yet to start. **New starts held** gives the reason the scheduler is waiting. **Queue empty** means there are no running games and no queued plans. Between games the header and Game log also show when a saved game is being written or checked, or a save is waiting for a slot or memory. Those operations are counted separately from games.

**Rocket parts** shows the verified count from the original map at the indicated game minute. When two verified replays reach minute 102, the header shows the selected run at that common minute. Open **Live chat → Compare replays at 102 min** for the parts, science use, plates, circuits and active drills in both runs. The larger value in each row is bold. An improvement in just one row cannot establish a faster launch. The plan row shows the next objective and its owners. Open that row for the working route, the parent that has been replayed from the start, and the current obstacle. A newly submitted idea or a test from a save cannot raise the verified count. Without plan data the cell shows completed tests in the last hour.

**JeHor · real time** shows the 1:42:41 benchmark from the published run. **Wins vs JeHor · game** counts verified full games that finished before the reference victory save at tick 369,616. The two clocks measure different things. An accelerated game does not establish a real-time record or eligibility. A dash means insufficient evidence. If several wins are logged and only the fastest time is known, Watch shows a lower bound. **Practice wins** counts distinct verified runs from the opening. The clock is the fastest game time to hundredths of a second. Select it for the archived [victory event, final rocket receipt and decision audit](../../../runs/wins/README.md).

**Team review → How the teams share actions** requests the latest verified example of one route extending another from the same save. Running games execute fixed plans. The scheduler can use completed results to reorder queued alternatives. A changed order only establishes which plan ran next when a matching start is recorded.

**Low RAM** shows an estimated capacity for new starts. Already running games can finish above the estimate. A quiet queue can leave all six cards showing recent results. The active count comes from recorded running processes.

The [synchronized decision demo](../../coordination/README.md) checks one possible next order against two recorded game histories. It runs offline. No live game receives that order.

## Memory and live updates

[queue_reports.py](queue_reports.py) reads waiting names, counts and capacity from the same scheduler reports. Reports expire after 12 seconds. A surviving file from an old process cannot indefinitely keep the queue active. A save process reports on state changes. Watch checks the process ID and expires its report after 30 minutes. The [Swarm endpoint](swarm_hook.py) applies the same time window to its list of waiting games. It uses one count for that list and the summary, excluding games already running.

[cast_summary.py](cast_summary.py) retains the counters needed by Watch until the source file changes. When multiple Swarm requests arrive within 450 milliseconds, the viewer shares the encoded response from the first request. The next request outside that window gets a new reading. The installed server passes the Swarm source directory to `swarm_hook.serve(request, key, root)`. The offline tests use temporary files.

The desktop loads the analytics script and stylesheet only on `#swarm`. The Watch page makes one data request for shared actions when you expand that section in Team review. That page reads the scheduler's own game clocks and recent trials from `/api/swarm`. The heavy game renderer and its background requests run on Watch or Archive. Switching back starts a fresh view at the latest sample. The viewer never pauses a running game.

On the same Mac, a short Chromium test of the two page versions received eight analytics responses each. After garbage collection, JavaScript heap in use went from 21.8 MiB to 3.0 MiB. Six hidden canvases became zero. These are single-page measurements. They exclude native memory and other apps.

To check this in a running host, load `/wall#swarm` in a fresh tab and inspect requests over several updates. Expect `/api/swarm` and no `/wall.js`, `/api/live-only`, `/api/board` or `/cast.json`. Open the trial log, return to Watch, then check Archive and Watch again. A RAM limit shown by the scheduler reflects operating system pressure across the computer.

## Build and check

From this directory, use Python 3.10+ and Node.js 18+.

```sh
python3 -B build_pace.py
node --check pace.next.js
node --test score-test.cjs header-test.cjs team-test.cjs
python3 -B -m unittest discover
```

[build_pace.py](build_pace.py) assembles the [viewer integration](strategy-base.js), [score](pace-score.js), [race summary and phases](pace.inc.js), [cards](pace-card.inc.js), [chat](watch-chat.inc.js), [team report](team-view.inc.js), CSS and two reference files. It writes `pace.next.js` and `pace.next.css` here. Running it leaves the installed dashboard unchanged. The tests cover placement timing, sample intervals, replay boundaries, stale team reports, distinct replay plans and the research gap calculation.

The installed host supplies the map renderer, archive, live feed and Swarm tab. The feed separates active and recent runs. A run carries an absolute game tick, a trial ID when known and a time-ordered `splits` array. Each split contains a label and two absolute ticks, `us` and `ref`. Sampled thresholds can also supply `approx`, `usFrom` and `refFrom` to mark the two observation windows. A site records its x and y coordinates, building type and placement step. The log uses the `scale` array for same-minute counts. [jehor-scale.json](jehor-scale.json) holds 51 two-minute samples through minute 102, including plates, gears, drills made, processors, science use and rocket parts. [import_jehor.py](import_jehor.py) regenerates them from the separate record-flow items CSV. [record-scale.json](record-scale.json) preserves the previous Zaspar measurements and [verified-studies.json](verified-studies.json) identifies two from-start comparisons. The viewer has no control over game actions or scheduling.
