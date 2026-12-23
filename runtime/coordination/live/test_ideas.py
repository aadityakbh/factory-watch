import json
import unittest

from ideas import propose


def sample(iron, copper, green=36):
    return dict(iron=iron, copper=copper, greenUsed=green)


class Ideas(unittest.TestCase):
    def setUp(self):
        self.results = dict(
            power=sample(9256, 2149),
            copper=sample(9256, 2675),
            iron=sample(10440, 2149),
            both=sample(10440, 2675),
        )

    def test_mix24_uses_the_smaller_gain(self):
        result = propose(self.results)
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertEqual(result["status"], "ready")
        self.assertEqual(
            result["plan"], dict(copper=True, iron=True, copperFuel=7, ironFuel=8)
        )
        evidence = result["evidence"]
        self.assertEqual(evidence["plateGains"], dict(iron=1184, copper=526))
        self.assertEqual(evidence["minimumGreenUsed"], 36)
        self.assertEqual(evidence["coalSavedIfCompleted"], 6)

    def test_control_changes_the_next_trial(self):
        self.results["copper"]["iron"] = 10400
        result = propose(self.results)
        self.assertEqual(result["evidence"]["plateGains"]["iron"], 40)
        self.assertEqual(result["plan"]["ironFuel"], 7)
        self.assertEqual(result["plan"]["copperFuel"], 8)
        self.assertEqual(result["evidence"]["coalSavedIfCompleted"], 38)

    def test_sparse_controls_mark_joint_evidence(self):
        del self.results["iron"]
        del self.results["copper"]
        result = propose(self.results)
        self.assertEqual(result["status"], "ready")
        self.assertFalse(result["evidence"]["matchedControls"])
        self.assertIn("joint gains only", result["reason"])

    def test_green_regression_against_any_control_blocks_trial(self):
        for name in ("power", "iron", "copper"):
            with self.subTest(name=name):
                result = propose(self.results | {name: sample(9256, 2149, 37)})
                self.assertEqual(result["status"], "insufficient")
                self.assertNotIn("plan", result)

    def test_invalid_or_unsupported_comparisons_abstain(self):
        for rows in (
            {},
            {"power": self.results["power"]},
            {"both": self.results["both"]},
            self.results | {"both": sample(10440, 2675, True)},
            self.results | {"both": sample(10440, 2149)},
            self.results | {"copper": sample(10440, 2675)},
            self.results | {"power": {"iron": 1}},
        ):
            with self.subTest(rows=rows):
                result = propose(rows)
                self.assertEqual(result["status"], "insufficient")
                self.assertNotIn("plan", result)
