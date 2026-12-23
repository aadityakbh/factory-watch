"""Integrity and arithmetic checks for the frozen, anonymized samples."""

import hashlib
import unittest
from collections import Counter
from types import SimpleNamespace

if __package__:
    from . import measure as m
else:
    import measure as m


class Measurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jobs = m.trials()
        cls.windows = m.samples()
        cls.obs, cls.counts, cls.jehor, cls.peak, cls.swap = m.host(
            cls.windows, cls.jobs
        )
        cls.groups, cls.excluded = m.compare(cls.jobs, cls.obs)

    def test_frozen_inputs(self):
        hashes = {
            "host.csv": "c8e0705ec98340852255839a1c8d3ef5eb99528a15dc83b06e70928febf2884e",
            "trials.csv": "50c03c4ed4b558036d349145663bee2205946e9c9027c3892ea72506fc25d4ef",
            "webkit.csv": "304183c2a3bdbc93d3b801ff259940713d86406c8789fcc81269d9643889071a",
        }
        for name, expected in hashes.items():
            raw = (m.ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected, name)
        seen = set().union(*(sample.games for sample in self.obs))
        self.assertTrue(set(self.jobs) <= seen)
        for engine in seen:
            self.assertRegex(engine, r"^E[0-9]{3}$")

    def test_clip_and_skip_long_gaps(self):
        samples = [m.Sample(t, 0, 0, {}) for t in (-250_000, 750_000, 3_000_000)]
        spans = list(m.spans(samples, 0, 2 * m.SECOND))
        self.assertEqual(spans, [(samples[0], 0.25), (samples[1], 0.5)])

    def test_nonoverlapping_windows(self):
        self.assertEqual(len({s.time for s in self.obs}), 1228)
        self.assertEqual(len(self.obs), 1228)
        self.assertAlmostEqual(sum(self.counts[0].values()), 480)
        self.assertAlmostEqual(sum(self.counts[1].values()), 475.318849, places=5)
        self.assertAlmostEqual(sum(self.jehor.values()), 955.318849, places=5)
        self.assertEqual(self.swap, [442.484375, 0])
        for a, b in zip(self.obs, self.obs[1:]):
            if a.swap != b.swap:
                self.assertFalse(a.games or b.games)

    def test_six_matching_processes(self):
        peaks = [s for s in self.obs if m.observed_games(s, self.jobs) == 6]
        self.assertEqual(len(peaks), 2)
        self.assertEqual(set(peaks[0].games), set(peaks[1].games))
        self.assertEqual(max(self.peak), 6)
        self.assertAlmostEqual(self.peak[6], 947.5)
        self.assertEqual(
            [round(self.jehor[n], 1) for n in (3, 4, 6)], [25.8, 17.5, 1.6]
        )

    def test_nested_and_adjacent_runs(self):
        jobs = [
            SimpleNamespace(start=a * m.SECOND, end=b * m.SECOND)
            for a, b in ((1, 2), (0, 7), (6, 8), (8, 10))
        ]
        self.assertEqual(
            [(len(group), wall) for group, wall in m.episodes(jobs)], [(3, 8), (1, 2)]
        )

    def test_coverage_and_no_duplicate_credit(self):
        outcomes = Counter(j.outcome for j in self.jobs.values())
        self.assertEqual(outcomes, {"passed": 74, "cut": 29, "partial": 3})
        common = [
            j for j in self.jobs.values() if j.selected and j.outcome != "partial"
        ]
        self.assertEqual(Counter(j.outcome for j in common), {"passed": 39, "cut": 17})
        self.assertEqual(
            self.excluded, {"unconfirmed overlap": 4, "other workloads": 8}
        )
        used = [
            j for group in self.groups.values() for batch, _ in group for j in batch
        ]
        self.assertEqual(len(used), 44)
        self.assertEqual(len({j.engine for j in used}), len(used))
        for j in used:
            expected = (j.target * 3600 - 39629) / 60 if j.outcome == "passed" else 0
            self.assertAlmostEqual(j.game_seconds, expected)
            self.assertLessEqual(j.action_seconds, j.game_seconds)

    def test_pooled_and_trimmed_rates(self):
        self.assertEqual(
            [round(m.rate(self.groups[k]), 1) for k in range(1, 5)],
            [86.6, 186.7, 82.0, 78.9],
        )
        solo, pair = [m.matched(self.groups[n], n) for n in (1, 2)]
        self.assertEqual((solo[0], pair[0]), (7, 5))
        self.assertAlmostEqual(pair[1] / solo[1], 1.53, places=2)
        self.assertAlmostEqual(pair[2] / solo[2], 1.47, places=2)

    def test_browser_session_boundaries(self):
        web = m.webkit()
        for kind, order, expected in (
            ("fresh", "VHHVHVVH", [390.2, 319.2, 70.9]),
            ("toggle", "VHVHHVHV", [437.1, 423.1, 14.0]),
        ):
            self.assertEqual("".join(mode for _, mode, _ in web[kind]), order)
            self.assertEqual([round(x, 1) for x in m.contrasts(web[kind])], expected)
        self.assertEqual([s for s, _, _ in web["fresh"]], list(range(1, 9)))
        self.assertEqual([s for s, _, _ in web["toggle"]], [1] * 4 + [2] * 4)


if __name__ == "__main__":
    unittest.main()
