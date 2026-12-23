"""Offline checks with tiny synthetic containers. Nothing starts Factorio."""

import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from checkpoint import (
    MOD,
    OUTPUT,
    compare_log,
    materialize,
    prepare_resume,
    require_prefix,
    save_digest,
)
from verify import PACKET, WINDOWS, verify_window


class ReplayTests(unittest.TestCase):
    def test_archived_restarts(self):
        with ZipFile(PACKET) as archive:
            self.assertEqual(
                [verify_window(archive, *w) for w in WINDOWS], [(0, 46), (11, 50)]
            )

    def test_fork_may_only_change_future_moves(self):
        require_prefix([1, 2, 3], [1, 2, 4], 1)
        for proposal in ([1, 5, 3], [1]):
            with self.assertRaises(ValueError):
                require_prefix([1, 2, 3], proposal, 1)

    def test_distinguish_complete_and_window_comparisons(self):
        compare_log(b"a\nb\nc\n", b"a\n", b"b\n", window=True)
        with self.assertRaisesRegex(ValueError, "line 3"):
            compare_log(b"a\nb\nc\n", b"a\n", b"b\n")
        with self.assertRaisesRegex(ValueError, "line 2"):
            compare_log(b"a\nb\nc\n", b"a\n", b"x\n", window=True)


def container(path, data):
    with ZipFile(path, "w") as archive:
        archive.writestr("fixture/level.dat", data)


def profile(directory):
    mod = directory / MOD
    mod.mkdir(parents=True)
    (mod / "control.lua").write_text(
        "  local p=game.get_player(1)\n    if splits[s.step] then\n"
    )
    (mod / "route.lua").write_text(
        'return helpers.json_to_table([=[{"moves":[{"step":0},{"step":1}]}]=])'
    )


class SaveTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        root = Path(scratch.name)
        self.parent, self.cut, self.branch = (
            root / "parent",
            root / "cut",
            root / "branch",
        )
        profile(self.parent)
        container(self.parent / "start.zip", b"initial")
        self.event = dict(step=0, event="done", tick=0, raw_tick=751, queue=0)
        self.decision = b"0 0 done -1 0 0 0\n"
        self.logs(self.parent)

    def logs(self, directory):
        logs = directory / OUTPUT
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "route.jsonl").write_text(json.dumps(self.event) + "\n")
        (logs / "decision.txt").write_bytes(self.decision)

    def runner(self, directory, flags, copy, timeout):
        self.assertEqual(flags, ["--until-tick", "752", "--load-game"])
        self.assertEqual(copy, self.cut / "start.zip")
        self.assertIn(
            "if s.step == 0 then", (directory / MOD / "control.lua").read_text()
        )
        container(copy, b"advanced")
        self.logs(directory)

    def test_copy_advance_and_resume(self):
        original = save_digest(self.parent / "start.zip")
        meta = materialize(self.parent, self.cut, 0, runner=self.runner)
        self.assertEqual(save_digest(self.parent / "start.zip"), original)
        self.assertNotEqual(meta["checkpoint"], original)
        profile(self.branch)
        self.assertEqual(prepare_resume(self.cut, self.branch, 0), meta["checkpoint"])
        self.assertIn(
            "storage.cut.step == 0", (self.branch / MOD / "control.lua").read_text()
        )
        with self.assertRaises(FileExistsError):
            prepare_resume(self.cut, self.branch, 0)

    def test_later_materializer_rejects_queued_crafts(self):
        self.event["queue"] = 11
        self.logs(self.parent)
        with self.assertRaisesRegex(ValueError, "empty queue"):
            materialize(self.parent, self.cut, 0, runner=self.runner)
        self.assertFalse(self.cut.exists())

    def test_divergent_copy_gets_no_receipt(self):
        self.decision = b"0 0 done -1 100 0 0\n"
        with self.assertRaisesRegex(ValueError, "decisions differ"):
            materialize(self.parent, self.cut, 0, runner=self.runner)
        self.assertFalse((self.cut / "checkpoint.json").exists())
