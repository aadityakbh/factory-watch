import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from queue_reports import MAX_BYTES, fresh_reports, pending


class Reports(unittest.TestCase):
    now = 1700000000

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.directory = self.root / "pending"
        self.directory.mkdir()

    def report(self, filename, age=1, **fields):
        doc = dict(pid=os.getpid(), batch=filename, queued=["ore"], running={})
        file = self.directory / (filename + ".json")
        file.write_text(json.dumps({**doc, **fields}))
        os.utime(file, (self.now - age,) * 2)
        return file

    def read(self):
        return fresh_reports(self.root, self.now)

    def test_expired_or_future_reports_with_reused_pid(self):
        for name, age in [("old", 12), ("before-reboot", 600), ("future", -3)]:
            self.report(name, age, capacity=0)
        self.assertEqual(self.read(), [])
        self.assertEqual(pending(self.read()), (0, []))
        self.report("just-written", -2)
        self.assertEqual(pending(self.read()), (1, ["ore"]))

    def test_capacity_and_count_use_the_same_report(self):
        self.report("batch", capacity=0, queued=["mine", "refuel"])
        snapshot = self.read()
        self.report("batch", capacity=2, queued=[])
        self.assertEqual(snapshot[0][1]["capacity"], 0)
        self.assertEqual(pending(snapshot), (2, ["mine", "refuel"]))
        self.assertEqual(pending(self.read()), (0, []))

    def test_filter_running_and_repeated_batches_and_preview_names(self):
        for name in ["a", "b"]:
            self.report(name, batch="one", queued=["mine", "a", "b", "/private", "c", "d"],
                        running={"mine": 9})
        self.assertEqual(pending(self.read()), (5, ["a", "b", "c"]))

    def test_ignore_dead_process_oversize_and_link(self):
        self.report("dead", pid=-1)
        self.report("oversize", text="x" * MAX_BYTES)
        saved = self.report("source").rename(self.root / "other.json")
        (self.directory / "link.json").symlink_to(saved)
        self.assertEqual(self.read(), [])

    def test_writer_is_distinct_from_games_and_expires_even_after_a_copy(self):
        from queue_reports import save_activity
        folder = self.directory / "writers"
        folder.mkdir()
        file = folder / f"{os.getpid()}.json"
        for state, expected in [
            ("saving", "Saving game progress"), ("checking", "Checking a saved game"),
            ("waiting", "Save waiting for a slot"), ("hold", "Save waiting for memory"),
            ("unknown", None),
        ]:
            file.write_text(json.dumps(dict(pid=os.getpid(), updated=self.now - 25, state=state)))
            os.utime(file, (self.now - 25,) * 2)
            self.assertEqual(save_activity(self.root, self.now), expected)
            self.assertEqual(pending(self.read()), (0, []))
        file.write_text(json.dumps(dict(pid=os.getpid(), updated=self.now - 1800, state="saving")))
        os.utime(file, (self.now,) * 2)
        self.assertIsNone(save_activity(self.root, self.now))
        file.write_text(json.dumps(dict(pid=os.getpid(), updated=self.now, state="saving")))
        os.utime(file, (self.now,) * 2)
        file.rename(folder / "wrong.json")
        self.assertIsNone(save_activity(self.root, self.now))
