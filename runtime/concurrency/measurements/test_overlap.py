"""Checks for the JeHor-only follow-up. These run with the original test suite."""

import hashlib
import unittest
from datetime import timedelta
from pathlib import Path

if __package__:
    from . import overlap
else:
    import overlap


class ActiveWindow(unittest.TestCase):
    def test_frozen_tables(self):
        hashes = {
            "active.csv": "3a0d4ba96aa60c79785e308acc132be915ce5cf7f75677320bc73b6198308aa0",
            "active_starts.csv": "ed33026376d3c2444be42c2455b0e74ecfec2144922c162de9ad5889f3d8270c",
        }
        for name, expected in hashes.items():
            raw = Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected, name)

    def test_lineage_and_bounds(self):
        starts, frames = overlap.read_frames()
        self.assertEqual(len(frames), 152)
        self.assertEqual(set(starts), {f"J{i:02d}" for i in range(1, 21)})
        first, last = frames[0][0], frames[-1][0]
        self.assertEqual(first.isoformat(), "2026-12-23T15:00:40.469233-05:00")
        self.assertEqual(last.isoformat(), "2026-12-23T15:02:45.380147-05:00")
        self.assertEqual(sum(t < first for t in starts.values()), 5)
        self.assertEqual({swap for _, swap, _ in frames}, {0.0})
        self.assertAlmostEqual(max(sum(live.values()) for _, _, live in frames), 798.9)

    def test_live_time(self):
        _, frames = overlap.read_frames()
        seconds = overlap.durations(frames)
        self.assertAlmostEqual(sum(seconds.values()), 124.910914)
        self.assertEqual(max(seconds), 5)
        self.assertAlmostEqual(seconds[5], 2.556, places=3)
        high = sum(value for n, value in seconds.items() if n >= 3)
        self.assertAlmostEqual(high, 82.2404, places=4)
        self.assertAlmostEqual(100 * high / sum(seconds.values()), 65.84, places=2)

    def test_no_credit_across_gaps_or_after_final_reading(self):
        _, frames = overlap.read_frames()
        t, counter, games = frames[0]
        samples = [
            (t, counter, games),
            (t + timedelta(seconds=1), counter, {}),
            (t + timedelta(seconds=3), counter, games),
        ]
        self.assertEqual(overlap.durations(samples), {5: 1.0})
