"""Regression checks for resuming right before the four copper pickups."""

import os
from pathlib import Path
import unittest

from receipts import entries
import restart_copper as copper


class Resume(unittest.TestCase):
    def test_fresh_local_receipt_before_sharing(self):
        template = [None] * copper.PICKUP
        for step in range(8665, 8673):
            item, action, count = (
                ("copper-plate", "extract", 96) if step % 2 else ("coal", "insert", 7)
            )
            template[step] = dict(
                step=step, action=action, request=dict(item=item, count=count)
            )
        template[8456] = dict(
            step=8456, action="craft", request=dict(item="electronic-circuit", count=4)
        )
        for i in (8494, 8495):
            template[i] = dict(
                step=i, action="insert", request=dict(item="copper-plate", count=100)
            )
        plans = dict(copper.branches(template))
        first, last = copper.FIRST, copper.LAST
        self.assertEqual((first, last), (10902, 10904))
        for name in ("seven", "eight", "circuits"):
            self.assertEqual(plans[name][: last + 1], plans["scout"])
            self.assertEqual(plans[name][first - 1]["step"], 10901)
            self.assertEqual(
                [a["request"]["count"] for a in plans[name][first : last + 1]], [96] * 3
            )
        self.assertEqual(plans["circuits"][last + 5]["request"]["count"], 20)
        self.assertEqual(template[8456]["request"]["count"], 4)

    @unittest.skipUnless(os.getenv("RESEARCH_RUNS"), "Local replay required")
    def test_verified_prefix(self):
        root = Path(os.environ["RESEARCH_RUNS"]) / "experiments"
        cp, _, base = copper.verified_start(root)
        self.assertEqual(cp.name, copper.CP)
        self.assertEqual(sum(1 for _ in entries(base)), copper.PICKUP)


class ArchivedRepeat(unittest.TestCase):
    def test_branch_receipts(self):
        from receipts import read, verify

        data = read(Path(__file__).with_name("resume-receipt.json"))
        result = verify(data)
        self.assertEqual(
            (result["shared"], result["deposits"], result["live"]), (3, 4, False)
        )
        self.assertEqual(result["outcome"], "passed")
