import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cast_summary as cast


class CastTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(cast._read.cache_clear)
        self.path = Path(temp.name) / "cast.json"
        self.practice = dict(fromStart=dict(state="completed", queue=dict(tests=14, secret="omit")),
                             finish=dict(launches=1, parts=100, gameTick=500))
        self.reference = dict(name="Zaspar", verified=True, tick=450)
        self.write()

    def write(self):
        data = dict(strategy=dict(practiceScore=self.practice, playback=self.reference))
        staged = self.path.with_suffix(".tmp")
        staged.write_text(json.dumps(data))
        staged.replace(self.path)

    def test_one_parse_per_revision_and_detached_results(self):
        with patch("cast_summary.json.loads", wraps=json.loads) as loads:
            cast.cast_summary(self.path)["runs"]["tests"] = 0
            self.assertEqual(cast.cast_summary(self.path),
                             dict(runs=dict(tests=14), finishTick=500, benchmarkTick=450))
            self.assertEqual(loads.call_count, 1)
            self.reference["tick"] = 410
            self.write()
            self.assertEqual(cast.cast_summary(self.path)["benchmarkTick"], 410)
            self.assertEqual(loads.call_count, 2)

    def test_no_unverified_or_stale_counters(self):
        cast.cast_summary(self.path)
        self.reference["verified"] = False
        self.practice["finish"]["launches"] = 0
        self.write()
        self.assertEqual(cast.cast_summary(self.path), dict(runs=dict(tests=14)))
        self.path.write_text("{")
        self.assertEqual(cast.cast_summary(self.path), {})
        self.path.unlink()
        self.assertEqual(cast.cast_summary(self.path), {})
