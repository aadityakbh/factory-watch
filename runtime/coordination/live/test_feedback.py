"""Offline checks using the archived branch receipts, when installed."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import feedback as fb
else:
    import feedback as fb


class Feedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for parent in Path(__file__).resolve().parents:
            controls = parent / "work/control-checks"
            repo = parent / "outputs/factory-watch"
            if (controls / "chains" / fb.RELAY / "runs.json").exists() and (
                repo / fb.endings.BASE
            ).is_dir():
                cls.controls = controls
                cls.repo = repo
                cls.data = fb.report(controls, repo)
                return
        raise unittest.SkipTest("Practice wave receipts unavailable")

    def test_live_and_buffered_distinguished(self):
        initial = self.data["initial"]["transfer"]
        relay = self.data["relay"]["transfer"]
        self.assertEqual(initial["overlapSeconds"], 0)
        self.assertFalse(initial["allExchangesDuringOverlap"])
        self.assertTrue(relay["allExchangesDuringOverlap"])
        self.assertAlmostEqual(relay["overlapSeconds"], 15.876)
        self.assertEqual(
            (relay["sharedActions"], relay["matchedDecisions"], relay["nextDeposits"]),
            (21, 4496, 38),
        )
        self.assertEqual(
            (relay["firstAccepted"], relay["lastExecuted"], relay["completedTick"]),
            (89809, 91012, 92172),
        )

    def test_fuel_reversal_and_actual_machine_status(self):
        relay = self.data["relay"]
        self.assertEqual(relay["chainMinusFull"]["30"], dict(iron=0, copper=0, greenUsed=0))
        self.assertEqual(relay["chainMinusFull"]["42"], dict(iron=0, copper=-18, greenUsed=0))
        self.assertEqual(
            relay["minute31"]["chain"], dict(furnaces=6, status="no_fuel", platesEach=97)
        )
        self.assertEqual(relay["minute31"]["full"]["platesEach"], 100)
        self.assertEqual(
            relay["byMinute"]["42"]["less"]["iron"] - relay["byMinute"]["42"]["full"]["iron"], -123
        )

    def test_source_shortage_despite_inventory(self):
        late = self.data["late"]
        self.assertEqual(
            (late["available"], late["coal"], late["status"]), (22, 8, "no_ingredients")
        )
        self.assertEqual(len(late["attempts"]), 6)
        self.assertEqual({row["waitTicks"] for row in late["attempts"].values()}, {3300})
        self.assertEqual(min(row["carried"] for row in late["attempts"].values()), 1195)

    def test_no_private_fields_or_paths(self):
        output = json.dumps(self.data, allow_nan=False)
        for private in (
            str(self.controls),
            str(self.repo),
            str(Path.home()) + "/",
            '"pid"',
            '"session"',
            '"port"',
            '"secret"',
        ):
            self.assertNotIn(private, output)

    def test_future_packet_rejected(self):
        folder = self.controls / "chains" / fb.RELAY
        records = fb.read(folder / "runs.json")
        pair = [
            fb.Run(self.controls, fb.RELAY, key, records[fb.RELAY + "-" + key])
            for key in ("scout", "chain")
        ]
        original = fb.lines

        def changed(path):
            rows = original(path)
            if path.name in ("exchange.jsonl", "handoffs.jsonl"):
                first = next(r for r in rows if r.get("phase") == "accepted")
                first["received"] = first["tick"] + 1
            return rows

        with (
            patch.object(fb, "lines", changed),
            self.assertRaisesRegex(ValueError, "unmatched grant"),
        ):
            fb._pair(folder, *pair)

    def test_different_decisions_rejected(self):
        folder = self.controls / "chains" / fb.FIRST
        records = fb.read(folder / "runs.json")
        pair = [
            fb.Run(self.controls, fb.FIRST, key, records[fb.FIRST + "-" + key])
            for key in ("copper", "both")
        ]
        with (
            patch.object(pair[1], "prefix", return_value=b"changed"),
            self.assertRaisesRegex(ValueError, "decision mismatch"),
        ):
            fb._pair(folder, *pair)
