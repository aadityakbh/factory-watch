"""Offline regression tests. Supply both archives for positive coverage."""

import argparse
import struct
import tempfile
import unittest
import zlib
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

if __package__:
    from .prepare import prepare
else:
    from prepare import prepare


# ZIP hashes from the two original 2.1.28 engine-tested practice starts.
KNOWN = {
    "jehor": "208617e37927094d1dec7f86ec541afdb990ae01e93b23535da7ea47115c6505",
    "zaspar": "e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19",
}
SOURCES = {}
EXACT = False


class PracticeStarts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_reject_unknown_before_opening_zip(self):
        src = self.root / "bad.zip"
        src.write_bytes(b"invalid input")
        for player in KNOWN:
            with self.assertRaisesRegex(ValueError, "Source SHA-256 mismatch"):
                prepare(player, src, self.root / "out")
        self.assertFalse((self.root / "out").exists())

    def check_start(self, player):
        if not SOURCES:
            self.skipTest("Run test_prepare.py with both original ZIPs")
        source = SOURCES[player]
        with ZipFile(source) as z:
            paths = {path.split("/", 1)[1]: path for path in z.namelist()}
            initial = z.read(paths["level-init.dat"])
            static = {
                n: z.read(p)
                for n, p in paths.items()
                if n
                in {
                    "control.lua",
                    "freeplay.lua",
                    "description.json",
                    "info.json",
                    "victory.png",
                    "victory-space-age.png",
                }
                or n.startswith("locale/")
            }

        result = prepare(player, source, self.root)
        path = self.root / f"{player}-practice.zip"
        archive = path.read_bytes()
        self.assertFalse(result["record_eligible"])
        self.assertEqual(result["output_sha256"], sha256(archive).hexdigest())
        self.assertEqual(result["raw_init_sha256"], sha256(initial).hexdigest())

        prefix = f"{player}-practice/"
        with ZipFile(path) as z:
            blocks = (
                ["level.dat0", "level.dat1"] if player == "jehor" else ["level.dat0"]
            )
            expected = list(static) + blocks + ["script.dat", "level.datmetadata"]
            self.assertCountEqual(z.namelist(), [prefix + key for key in expected])
            self.assertEqual(z.read(prefix + "script.dat"), initial[:9] + bytes(4))
            self.assertEqual(
                z.read(prefix + "level.datmetadata"), struct.pack("<Q", len(initial))
            )
            world = b"".join(zlib.decompress(z.read(prefix + key)) for key in blocks)
            self.assertEqual(world, initial)
            for key, data in static.items():
                self.assertEqual(z.read(prefix + key), data)

        if EXACT:
            self.assertEqual(result["output_sha256"], KNOWN[player])
        with self.assertRaises(FileExistsError):
            prepare(player, source, self.root)
        self.assertEqual(path.read_bytes(), archive)
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            prepare(
                player, SOURCES["jehor" if player == "zaspar" else "zaspar"], self.root
            )

    def test_jehor(self):
        self.check_start("jehor")

    def test_zaspar(self):
        self.check_start("zaspar")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jehor", type=Path)
    parser.add_argument("zaspar", type=Path)
    parser.add_argument(
        "--exact", action="store_true", help="Require byte-identical ZIP compression"
    )
    args = parser.parse_args()
    SOURCES.update(jehor=args.jehor, zaspar=args.zaspar)
    EXACT = args.exact
    unittest.main(argv=["test_prepare.py"], verbosity=2)
