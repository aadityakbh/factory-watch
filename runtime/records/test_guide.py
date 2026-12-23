"""Offline safety tests, plus guide parity checks when local exports exist."""

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "route_guide", Path(__file__).with_name("guide.py")
)
guide = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guide)


class GuideTests(unittest.TestCase):
    def test_export_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            malformed = Path(tmp) / "changed.csv"
            malformed.write_bytes(b"abc")
            with self.assertRaisesRegex(ValueError, "reviewed"):
                guide.compile_guide("jehor", malformed)

    def test_conflicting_marks_rejected(self):
        for ranges in ({"a": "1", "b": "1"}, {"a": "0"}, {"a": "2-3"}):
            with self.assertRaises(ValueError):
                guide._ranges(ranges, [{}], "subject")

    def compare(self, player, length, tick, markers, expected):
        path = guide.HERE.parent / "generated" / f"wr_{player}_actions.csv"
        if not path.exists():
            self.skipTest(f"Requires {path.name} from export.py")
        out = guide.compile_guide(player, path)
        out.finish()
        self.assertEqual(len(out.lines), length)
        self.assertEqual(out.lines[-1]["action"], "launch-rocket")
        self.assertEqual(out.lines[-1]["record_tick"], tick)
        self.assertEqual(out.lines[-1]["confidence"], "inferred")

        # Hash of the original Fable guide's execution fields, in order.
        # Only the conservative additional skip may differ on these fields.
        digest = hashlib.sha256()
        extra = 0
        fields = (
            "n",
            "input_no",
            "record_tick",
            "action",
            "payload",
            "confidence",
            "skip",
            "if_line_done",
            "then",
            "driver_can_resolve",
        )
        for line in out.lines:
            if line["action"] == "build" and line["build_mode"] != "normal":
                self.assertTrue(line.get("skip"))
            if line["action"] == "mine":
                self.assertTrue(line.get("observe_first"))
            if line.get("skip") == "nonphysical-marker":
                self.assertEqual(line["action"], "build")
                self.assertNotEqual(line["build_mode"], "normal")
                line = {**line, "skip": None}
                extra += 1
            digest.update(
                json.dumps([line.get(k) for k in fields], sort_keys=True).encode()
                + b"\n"
            )
        self.assertEqual(extra, markers)
        self.assertEqual(digest.hexdigest(), expected)

    def test_jehor(self):
        self.compare(
            "jehor",
            18771,
            368453,
            311,
            "fe0a041a71653d572077c6dc75987f99063642e299b5361e8910dc58587ea868",
        )

    def test_zaspar(self):
        self.compare(
            "zaspar",
            32731,
            425557,
            3737,
            "5ce4bce65353e4c74a9131f29834ac9d2374af3a61c4b79fc2cf1eddb5c5760c",
        )


if __name__ == "__main__":
    unittest.main()
