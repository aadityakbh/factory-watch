"""No game or network. Test the compact index and optional practice packet."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

import endings


def locate():
    for ancestor in Path(__file__).resolve().parents:
        for repo in (ancestor, ancestor / "outputs/factory-watch"):
            if (repo / endings.BASE / "continuous").is_dir():
                return repo
    raise unittest.SkipTest("Zaspar replay index unavailable")


class Timing(unittest.TestCase):
    def test_boundary_and_delayed_counter(self):
        self.assertEqual(endings.DEADLINE, 642719)
        observed = dict(order_tick=641557, victory_tick=642719)
        self.assertEqual(endings.contingency(642719, 100, **observed), "await_counter")
        self.assertEqual(endings.contingency(642807, 100, launches=1, **observed), "confirmed")
        self.assertEqual(
            endings.contingency(642808, 100, launches=1, victory_tick=642720), "late_victory"
        )

    def test_do_not_credit_a_command_or_counter_alone(self):
        self.assertEqual(endings.contingency(641556, 99), "finish_parts")
        self.assertEqual(endings.contingency(641557, 100), "launch_when_ready")
        self.assertEqual(endings.contingency(641560, 100, order_tick=641557), "await_victory")
        self.assertEqual(endings.contingency(642719, 100, launches=1), "deadline_reached")
        with self.assertRaises(ValueError):
            endings.contingency(640000, 100, victory_tick=640001)


class Practice(unittest.TestCase):
    def test_summary_keeps_full_win_separate(self):
        repo = locate()
        with patch.object(Path, "is_file", return_value=False):
            report = endings.propose(repo)
        self.assertEqual(report["status"], "summary")
        self.assertIsNone(report["nextExperiment"])
        self.assertEqual(report["continuous"]["victoryTick"], 18295630)
        self.assertFalse(report["continuous"]["withinGrace"])
        self.assertEqual(
            report["lateSave"],
            dict(watchTrials=6, watchLaunches=4, followUpTrials=20, followUpLaunches=17),
        )
        self.assertEqual(report["clock"]["suggestedOrderBy"], 641557)
        self.assertEqual(report["clock"]["observedCounterLag"], 88)

    def test_actual_transfers_and_repeat(self):
        repo = locate()
        if not (repo / endings.BASE / endings.PACKET).is_file():
            self.skipTest("Raw ending packet unavailable")
        report = endings.propose(repo)
        self.assertEqual(json.loads(json.dumps(report)), report)
        self.assertTrue(
            all(not Path(p).is_absolute() and (repo / p).is_file() for p in report["sources"])
        )
        late = report["lateSave"]
        self.assertEqual(late["savedTicks"], 3323)
        self.assertEqual(late["original"]["plasticDeposits"], [40])
        self.assertEqual(report["clock"]["suggestedFinalDeliveryBy"], 640178)
        trial = report["nextExperiment"]
        self.assertTrue(trial["requireFullRunBeforeAdoption"])
        self.assertEqual(trial["plasticDeposits"], [16, 12, 12])
        self.assertEqual(trial["advancedCircuitPickups"], [4, 3, 3] * 2)
        self.assertEqual(
            trial["inclusiveStepRanges"][0],
            dict(replaceSteps=[115397, 115401], withSteps=[115409, 115417]),
        )

    def test_changed_packet_is_rejected(self):
        repo = locate()
        packet = repo / endings.BASE / endings.PACKET
        read = Path.read_bytes
        with (
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "read_bytes", lambda p: b"changed" if p == packet else read(p)),
        ):
            with self.assertRaisesRegex(ValueError, "packet digest"):
                endings.propose(repo)
