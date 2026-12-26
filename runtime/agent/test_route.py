"""Offline. Requires the two plans generated from the input ZIPs."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import route
from runner_tests import requires_runner

BASE = Path(__file__).resolve().parents[1]


class Fake:
    def __init__(self):
        self.sent = []
        self.iron = 2
        self.waits = 0

    def submit_action(self, action, payload, **kwargs):
        self.sent.append([action, payload])
        return {"job_id": str(len(self.sent)), "action": action}

    def wait_for_job(self, key, initial, timeout=None):
        action, p = self.sent[-1]
        ok = action != "extract" or p["entity"] != {"x": -15, "y": -4}
        if action == "extract" and p["entity"] == {"x": 26, "y": -75}:
            ok = (
                sum(
                    1
                    for a, k in self.sent
                    if a == "extract" and k["entity"] == p["entity"]
                )
                >= 6
            )
            if ok:
                self.iron += 1
        return dict(
            initial,
            status="completed",
            results=[
                dict(
                    ok=True,
                    queued=p.get("count"),
                    inserted=p.get("count") if isinstance(p.get("count"), int) else 1,
                    removed=p.get("count") if isinstance(p.get("count"), int) else 1,
                )
                if ok
                else dict(ok=False, error="source_empty")
            ],
        )

    def observe_placement(self, _):
        return {}

    def observe_player(self):
        if any(
            a == "craft" and k["item"] == "burner-mining-drill" for a, k in self.sent
        ):
            self.waits += 1
        return {
            "ok": True,
            "data": {
                "player": {
                    "inventories": [
                        {
                            "name": "main",
                            "slots": [
                                {"name": "stone", "count": 40},
                                {"name": "iron-plate", "count": self.iron},
                                {
                                    "name": "burner-mining-drill",
                                    "count": int(self.waits > 2),
                                },
                            ],
                        }
                    ]
                }
            },
        }


class Check(unittest.TestCase):
    def setUp(self):
        route.nonphysical_builds.cache_clear()
        self.old = os.getcwd()
        self.d = tempfile.TemporaryDirectory()
        os.chdir(self.d.name)

    def tearDown(self):
        os.chdir(self.old)
        self.d.cleanup()

    def load(self, name):
        plan = BASE / "generated" / f"{name}.jsonl"
        supplement = BASE / "generated" / "opening_zaspar.jsonl"
        if not plan.is_file() or not supplement.is_file():
            self.skipTest(
                "Requires practice plans generated from both originals with lab.py"
            )
        shutil.copy(plan, "route.jsonl")
        shutil.copy(supplement, "opening.jsonl")

    @requires_runner
    @patch("route.time.sleep")
    def test_zaspar(self, _):
        self.load("zaspar")
        client = Fake()
        self.assertEqual(route.opening(client, "zaspar")[0], 333)
        at, _ = route.advance(client, 333, 418)
        self.assertGreater(at, 418)
        receipts = [json.loads(x) for x in Path("links.jsonl").read_text().splitlines()]
        finished = [
            i
            for r in receipts
            if r["stage"] == "finished" and r["ok"]
            for i in r["inputs"]
        ]
        self.assertNotIn(375, finished)
        self.assertNotIn(51, finished)
        self.assertIn(418, finished)
        self.assertIn(397, finished)
        self.assertEqual(client.iron, 3)
        self.assertEqual(client.waits, 3)
        self.assertTrue(
            all(p.get("count", 1) not in (10000, 100000) for a, p in client.sent)
        )

    @requires_runner
    def test_jehor(self):
        self.load("jehor")
        c = Fake()
        self.assertEqual(route.opening(c, "jehor")[0], 237)
        self.assertEqual(
            [p["entities"][0]["anchor"] for a, p in c.sent if a == "build"],
            [{"x": -25, "y": 28}, {"x": -23, "y": 28}],
        )

    def test_shift_markers(self):
        self.load("jehor")
        fake = Fake()
        for i in (659, 662):
            with self.assertRaises(ValueError):
                route.act(fake, [645, i], "build", {}, "mixed batch")
        self.assertEqual([], fake.sent)
        self.assertTrue(route.nonphysical_builds().isdisjoint({1429, 2116}))

    @requires_runner
    def test_transfer(self):
        import factorio

        self.assertFalse(
            factorio.action_job_ok(
                dict(
                    status="completed",
                    action="insert",
                    results=[dict(ok=True, inserted=0, removed=0)],
                )
            )
        )

    @requires_runner
    def test_partial(self):
        self.assertFalse(
            route.confirmed(
                dict(
                    status="completed",
                    action="insert",
                    results=[dict(ok=True, inserted=1, removed=1)],
                ),
                dict(count=2),
            )
        )

    def test_mine_stalled(self):
        from unittest.mock import Mock

        c = Mock()
        c.job_status.return_value = {"status": "running"}
        c.observe_player.return_value = {"data": {"player": {"x": 1, "y": 2}}}
        c.wait_for_job.side_effect = [
            TimeoutError(),
            TimeoutError(),
            TimeoutError(),
            {"status": "cancelled"},
        ]
        self.assertEqual(
            route.await_mining(c, {"job_id": "mine-1"})["status"], "cancelled"
        )
        c.job_cancel.assert_called_once_with("mine-1")

    def test_mine_travel(self):
        from unittest.mock import Mock

        c = Mock()
        c.job_status.return_value = {"status": "running"}
        c.observe_player.side_effect = [
            {"data": {"player": {"x": x, "y": 2}}} for x in [1, 14, 14, 20]
        ]
        c.wait_for_job.side_effect = [TimeoutError() for i in range(4)] + [
            {"status": "completed"}
        ]
        self.assertEqual(
            route.await_mining(c, {"job_id": "mine-2"})["status"], "completed"
        )
        c.job_cancel.assert_not_called()

    def test_visible_huge_rock_on_slow_game(self):
        from unittest.mock import Mock

        c = Mock()
        c.job_status.return_value = {"status": "running"}
        c.observe_player.return_value = {"data": {"player": {"x": -71, "y": 60}}}
        c.observe_entities.return_value = dict(
            ok=True, data=dict(results=[dict(ok=True, name="huge-rock")])
        )
        c.wait_for_job.side_effect = [TimeoutError() for _ in range(5)] + [
            {"status": "completed"}
        ]
        rock = dict(x=-77, y=59)
        self.assertEqual(
            route.await_mining(c, {"job_id": "mine-3"}, rock)["status"], "completed"
        )
        c.observe_entities.assert_called_once_with([rock])
        c.job_cancel.assert_not_called()

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            route.act(Fake(), [32], "server-start", {}, "invalid")


if __name__ == "__main__":
    unittest.main()
