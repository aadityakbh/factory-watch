"""Exercise the real viewer's timing and replacement behavior without a game."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import swarm_hook as hook


class FeedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve() / "data.py"
        self.path.write_text("counter = 0\ndef snapshot():\n global counter\n counter += 1\n return {'serial': counter}\n")
        self.addCleanup(setattr, hook, "_last", None)
        self.addCleanup(setattr, hook, "_cached", None)

    def test_share_a_burst_then_collect_new_reading(self):
        with patch("swarm_hook.time.monotonic", side_effect=[1, 1.2, 1.6]):
            first = hook._snapshot(self.path)
            self.assertIs(hook._snapshot(self.path), first)
            self.assertEqual(json.loads(hook._snapshot(self.path)), {"serial": 2})

    def test_slow_initial_load_shares_only_requests_arriving_together(self):
        from threading import Lock
        from concurrent.futures import ThreadPoolExecutor
        gate = Lock()
        from threading import Barrier
        arrival = Barrier(2, timeout=3)
        def simultaneous():
            arrival.wait()
            return 1
        with patch.object(hook, "_lock", gate), patch("swarm_hook.time.monotonic", simultaneous):
            with ThreadPoolExecutor(max_workers=2) as jobs:
                a, b = jobs.map(hook._snapshot, (self.path, self.path))
        self.assertIs(a, b)
        with patch("swarm_hook.time.monotonic", return_value=3):
            self.assertEqual(json.loads(hook._snapshot(self.path)), {"serial": 2})

    def test_replacement_during_burst_discards_old_reading(self):
        hook._snapshot(self.path)
        self.path.write_text("def snapshot(): return None\n")
        self.assertIsNone(hook._snapshot(self.path))

    def test_both_swarm_counts_exclude_old_batches_and_games_already_started(self):
        queue = [
            dict(batch="1", updated=88, queued=["old"]),
            dict(batch="2", updated=99, queued=["started", "later"]),
            dict(batch="3", updated=104, queued=["future"]),
        ]
        games = [dict(batch="2", name="started")]
        original = dict(pulse=dict(queue=queue, games=games, observed=100, queued=4), queued=4)
        result = hook._current_queue(original)
        self.assertEqual(result["queued"], 1)
        self.assertEqual(result["pulse"]["queued"], 1)
        self.assertEqual(result["pulse"]["queue"], [dict(batch="2", updated=99, queued=["later"])])
        self.assertEqual(original["pulse"]["queue"][1]["queued"], ["started", "later"])
        self.assertEqual(result["pulse"]["games"], games)
