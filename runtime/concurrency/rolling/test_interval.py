"""Pure generator tests, no scheduler or game imports."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import interval as trial
else:
    import interval as trial


def key(plan):
    data = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in plan)
    return sha256(data.encode()).hexdigest()


def orders(plan):
    return Counter(json.dumps(dict(r, step=0), sort_keys=True) for r in plan)


class Interval(unittest.TestCase):
    def test_score_guards_and_clock(self):
        result = dict(
            id="case",
            checkpoint=trial.CHECKPOINT,
            state="passed",
            step=6335,
            last_tick=243665,
            minute=68,
            measured=dict(iron=300, circuits=200, copper=100),
        )
        meta = dict(
            parent=trial.CHECKPOINT, checkpoint=trial.SAVE, after_tick=192396, last=6335
        )
        tail = dict(event="done", step=6335, raw_tick=243665)
        rows = dict(
            supply={68: result["measured"]},
            gates={
                63: dict(blue=64),
                65: dict(blue=100, blueUsed=87),
                68: dict(blue=136, blueUsed=129, steelMade=90, greenUsed=500),
            },
            **{
                "progress-items": {
                    63: dict(blueUsed=51),
                    65: dict(blueUsed=87),
                    68: dict(blueUsed=129),
                }
            },
        )
        with (
            patch.object(
                trial,
                "read",
                side_effect=lambda p: meta if p.name == "metadata.json" else result,
            ),
            patch.object(trial, "last", return_value=tail),
            patch.object(trial, "samples", side_effect=lambda _, name, __: rows[name]),
        ):
            initial = trial.score("case")
            self.assertEqual(initial, (1, 129, 136, 87, 51, 500, 200, 90, 300, 100))
            rows["gates"][68].update(blue=134, blueUsed=131)
            rows["progress-items"][68]["blueUsed"] = 131
            self.assertLess(trial.score("case"), initial)
            rows["gates"][68]["blue"] = 136
            self.assertGreater(trial.score("case"), initial)
            for doc, edits in [
                (result, dict(state="cut")),
                (result, dict(minute=69)),
                (tail, dict(raw_tick=243664)),
                (meta, dict(checkpoint="other")),
                (rows["gates"][65], dict(blueUsed=90)),
            ]:
                with (
                    self.subTest(edits=edits),
                    patch.dict(doc, edits),
                    self.assertRaises(ValueError),
                ):
                    trial.score("case")

    def test_real_control_and_all_promotions(self):
        if not os.environ.get("SPRINT"):
            self.skipTest("Set SPRINT to check external game evidence")
        sprint = Path(os.environ["SPRINT"])
        folder = trial.control(sprint)
        if not folder.exists():
            self.skipTest("Set SPRINT to the local scheduler folder for real evidence")
        base = list(map(json.loads, (folder / "plan.jsonl").read_bytes().splitlines()))
        self.assertEqual(key(base), trial.PLAN)
        self.assertEqual(trial.score(folder), trial.BASELINE)
        ref = orders(base)
        seen = set()
        first = list(trial.candidates(sprint))
        self.assertEqual(len(first), 3)
        for candidate in first:
            follow = list(trial.candidates(sprint, parent=candidate["plan"]))
            self.assertEqual(len(follow), 3)
            for row in [candidate, *follow]:
                plan = row["plan"]
                self.assertEqual(plan[:5413], base[:5413])
                self.assertEqual([r["step"] for r in plan], list(range(6336)))
                self.assertEqual(orders(plan), ref)
                self.assertEqual(row["cp"].name, trial.CHECKPOINT)
                self.assertEqual(row["minutes"], 68)
                first_step = int(row["name"].split("-")[1])
                trip = plan[first_step : first_step + 16]
                self.assertEqual(orders(trip), orders(base[6071:6087]))
                for action in ("insert", "extract"):
                    self.assertEqual(
                        sum(
                            r["request"]["count"] for r in trip if r["action"] == action
                        ),
                        12,
                    )
                seen.add(key(plan))
        self.assertEqual(len(seen), 12)
        self.assertEqual(list(trial.candidates(sprint, parent=follow[-1]["plan"])), [])
        with self.assertRaises(ValueError):
            list(trial.candidates(sprint, parent=base[:5400]))


if __name__ == "__main__":
    unittest.main()
