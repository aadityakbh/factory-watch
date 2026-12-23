"""Run with python3 -B -m unittest discover -s runtime/watch/live."""

import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import monitor
import watch_now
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

    def test_recording_reuse_and_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "traces").mkdir()
            (root / "checkpoint.json").write_text(
                '{"after_tick":1,"target_tick":2,"game_version":"a"}'
            )
            (root / "trials.json").write_text("[]")
            (root / "controls.json").write_text(
                '[{"name":"a","group":"control","state":"passed","route":[]}]'
            )
            trace = root / "traces/a.jsonl"
            trace.write_text('{"event":"measurement","tick":2,"iron":1}')
            with patch.object(watch_now, "DATA", root), ThreadPoolExecutor(4) as pool:
                results = list(pool.map(lambda _: monitor.recording_body(), range(8)))
                self.assertTrue(all(body is results[0] for body in results))
                replacement = root / "new"
                replacement.write_text(
                    trace.read_text().replace('"iron":1', '"iron":2')
                )
                stamp = trace.stat().st_mtime_ns
                os.utime(replacement, ns=(stamp, stamp))
                replacement.replace(trace)
                self.assertIn(b'"iron":2', monitor.recording_body())
                (root / "trials.json").write_text("[")
                with self.assertRaises(ValueError):
                    monitor.recording_body()

    def test_scheduler_freshness_and_partial_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            history = root / "supply-history.jsonl"
            row = dict(id="checkpoint-1", name="sample", state="started", start=1)
            history.write_text(json.dumps(row) + "\n")
            logs = root / "experiments" / row["id"] / "profile/script-output"
            logs.mkdir(parents=True)
            decisions = logs / "decision.txt"
            decisions.write_text("100 7 done -1 512 -768 0\n101 8 do")
            with patch.object(
                data.time, "time", return_value=decisions.stat().st_mtime + 1
            ) as clock:
                self.assertEqual(data.snapshot(root)["trials"][0][7], 851)
                clock.return_value += 16
                self.assertEqual(data.snapshot(root)["unconfirmed"], 1)
            finished = json.dumps(dict(row, state="passed"))
            with history.open("a") as f:
                f.write(finished[:-1])
                f.flush()
                self.assertFalse(
                    any(r[2] == "passed" for r in data.snapshot(root)["trials"])
                )
                f.write(finished[-1:] + "\n")
            self.assertEqual(data.snapshot(root)["trials"][0][2], "passed")
            history.rename(root / "old")
            history.write_text(finished.replace("checkpoint-1", "checkpoint-2") + "\n")
            self.assertEqual(
                [r[0] for r in data.snapshot(root)["trials"]], ["checkpoint-2"]
            )
            history.write_text("")
            self.assertEqual(data.snapshot(root)["trials"], [])
