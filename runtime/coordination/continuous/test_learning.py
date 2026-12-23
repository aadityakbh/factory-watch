"""In-memory receipt tests. No game process, filesystem fixtures, or network."""

import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import learning as lab
else:
    import learning as lab


def row(step, raw_tick, event="done", **fields):
    return (
        json.dumps(dict(step=step, raw_tick=raw_tick, event=event, **fields)) + "\n"
    ).encode()


class Observer(lab.Learner):
    def __init__(self):
        super().__init__(Path("checkpoint-test"))
        self.logs = {"route": b"", "flows": b""}
        self.starts = []

    def _open(self, stack, name):
        f = stack.enter_context(io.BytesIO(self.logs[name]))
        _, pos = self.offsets.setdefault(name, (1, 0))
        self.starts.append((name, pos))
        f.seek(pos)
        return f


class Learning(unittest.TestCase):
    def setUp(self):
        self.reader = Observer()
        self.meta = dict(save=lab.SAVE, last=1)
        self.status = dict(
            start_sha=lab.SAVE,
            id=self.reader.run.name,
            mode="continuous practice",
            state="running",
            last=1,
            verified_prefix_ticks=1,
        )
        self.ascent = dict(
            step=1, order_tick=752, launch_tick=754, silo=123, finished=True
        )
        self.data = {
            "from-start.json": self.status,
            "metadata.json": self.meta,
            "ascent.jsonl": self.ascent,
        }
        for p in [
            patch.object(lab, "document", lambda path: self.data[path.name]),
            patch.object(lab, "FLOW_START", 0),
        ]:
            p.start()
            self.addCleanup(p.stop)
        self.reader.logs["route"] = row(0, 751, tick=0, action="extract")
        self.reader.logs["flows"] = row(0, 751, acid=12, battery=0, blue=2, blue_used=0)

    def test_partial_flow_retries_no_double_count_and_no_future_leak(self):
        flow = self.reader.logs["flows"]
        self.reader.logs["flows"] = flow[:-1]
        self.assertEqual(self.reader.poll()["completedActions"], 0)
        self.reader.logs["flows"] = flow
        self.assertEqual(self.reader.poll()["completedActions"], 1)
        self.reader.logs["route"] += row(1, 752, "wait", tick=1, action="launch-rocket")
        self.reader.logs["flows"] += row(1, 752, "wait", acid=20, battery=1)
        self.assertNotIn("battery", self.reader.poll()["milestones"])
        self.assertIn(("flows", len(flow)), self.reader.starts)
        self.status["verified_prefix_ticks"] = 2
        report = self.reader.poll()
        self.assertEqual(report["milestones"]["acid"], dict(tick=751, step=0, value=12))
        self.assertEqual(report["milestones"]["battery"]["tick"], 752)
        self.assertEqual(report, self.reader.poll())

    def test_launch_needs_native_event_counter_and_completion(self):
        launch = dict(self.ascent, rockets=1)
        self.reader.logs["route"] += row(
            1, 755, tick=4, action="launch-rocket", launch=launch
        )
        self.reader.logs["flows"] += row(1, 755, rocket_parts=100, launched=1)
        self.status.update(
            verified_prefix_ticks=5, parts=100, launches=1, action=1, raw_tick=755
        )
        self.assertIsNone(self.reader.poll()["launch"])
        self.status.update(state="completed")
        observed = self.reader.poll()
        self.assertEqual(observed["launch"]["victoryTick"], 754)
        self.assertEqual(observed["launch"]["counterTick"], 755)
        self.assertNotIn(str(self.reader.run), json.dumps(observed))
        self.ascent["launch_tick"] = 756
        with self.assertRaises(ValueError):
            self.reader.poll()

    def test_checkpoint_and_mismatched_flow_rejected(self):
        self.meta.update(after_tick=100)
        with self.assertRaises(ValueError):
            self.reader.poll()
        del self.meta["after_tick"]
        self.reader.logs["flows"] = row(0, 752, acid=100)
        with self.assertRaises(ValueError):
            self.reader.poll()

    def test_verified_prefix_cannot_shrink(self):
        self.reader.poll()
        self.status["verified_prefix_ticks"] = 0
        with self.assertRaises(ValueError):
            self.reader.poll()

    def test_hypotheses_are_conditional_and_never_replace_receipts(self):
        branch = dict(tick=600000, counts=dict(acid=50, battery=0))
        first = dict(
            acid=dict(tick=450000, step=3010), battery=dict(tick=600832, step=4260)
        )
        (idea,) = lab.suggestions(first, branch)
        self.assertEqual(idea["metric"], "battery")
        self.assertEqual(idea["status"], "untested")
        self.assertEqual(idea["sourceStep"], 4260)
        self.assertEqual(idea["unseenOnBranch"], [])
        self.assertEqual(lab.suggestions({}, branch), [])
        branch["counts"]["battery"] = 1
        self.assertEqual(lab.suggestions(first, branch), [])
