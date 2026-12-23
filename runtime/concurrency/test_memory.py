import unittest
from dataclasses import replace
from unittest.mock import patch
from rehearsal_memory import Admission, Sample


class PressureTests(unittest.TestCase):
    def setUp(self):
        self.gate = Admission()
        self.start = Sample(0, 320, 3000, 1024, 1024, 1024, 18000)

    def warm(self):
        return [self.gate.observe(replace(self.start, at=i)) for i in range(14)]

    def test_warms_in_stages(self):
        self.assertEqual(self.warm(), [1] * 3 + [2] * 3 + [3] * 3 + [4] * 5)

    def test_each_guard_restarts_warmup(self):
        for key, val in [
            ("disk", 8000),
            ("idle", 100),
            ("file_backed", 1900),
            ("swap_in", 1048),
            ("swap_out", 1028),
            ("page_out", 1032),
            ("swap_in", 1),
        ]:
            self.warm()
            self.assertEqual(
                self.gate.observe(replace(self.start, at=14, **{key: val})), 1
            )
            self.assertEqual(self.gate.observe(replace(self.start, at=15)), 1)

    def test_sleep_or_missing_sample_fails_closed(self):
        self.warm()
        self.assertEqual(self.gate.observe(replace(self.start, at=20)), 1)
        self.warm()
        with patch("rehearsal_memory.sample", side_effect=OSError()):
            self.assertEqual(self.gate.read(), 1)
        self.assertEqual(self.gate.observe(replace(self.start, at=14)), 1)

    def test_staggered_recovery_needs_fresh_headroom(self):
        self.start = replace(self.start, file_backed=3200)
        self.warm()
        with patch("rehearsal_memory.time.monotonic", return_value=13.1):
            self.assertEqual(
                [self.gate.recovery_limit(x) for x in (7, 8, 11, 14, 17)],
                [0, 1, 2, 3, 4],
            )
        with patch("rehearsal_memory.time.monotonic", return_value=19.0):
            self.assertEqual(self.gate.recovery_limit(17), 1)
        self.gate.reset()
        self.assertEqual(self.gate.recovery_limit(17), 1)
        self.assertEqual(self.gate.recovery_limit(21), 2)

    def test_severe_writes_preserve_brake_and_cached_result(self):
        with (
            patch("rehearsal_memory.time.monotonic", return_value=1.01),
            patch(
                "rehearsal_memory.sample",
                side_effect=[self.start, replace(self.start, at=1, swap_out=1060)],
            ) as probe,
        ):
            self.assertEqual(self.gate.read(), 1)
            self.assertEqual(self.gate.read(), 0)
            self.assertEqual(self.gate.read(), 0)
            self.assertEqual(probe.call_count, 2)
            self.assertEqual(self.gate.recovery_limit(12), 1)
