"""Run with python3 -B -m unittest discover -s runtime/watch/live."""

import json
import tempfile
import unittest
from pathlib import Path

from swarm import data
from watch_now import recorded, snapshot


class WatchTest(unittest.TestCase):
    def test_recorded(self):
        wall = recorded()
        self.assertEqual(wall["mode"], "recorded")
        trials = [trial for batch in wall["batches"].values() for trial in batch]
        self.assertEqual(len({t["name"] for t in trials}), 29)
        self.assertEqual(sum(t["state"] == "passed" for t in trials), 22)
        for trial in trials:
            ticks = [e["tick"] for e in trial["events"]]
            self.assertTrue(wall["start"] < ticks[0] <= ticks[-1] <= wall["target"])
            self.assertEqual(ticks, sorted(ticks))
            if trial["state"] == "passed":
                self.assertEqual(trial["measurement"]["tick"], wall["target"])
            else:
                self.assertIsNone(trial["measurement"])
                self.assertEqual(trial["events"][-1]["phase"], "blocked")

    def test_explicit_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp).resolve()
            logs = run / "profile/script-output"
            logs.mkdir(parents=True)
            (logs / "decision.txt").write_text("100 7 done -1 512 -768 0\n")
            (logs / "supply.jsonl").write_text(
                '{"tick":850,"iron":7,"other":"private"}\n{"tick":'
            )
            (logs / "gates.jsonl").write_text('{"tick":849,"blue":10}\n')
            wall = snapshot([run])
            self.assertEqual(wall["mode"], "folders")
            self.assertNotIn("batches", wall)
            (lane,) = wall["lanes"]
            self.assertEqual((lane["tick"], lane["coords"]), (851, [2, -3]))
            self.assertEqual(lane["stats"], {"Iron": 7})
            self.assertNotIn("private", json.dumps(wall))

    def test_scheduler(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            history = root / "supply-history.jsonl"
            row = dict(id="checkpoint-test", name="trial", start=1, minutes=68)
            history.write_text(json.dumps(dict(row, state="started")) + "\n")
            self.assertEqual(data.snapshot(root)["unconfirmed"], 1)
            with history.open("a") as f:
                f.write(
                    json.dumps(dict(row, state="cut", reason="short:engine-unit:6/12"))
                    + "\n"
                )
            ledger = data.snapshot(root)
            self.assertEqual(ledger["mode"], "scheduler")
            self.assertEqual(ledger["report"], {})
            (trial,) = ledger["trials"]
            self.assertEqual((trial[2], trial[9]), ("cut", "short:engine-unit:6/12"))
