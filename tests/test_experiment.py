"""Replay checks and controls that do not depend on the CLI report."""

import json
import unittest
from pathlib import Path
from statistics import mean

from factorio_search.experiment import Replay, propose, replay, reward
from factorio_search.results import compare, summarize

DATA = Path(__file__).resolve().parents[1] / "runs" / "data"


class ExperimentTests(unittest.TestCase):
    positions: dict
    trials: list[dict]
    search: list[dict]
    result: Replay

    @classmethod
    def setUpClass(cls):
        cls.positions = json.loads((DATA / "stops.json").read_text(encoding="utf-8"))
        cls.trials = json.loads((DATA / "trials.json").read_text(encoding="utf-8"))
        cls.search = [row for row in cls.trials if row["group"] == "tree"]
        cls.result = replay(cls.positions, cls.trials)

    def test_original_search_is_reproducible(self):
        actual = self.result.first + self.result.second
        self.assertEqual(actual, tuple(tuple(row["route"]) for row in self.search))
        self.assertEqual(self.result.visits, 60_000)
        self.assertEqual(self.result.distinct_routes, 3_143)
        self.assertEqual(len(set(actual)), 12)

    def test_first_round_scores_saturate(self):
        self.assertEqual(self.result.scores, (0.999, 0.999, 0, 0.999, 0.999, 0))
        self.assertEqual(reward(self.search[0] | {"sulfur_held": 3}), 0)
        self.assertEqual(reward(self.search[0] | {"engines": 27}), 0)
        self.assertAlmostEqual(reward(self.search[-1]), 0.7162486363636362)

    def test_forked_batches_match_fresh_searches_from_geometry_and_feedback(self):
        result = self.result
        for scores, expected in (
            (result.scores, result.second),
            (None, result.no_updates),
            ((mean(result.scores),) * 6, result.equal_scores),
            (result.research_scores, result.research_routes),
        ):
            with self.subTest(scores=scores):
                self.assertEqual(propose(self.positions, scores), expected)

    def test_controls_exclude_tried_routes_and_preserve_diversity(self):
        for batch, expected in [
            (self.result.no_updates, 2),
            (self.result.equal_scores, 3),
        ]:
            self.assertEqual(len(set(batch) - set(self.result.second)), expected)
            self.assertFalse(set(batch) & set(self.result.first))
            self.assertEqual(len({r[:2] for r in batch}), 6)
            self.assertEqual(len({r[2:4] for r in batch}), 6)

    def test_bad_recording_cannot_drive_the_search(self):
        changed = self.search.copy()
        changed[0] = changed[0] | {"score": 0.2}
        with self.assertRaisesRegex(ValueError, "inconsistent score"):
            replay(self.positions, changed)
        changed = self.search.copy()
        changed[6], changed[7] = changed[7], changed[6]
        with self.assertRaisesRegex(ValueError, "Selected route differs"):
            replay(self.positions, changed)

    def test_research_feedback_keeps_the_same_routes(self):
        scores = self.result.research_scores
        self.assertGreater(scores[0], scores[3])
        self.assertEqual(scores[2], 0)
        self.assertEqual(self.result.research_routes, self.result.second)

    def test_comparison_requires_complete_unambiguous_game_results(self):
        controls = json.loads((DATA / "controls.json").read_text(encoding="utf-8"))
        measured = compare(self.result, self.trials, controls)
        self.assertEqual(measured, compare(self.result, self.trials, controls[::-1]))
        self.assertEqual(measured["research"], measured["recorded"])
        self.assertEqual(measured["recorded"]["completed"], 6)
        self.assertEqual(measured["no_updates"]["completed"], 6)
        # The only green-science difference is one extra pack across the batch.
        gain = (
            measured["recorded"]["mean_green_used"]
            - measured["no_updates"]["mean_green_used"]
        )
        self.assertAlmostEqual(gain, 1 / 6)
        self.assertEqual(
            measured["recorded"]["best_research_pct"],
            measured["no_updates"]["best_research_pct"],
        )
        for key, expected in (("no_updates", 2), ("equal_scores", 3)):
            ids = set(measured[key]["trial_ids"])
            self.assertEqual(len(ids), 6)
            self.assertEqual(
                len(ids - set(measured["recorded"]["trial_ids"])), expected
            )
        for changed in (controls[:-1], controls + controls[:1]):
            with self.assertRaises(ValueError):
                compare(self.result, self.trials, changed)

    def test_timeouts_stay_in_the_denominator(self):
        summary = summarize(self.search[:6])
        self.assertEqual((summary["completed"], summary["total"]), (4, 6))
        self.assertAlmostEqual(summary["mean_green_used"], 826)
        failed = summarize([self.search[2], self.search[5]])
        self.assertEqual(failed["completed"], 0)
        self.assertIsNone(failed["mean_research_pct"])

    def test_out_of_range_and_nonfinite_scores(self):
        for bad in (-0.01, 1.01, float("nan"), float("inf")):
            with self.assertRaisesRegex(ValueError, "scores"):
                propose(self.positions, (bad,) * 6)

    def test_wrong_number_of_scores(self):
        with self.assertRaisesRegex(ValueError, "6 feedback scores"):
            propose(self.positions, (1.0, 0.0))
