"""Regenerate untested proposals from the preserved observation prefix."""

import json
from pathlib import Path
import unittest

if __package__:
    from .advice import proposals
else:
    from advice import proposals


def fixture(name):
    return json.loads(Path(__file__).with_name(name + ".json").read_bytes())


class PreservedObservations(unittest.TestCase):
    def setUp(self):
        self.prefix = fixture("observed-prefix")
        self.battery = fixture("battery-check")

    def test_saved_comparisons(self):
        items = proposals(self.prefix, self.battery)
        self.assertEqual(items, fixture("proposals"))
        self.assertEqual([i["metric"] for i in items], ["blue_used", "battery"])
        self.assertIsNone(self.prefix["launch"])
        self.assertEqual(self.prefix["verifiedDecisions"], 4461312)
        for idea in items:
            self.assertEqual(idea["status"], "untested")
            self.assertLessEqual(idea["sourceTick"], self.prefix["verifiedThroughTick"])

    def test_rejects_different_stop_or_incomplete_evidence(self):
        for change in [
            dict(status="failed"),
            dict(requestedStop=False),
            dict(decisionSHA256=""),
            dict(launch={"launches": 1}),
            dict(verifiedDecisions=0),
        ]:
            self.assertEqual(proposals(self.prefix | change, self.battery), [])

    def test_no_claim_of_science_shortfall_for_another_tick(self):
        unrelated = self.battery | {"atTick": None}
        self.assertEqual(len(proposals(self.prefix, unrelated)), 1)
