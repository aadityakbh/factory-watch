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
