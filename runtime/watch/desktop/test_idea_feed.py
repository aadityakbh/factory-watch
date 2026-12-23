"""Read-only contract for a public note tied to an actual saved-game result."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from idea_feed import messages


class Ideas(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.feed = root / "ideas.json"
        self.games = root / "experiments"
        case = self.games / "checkpoint-case"
        case.mkdir(parents=True)
        (case / "metadata.json").write_text(json.dumps({"name": "relay"}))
        (case / "supply-result.json").write_text(json.dumps({
            "id": case.name, "state": "cut", "step": 17, "infrastructure": True,
        }))
        self.row = dict(id="supply", role="Ideas", run="relay", source=case.name,
                        kind="plan", at=41, title="Fuel", body="Test 2/3", step=17)

    def publish(self, *rows):
        temp = self.feed.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(version=1, updatedAt=42, messages=rows)))
        temp.replace(self.feed)
        return messages(self.feed, self.games)

    def test_deduplicated_and_filtered(self):
        row = dict(self.row, private="ignored")
        self.assertEqual(self.publish(row, row), [dict(self.row, result="interrupted")])

    def test_requires_matching_receipt_and_valid_fields(self):
        bad = [
            dict(step=18), dict(step=-1), dict(step=True), dict(role="Player"),
            dict(run="other"), dict(id="../private"), dict(source="checkpoint-other"),
            dict(body="<img>"), dict(source="../checkpoint-case"), dict(at=53),
        ]
        for changes in bad:
            with self.subTest(changes=changes):
                self.assertEqual(self.publish(dict(self.row, **changes)), [])

    def test_replacement_and_symlink(self):
        self.assertEqual(self.publish(self.row)[0]["title"], "Fuel")
        self.assertEqual(self.publish(dict(self.row, title="Coal"))[0]["title"], "Coal")
        saved = self.feed.with_suffix(".old")
        self.feed.rename(saved)
        self.feed.symlink_to(saved)
        self.assertEqual(messages(self.feed, self.games), [])
