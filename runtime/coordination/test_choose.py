import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from choose import ONE, TWO, TICK, offer, choose, demo, confirm


class PeerRound(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receiver = offer(ONE, TICK)
        cls.peer = offer(TWO, TICK)

    def test_real_next_action(self):
        a, b = self.receiver, self.peer
        self.assertEqual((a.step, a.tick, a.observation["queue"]), (7647, 405124, 0))
        self.assertEqual(
            a.decisions,
            "c1f9636e13f60a9e0ec41d4eccbf2a83ecd11aa48e0603dedb3837f5fef0c406",
        )
        reply = choose(a, b)
        self.assertTrue(reply["changed"])
        self.assertEqual(
            reply["original"]["request"], {"item": "transport-belt", "count": 4}
        )
        self.assertEqual(
            reply["proposed"]["request"], {"item": "transport-belt", "count": 8}
        )
        self.assertEqual((reply["issue_at"], reply["proposed"]["step"]), (405125, 7648))
        self.assertEqual(choose(b, a)["proposed"], reply["original"])

    def test_stale(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            choose(self.receiver, offer(TWO, 405097))

    def test_real_divergence_same_tick_and_position(self):
        a, b = (offer(run, 412091) for run in (ONE, TWO))
        self.assertEqual(
            (a.step, a.observation["position"]), (b.step, b.observation["position"])
        )
        self.assertEqual(
            [v.observation["inventory"]["transport-belt"] for v in (a, b)], [17, 32]
        )
        self.assertEqual(a.proposal, b.proposal)
        with self.assertRaisesRegex(ValueError, "divergent observation"):
            choose(a, b)

    def test_busy(self):
        a, b = self.receiver, self.peer
        busy = replace(b, observation=dict(b.observation, queue=2))
        with self.assertRaisesRegex(ValueError, "pending handcrafts"):
            choose(a, busy)
        with self.assertRaisesRegex(ValueError, "in-flight"):
            choose(
                a,
                replace(
                    b, last_decision=b.last_decision.replace("done", "transferring")
                ),
            )

    def test_matching_observation_alone_is_insufficient(self):
        for key in ("origin", "plans", "receipts", "decisions"):
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, key):
                choose(self.receiver, replace(self.peer, **{key: "0" * 64}))

    def test_no_future_input(self):
        original = Path.open

        def boundary_only(path, *args, **kwargs):
            if path.name != "offers-405124.json":
                raise AssertionError("outcome or later decision read before selection")
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", boundary_only):
            with self.assertRaisesRegex(ValueError, "ahead"):
                demo(donor_tick=412091)
            reply = choose(offer(ONE, TICK), offer(TWO, TICK))
        self.assertEqual(reply["proposed"]["request"]["count"], 8)

    def test_donor_only(self):
        reply = demo(evidence=True)
        self.assertFalse(reply["submitted_to_recipient"])
        self.assertEqual(reply["recorded_donor_only"]["tick"], 405125)
        self.assertEqual(
            reply["recorded_donor_only"]["queued"], reply["proposed"]["request"]
        )
        self.assertEqual(reply["recorded_donor_only"]["queue_entries"], 2)
        wrong = dict(reply["donor_evidence"], order=reply["original"])
        with self.assertRaisesRegex(ValueError, "unrelated"):
            confirm(reply, wrong)


if __name__ == "__main__":
    unittest.main()
