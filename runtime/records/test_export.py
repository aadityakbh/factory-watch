"""Run with Python's unittest discovery. Supply optional source ZIPs via environment."""

import csv
import importlib.util
import os
import struct
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "record_export", Path(__file__).with_name("export.py")
)
decoder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decoder)


class DecoderTest(unittest.TestCase):
    def test_relative_selection_vector(self):
        self.assertEqual(
            decoder.selection("selected_entity_changed_very_close", b"\x00", 0, 0),
            (-1920, -1920),
        )
        self.assertEqual(
            decoder.selection(
                "selected_entity_changed_relative", struct.pack("<hh", 16, -5), 0, 100
            ),
            (-5, 116),
        )

    def test_incomplete_record(self):
        meta = {
            "version": "2.0.77",
            "layout": {"189": ["launch_rocket", 3]},
            "exceptions": {},
            "inputs": 1,
            "checksums": 0,
        }
        raw = struct.pack("<BQB", 189, 40, 0)
        with self.assertRaisesRegex(ValueError, "truncated"):
            list(decoder.frames(raw, meta))

    def test_rejects_changed_zip_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "other.zip"
            src.write_bytes(b"not the original")
            out = Path(d) / "exports"
            for player in ("jehor", "zaspar"):
                with self.assertRaisesRegex(ValueError, "unmodified"):
                    decoder.export(player, src, out)
            self.assertFalse(out.exists())

    def check_replay(self, player, size, digest, expected_event):
        source = os.getenv(player.upper() + "_ZIP")
        if not source:
            self.skipTest(f"Set {player.upper()}_ZIP to the original replay")
        with tempfile.TemporaryDirectory() as d:
            result = decoder.export(player, source, d)
            self.assertEqual(result["inputs"], size)
            self.assertEqual(result["csv_sha256"], digest)
            with (Path(d) / result["file"]).open(encoding="utf-8", newline="") as f:
                events = []
                previous = -1
                rows = csv.DictReader(f)
                for i, row in enumerate(rows, 1):
                    self.assertEqual(int(row["input_no"]), i)
                    self.assertGreater(int(row["replay_byte"]), previous)
                    previous = int(row["replay_byte"])
                    if row["action"] == "launch_rocket":
                        events.append(
                            (i, int(row["tick"]), int(row["action_code"]), previous)
                        )
                self.assertEqual(i, size)
                self.assertEqual(events, [expected_event])

    def test_jehor_launch_request(self):
        self.check_replay(
            "jehor",
            85450,
            "f3f9ea0c93dde53d6f7300d6da6c839095689ad985914f55b17c4ebe3ab9c1bf",
            (85418, 368453, 187, 1591232),
        )

    def test_zaspar_launch_request(self):
        self.check_replay(
            "zaspar",
            120993,
            "afc1cc19b4aeec072e916c1798ce3f5a3f50d45883bd62eb1953c5e70d187177",
            (120929, 425557, 189, 2404836),
        )


if __name__ == "__main__":
    unittest.main()
