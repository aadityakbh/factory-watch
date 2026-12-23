import json
from pathlib import Path
import tempfile
import unittest

from agent_feed import MAX_BYTES, agent_view


class FeedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "agent-view.json"
        self.row = dict(role="Watch", lane="Oil", games=[], running=["test"], queued=[])
        self.view = dict(updatedAt=100, agents=[self.row, dict(self.row, lane="Launch")])

    def test_expires_and_recovers(self):
        self.path.write_text(json.dumps(self.view))
        self.assertEqual(agent_view(self.path, 145), self.view)
        self.assertIsNone(agent_view(self.path, 145.01))
        self.assertIsNone(agent_view(self.path, 95))
        self.view["updatedAt"] = 146
        self.path.write_text(json.dumps(self.view))
        self.assertEqual(agent_view(self.path, 146), self.view)

    def test_bad_data_does_not_break_live_games(self):
        self.assertIsNone(agent_view(self.path, 101))
        for raw in (b"{", b" " * (MAX_BYTES + 1), b"\xff", b"[]", b"{}"):
            self.path.write_bytes(raw)
            self.assertIsNone(agent_view(self.path, 101))
        for change in (dict(agents=[None]), dict(agents=[dict(self.row, running=1)]),
                       dict(updatedAt=True), dict(updatedAt="100"), dict(cap=float("inf"))):
            self.path.write_text(json.dumps({**self.view, **change}))
            self.assertIsNone(agent_view(self.path, 101))
