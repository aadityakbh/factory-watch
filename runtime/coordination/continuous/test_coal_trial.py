"""Offline tests for the duplicate walk and the no-regression rule."""

from collections import Counter
import json
import os
from pathlib import Path
import unittest

if __package__:
    from . import coal_trial as trial
else:
    import coal_trial as trial


class Walk(unittest.TestCase):
    def source(self):
        archive = os.getenv("FACTORY_ARCHIVE")
        if not archive:
            self.skipTest("Original archives unavailable")
        return Path(archive) / "2026-12-22/th/work/search/experiments" / trial.SOURCE

    def test_plans(self):
        source = self.source()
        base = trial.lines(source / "plan.jsonl")[:1988]

        def deposits(plan):
            amounts = Counter()
            for cmd in plan:
                req = cmd["request"]
                if cmd["action"] == "insert" and req["item"] == "coal":
                    amounts[req["entity"]["x"], req["entity"]["y"]] += req["count"]
            return amounts

        for wire, stone in ((132, False), (156, True)):
            with self.subTest(wire=wire):
                changed = trial.make(base, wire, stone)
                self.assertEqual(base[:1123], changed[:1123])
                self.assertEqual(
                    [c["step"] for c in changed], list(range(len(changed)))
                )
                self.assertEqual(deposits(base), deposits(changed))
                self.assertEqual(
                    [c["request"]["count"] for c in changed[1165:1167]], [74, 74]
                )
                self.assertEqual(
                    [c["request"] for c in base[1169:]],
                    [c["request"] for c in changed[1167:]],
                )

    def test_measured_control_and_all_three_runs(self):
        src = self.source()
        controls = Path(os.environ["FACTORY_CONTROLS"])
        plan = trial.lines(src / "plan.jsonl")
        report = trial.verify_all(src, controls, plan, trial.measured(src, plan))
        self.assertEqual(report, json.loads(trial.OUTPUT.read_bytes()))

    def test_rejection(self):
        report = json.loads(trial.OUTPUT.read_bytes())
        best = report["variants"]["coal50-capped150"]
        self.assertEqual(best["savedTicks"], 157)
        self.assertEqual(best["waitToDoneTicks"]["coal"], 1041)
        self.assertEqual(best["delta"]["22"]["circuits"], -25)
        self.assertFalse(best["noRegression"])
        self.assertFalse(report["promotion"])

    def test_earlier_drill_is_insufficient_with_less_green(self):
        source = dict(
            drillTicks={"25": 500, "50": 1000},
            minutes={"22": dict(greenUsed=21)},
            powerGapSamples=0,
        )
        result = dict(
            state="passed",
            drillTicks={"25": 500, "50": 950},
            minutes={"22": dict(greenUsed=20)},
            powerGapSamples=0,
        )
        trial.assess(source, result)
        self.assertEqual(result["savedTicks"], 50)
        self.assertFalse(result["noRegression"])
        result["minutes"]["22"]["greenUsed"] = 21
        result["powerGapSamples"] = 1
        trial.assess(source, result)
        self.assertFalse(result["noRegression"])

    def test_stopped_attempt_gets_no_credit(self):
        result = dict(state="cut", drillTicks={"25": 500, "50": 950})
        trial.assess({}, result)
        self.assertNotIn("noRegression", result)
