import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from board_feed import board


def note(i=1, **changes):
    row = dict(id=f"test-{i}", author="Player", at=1700000000 + i, text="Ready · 9/300")
    return json.dumps({**row, **changes}) + "\n"


class Board(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve() / "shared-search/board.jsonl"
        self.path.parent.mkdir()

    def test_bounded_sorted_newest_and_deduplicated(self):
        self.path.write_text(
            "".join(note(i) for i in reversed(range(70)))
            + note(1, at=1800000000, text="New")
            + note(1)
        )
        rows = board(self.path)
        self.assertEqual(len(rows), 60)
        self.assertEqual(rows[0]["id"], "test-11")
        self.assertEqual(rows[-1]["text"], "New")
        rows[0]["text"] = "changed"
        self.assertEqual(board(self.path)[0]["text"], "Ready · 9/300")

    def test_partial_append_and_rotation(self):
        self.assertEqual(board(self.path), [])
        self.path.write_bytes(note().encode() + b"x" * 65536 + b"\n\xff\n" + note(2).encode()[:-1])
        self.assertEqual(board(self.path), [])
        with self.path.open("a") as out:
            out.write("\n")
        self.assertEqual(board(self.path)[0]["id"], "test-2")
        old = self.path.with_suffix(".old")
        self.path.rename(old)
        self.path.write_text(note(3))
        self.assertEqual(board(self.path)[0]["id"], "test-3")
        self.path.unlink()
        self.path.symlink_to(old)
        self.assertEqual(board(self.path), [])

    def test_public_fields_and_roles_only(self):
        names = (
            "Player",
            "Ideas",
            "Swarms",
            "Watch",
            "Factory Watch Infra",
            "Factory Watch",
            "Watch Infra",
        )
        valid = "".join(
            note(i, author=a, kind="plan", case="trial-4", private="drop")
            for i, a in enumerate(names)
        )
        invalid = (
            {"author": "Other"},
            {"id": True},
            {"text": "<b>note</b>"},
            {"text": "/private/dir"},
            {"case": "../file"},
            {"at": float("nan")},
            {"kind": {}},
        )
        self.path.write_text(valid + "".join(note(99, **bad) for bad in invalid))
        rows = board(self.path)
        self.assertEqual([x["author"] for x in rows], list(names))
        self.assertEqual(set(rows[0]), {"id", "at", "author", "text", "kind", "case"})


if __name__ == "__main__":
    unittest.main()
