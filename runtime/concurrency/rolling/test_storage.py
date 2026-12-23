"""Only synthetic checkpoint trials beneath a temporary control root."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if __package__:
    from . import storage
else:
    import storage


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())


class Storage(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        root = base / "control-checks/experiments"
        scope = patch.object(storage, "ROOT", root)
        scope.start()
        self.addCleanup(scope.stop)
        self.trial = root / "checkpoint-test"
        self.cp = base / "sprint/experiments/checkpoint-base"
        self.name = "loop-fixture"
        self.plan = self.trial / "plan.jsonl"
        self.out = self.trial / storage.OUTPUT
        self.save = self.trial / "start.zip"
        self.source = self.cp / "start.zip"
        self.receipt = self.trial / "supply-result.json"
        save = b"synthetic save"
        digest = sha256(save).hexdigest()
        write(self.save, save)
        write(self.source, save)
        write(self.cp / "checkpoint.json", dict(checkpoint=digest))
        for key in storage.BULKY:
            write(self.trial / key, (key.encode() + b"\n") * 250)
        self.result = dict(
            id=self.trial.name,
            checkpoint=self.cp.name,
            state="cut",
            decision=sha256((self.out / "decision.txt").read_bytes()).hexdigest(),
        )
        write(self.receipt, self.result)
        write(
            self.trial / "metadata.json",
            dict(
                name=self.name,
                mode="checkpoint practice",
                checkpoint=digest,
                parent=self.cp.name,
                route_source=sha256(self.plan.read_bytes()).hexdigest(),
            ),
        )
        for key in (
            "gates.jsonl",
            "supply.jsonl",
            "progress-items.jsonl",
            "unrelated.txt",
        ):
            write(self.out / key, b"uncompressed readings\n" * 200)

    def compact(self):
        return storage.compact(self.trial, self.name, self.cp)

    def snapshot(self):
        return {p: p.read_bytes() for p in self.trial.rglob("*") if p.is_file()}

    def test_round_trip_and_independent_save(self):
        original = self.snapshot()
        report = self.compact()
        self.assertEqual(report, self.compact())
        self.assertEqual(report, json.loads((self.trial / "storage.json").read_bytes()))
        self.assertEqual(report["checkpoint"], self.cp.name)
        self.assertEqual(
            report["checkpoint_sha256"], sha256(self.source.read_bytes()).hexdigest()
        )
        self.assertNotIn(str(storage.ROOT), json.dumps(report))
        self.assertGreater(report["saved_bytes"], 0)
        self.assertEqual(set(report["files"]), set(storage.BULKY))
        for path, raw in original.items():
            key = str(path.relative_to(self.trial))
            if key not in report["files"]:
                self.assertEqual(path.read_bytes(), raw)
                continue
            self.assertFalse(path.exists())
            self.assertEqual(gzip.decompress(Path(str(path) + ".gz").read_bytes()), raw)
            self.assertEqual(report["files"][key]["sha256"], sha256(raw).hexdigest())
        self.assertFalse(self.source.samefile(self.save))
        self.save.write_bytes(b"changed locally")
        self.assertEqual(self.source.read_bytes(), original[self.save])

    def test_no_clone_support_preserves_existing_save(self):
        write(self.receipt, dict(self.result, state="passed"))
        original = self.save.stat().st_ino
        with patch.object(storage, "_clone", return_value=False):
            self.assertFalse(self.compact()["cloned"])
        self.assertEqual(self.save.stat().st_ino, original)

    def test_rejects_foreign_name_root_unfinished_hits_and_confirmations(self):
        for path, name in [
            (self.trial, "old"),
            (self.trial, "loop-other"),
            (self.cp, self.name),
        ]:
            with self.assertRaises(ValueError):
                storage.compact(path, name, self.cp)
        for changes in [
            dict(state="started"),
            dict(checkpoint="wrong"),
            dict(won=True),
            dict(finish={"won": True}),
            dict(measured={"launched": 1}),
        ]:
            with self.subTest(changes=changes):
                write(self.receipt, dict(self.result, **changes))
                before = self.snapshot()
                with self.assertRaises(ValueError):
                    self.compact()
                self.assertEqual(self.snapshot(), before)
        write(self.receipt, self.result)
        write(self.out / "ascent.jsonl", {"finished": True})
        with self.assertRaises(ValueError):
            self.compact()

    def test_changed_trace_or_checkpoint_aborts_before_replacement(self):
        for path in (self.source, self.save, self.plan, self.out / "decision.txt"):
            raw = path.read_bytes()
            path.write_bytes(b"unexpected")
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.compact()
            self.assertEqual(before, self.snapshot())
            path.write_bytes(raw)

    def test_rejects_links_and_existing_destination(self):
        target = self.trial / "plan.jsonl.gz"
        write(target, b"already here")
        with self.assertRaises(ValueError):
            self.compact()
        self.assertEqual(target.read_bytes(), b"already here")
        target.unlink()
        self.plan.unlink()
        self.plan.symlink_to(self.source)
        with self.assertRaises(ValueError):
            self.compact()
        self.assertEqual(self.source.read_bytes(), b"synthetic save")

    def test_failed_round_trip_or_bad_clone_never_discards_original(self):
        def corrupt_clone(source, dest):
            dest.write_bytes(b"wrong copy")
            return True

        before = self.snapshot()
        with patch.object(storage, "_clone", side_effect=corrupt_clone):
            with self.assertRaises(ValueError):
                self.compact()
        self.assertEqual(self.snapshot(), before)
        digest = storage._digest

        def corrupt_gzip(file):
            if isinstance(file, gzip.GzipFile):
                return sha256(b"wrong copy")
            return digest(file)

        with patch.object(storage, "_digest", side_effect=corrupt_gzip):
            with self.assertRaisesRegex(ValueError, "Compressed copy"):
                self.compact()
        self.assertEqual(self.snapshot(), before)

    def test_modified_during_compression_keeps_current_input(self):
        def append_after_copy(source, dest):
            self.plan.write_bytes(b"newer data")
            return False

        with patch.object(storage, "_clone", side_effect=append_after_copy):
            with self.assertRaisesRegex(ValueError, "Changed during"):
                self.compact()
        self.assertEqual(self.plan.read_bytes(), b"newer data")
        self.assertFalse((self.trial / "storage.json").exists())
        self.assertFalse(list(self.trial.rglob("*.gz")))


if __name__ == "__main__":
    unittest.main()
