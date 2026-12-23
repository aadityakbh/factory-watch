# Zaspar practice replay logs

**One complete game won. No speedrun record.** [Open the visual report](report.html) in a browser or start with [the launch timeline](continuous/timeline.csv). This snapshot covers the verified win, the six endings shown in Factory Watch, a later final-part experiment, and the accelerated opening search through the 1,613-test snapshot.

## What happened

One scripted engineer played from the initial practice save to the native Factorio victory event in one uninterrupted process. Earlier experiments informed the script. The test used the known Zaspar starting map migrated from 2.0.77 to Factorio 2.1.28. The controller and accelerated execution make this a practice result. The test establishes that the planned route worked on this map. It does not establish independent planning on an unseen map or eligibility for a human leaderboard.

| Clock | Result | Meaning |
| --- | ---: | --- |
| Bot game clock | **84:42:07** | Victory at tick 18,295,630, including the start sequence |
| Computer time | **49:38** | Time to run and verify the prepared sequence at about 102×. Planning, earlier attempts and learning are outside this clock. |
| Zaspar game clock | 1:58:32 | Victory in the 2.0.77 reference replay at tick 426,719. The bot took 82:43:35 longer in game. |
| [Zaspar published time](https://www.speedrun.com/factorio/runs/yvk04e8m) | 1:59:01 | Real time under the [Default Settings timing rules](https://www.speedrun.com/factorio?h=Default_Settings-2-x-x&rules=category&x=7dg85xp2-p85yzj0l.14o74req) |

## Which files answer my question?

| Question | Start here | Full archive |
| --- | --- | --- |
| Did the game finish? | [Game event](continuous/ascent.jsonl), [final receipt](continuous/last-action.json), [engine excerpt](continuous/engine-excerpt.txt) | `Continuous rocket evidence.zip` |
| How did it get there? | [Milestones](continuous/timeline.csv), [224 checkpoint boundaries](continuous/checkpoints.csv), [decision comparison](continuous/decision-audit.json) | `Continuous rocket evidence.zip` |
| Which of the six cards won? | [Panel results in screen order](endings/watch.csv) | `Six endings.zip` |
| What changed on the final part? | [Twenty later tests](endings/follow-up.csv) | `Final part trials.zip` |
| Did faster openings work? | [53 verified partial replays](openings/replays.csv), [test ledger](openings/tests.csv), [counts](openings/summary.json) | `Fast replay audit.zip` |

For later tests, see the [Advanced Oil comparison](search/README.md) and [minute samples](search/flow.csv). The two optional Advanced Oil log packets have their own [checker](search/check_flow.py) and are separate from the four archives below.

The compact copy includes the index, summaries and checks. The full copy adds the four ZIPs in `archives/`. The checkout keeps large ZIPs out of Git. Original saves, commercial game files, licensed media, the human recording and private controller settings are excluded. The files are evidence logs. Factorio cannot open them as a native replay.

## Verify offline

Extract the outer ZIP. In the directory containing this README, use Python 3.10 or newer. No package install, account or network access is needed.

```sh
python3 -B verify.py
# With the full bundle, leave the four archives zipped.
python3 -B verify.py --full
```

The quick check compares summary records, action boundaries and outcomes. The full check also reads the archive hashes, verifies every segment of the continuous decision log, checks all 115,465 completed actions against the plan and reconciles the silo inputs and victory. It checks the six endpoint logs, the follow-up control and the opening replay hashes. [Archive fingerprints](archives.json) detect changed files. These checks cannot establish the authorship of the files or reproduce each internal game variable.

## Reading the logs

1. In the continuous archive, `actor/route.lua` contains the plan. Read `game/route.jsonl` for the actual ordered outcomes. Join by zero-based `step`. Waiting and resizing can produce multiple lines per action. Count a completion only on `event=done`.
2. Use `raw_tick` for the map clock at 60 ticks per game second. The first controller decision is at tick 751. `game/decision.txt` has 18,294,968 tick decisions. The checker compares them against 224 cumulative hashes recorded during checkpoint tests. The final process loaded the initial save only once.
3. `game/flows.jsonl` records factory output and research. The silo received 1,000 processing units, 1,000 low-density structures and 1,000 rocket fuel. The launch request was at tick 18,294,468. The victory event at 18,295,630 still showed zero rockets. The counter reached one 88 ticks later. Both signals are required.
4. All six panels restarted from action 115,250 completed and 99 of 100 rocket parts. Panels 1 and 2 stopped after turret losses. Panels 3–5 tied for the earliest win. Panel 6 finished 61.83 game seconds later. These are **four successful endings of the same game**. The replays on the cards can still be showing earlier actions when the outcome badge is visible.
5. The later 20 tests include 17 successful endings, including repeats. Their control named `original` matches panel 4. Panel 1 is a different hand-wiring plan. Starting plastic sooner saved 55.38 game seconds in a repeatable final-part trial. The continuous win used the older order.
6. The opening ledger separates 1,256 completed plans, 357 stopped tests, 20 preflight skips and 25 excluded tests. A completed opening is a partial result. The 53 replays are a subset. The 34-minute and 94-minute routes are separate alternatives. The ledger covers every dispatched or skipped plan in this snapshot. Detailed traces in the opening archive cover the selected verified replays.

## Extending blue science to minute 94

All six initial tests waited too long to collect four blue science packs from one machine. Each of the six revised tests collected two at a time and finished its assigned actions. The selected plan ran from the original start in 94.21 real seconds. All 337,649 decisions matched across 25 segments. The bot made 128 blue packs, up from 76 at minute 81. Reported blue consumption stayed at 76. The log shows the deliveries, but no additional blue pack consumption yet. Battery research reached 95.35%. Only four electric drills were mining at the cutoff. This partial replay did not reach a launch.

## The next experiment

At minute 34, collecting fewer plates per stop while supplying fuel and science raised active drills from 15 to 43 of 66. Iron rose from 16,682 to 18,322. Zaspar had 32,581 iron at that time. The previous longer route still made 119 more circuits and 24 more steel at the same minute. Test the supply change against oil, blue science and actual research progress before adopting it. A faster opening needs a new continuous launch before it can replace the recorded finish.
