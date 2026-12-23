"""Read-only archived-plan and mocked seat lifecycle tests."""

from collections import Counter
from contextlib import nullcontext
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

if __package__:
    from . import final_part as trial
else:
    import final_part as trial


class Offline(unittest.TestCase):
    def test_change_only_counts_and_preserve_totals(self):
        repo = next(
            (
                base
                for parent in Path(__file__).resolve().parents
                for base in (parent, parent / "outputs/factory-watch")
                if (base / trial.endings.BASE).is_dir()
            ),
            Path("."),
        )
        archive = repo / trial.endings.BASE / trial.endings.PACKET
        if not archive.is_file():
            self.skipTest("Full ending packet unavailable")
        with ZipFile(archive) as z:
            old = list(map(json.loads, z.read("triple/actions.jsonl").splitlines()))
        new = trial.variant(old)

        def totals(rows):
            quantities = Counter()
            for r in rows:
                req = r["request"]
                quantities[r["action"], req.get("item")] += req.get("count", 1)
            return quantities

        self.assertEqual(totals(new), totals(old))
        self.assertEqual(sum(a != b for a, b in zip(old, new)), 10)
        self.assertEqual(
            [
                r["request"]["count"]
                for r in new
                if r["action"] == "extract"
                and r["request"].get("item") == "advanced-circuit"
            ],
            [3, 4, 3] * 2,
        )
        self.assertEqual(len(old), len(new))
        for a, b in zip(old, new):
            if a != b:
                self.assertEqual(
                    a, dict(b, request=dict(b["request"], count=a["request"]["count"]))
                )

    def test_mock_dispatch_held_only_until_spawn(self):
        q = Mock(B="dummy")
        q._PENDING = Path("unused")
        q._shared_batch.return_value = nullcontext(Mock())
        q._first_turn.return_value = nullcontext(Mock(return_value="turn"))
        q._game_capacity.return_value = 1
        gate = StringIO()
        q._trylock.return_value = gate
        seat = StringIO()
        q._seat.return_value = seat
        child = Mock()

        def wait(**kwargs):
            self.assertTrue(gate.closed)
            self.assertFalse(seat.closed)
            return 0

        child.wait.side_effect = wait
        child.poll.return_value = 0

        def spawn(args, **kwargs):
            self.assertFalse(gate.closed)
            self.assertFalse(seat.closed)
            self.assertIn("--test-save", args)
            return child

        with (
            patch.object(Path, "open", return_value=StringIO()),
            patch.object(trial.subprocess, "Popen", side_effect=spawn) as call,
        ):
            rc, _ = trial.scheduled(q, Path("save"), Path("sandbox"), 1)
        self.assertEqual(rc, 0)
        self.assertTrue(seat.closed)
        call.assert_called_once()
        q._seat.assert_called_once_with("turn")

    def test_pressure_hold_does_not_spawn(self):
        q = Mock(B="dummy")
        q._shared_batch.return_value = nullcontext(Mock())
        q._first_turn.return_value = nullcontext(Mock())
        q._game_capacity.return_value = 0
        with (
            patch.object(trial.subprocess, "Popen") as call,
            patch.object(trial.time, "monotonic", side_effect=(0, 0, 2)),
            patch.object(trial.time, "sleep"),
            self.assertRaises(TimeoutError),
        ):
            trial.scheduled(q, Path("save"), Path("sandbox"), 1)
        call.assert_not_called()
        q._seat.assert_not_called()
