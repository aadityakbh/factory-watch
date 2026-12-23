"""Offline checks for proposal selection. No saves or game installation required."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

if __package__:
    from . import labs, stopped
else:
    import labs
    import stopped


def encode(plan):
    return b"".join(json.dumps(r).encode() + b"\n" for r in plan)


class Suffixes(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        cp = Path(home.name) / "checkpoint-iny85lk0"
        cp.mkdir()
        self.engine = cp / "game"
        for path in (self.engine, cp / "start.zip", cp / "checkpoint.json"):
            path.touch()
        self.item = dict(
            name="extra178-10-joint-n-east",
            minutes=178,
            cp=cp,
            plan=[dict(action="extract", count=i) for i in (1, 2, 3, 4)],
        )
        self.key = stopped.identity(self.item, self.engine)
        self.assertIsNotNone(self.key)

    def test_through_stopped_action_inclusive(self):
        rows = self.item["plan"]
        evidence = 2, sha256(encode(rows[:3])).digest(), "prior"
        self.assertTrue(
            stopped.duplicate(rows[:3] + [dict(action="insert")], evidence, encode)
        )
        for i in range(3):
            alt = rows.copy()
            alt[i] = dict(alt[i], count=9)
            self.assertFalse(stopped.duplicate(alt, evidence, encode))
        self.assertFalse(stopped.duplicate(rows[:3], evidence, encode))
        self.assertFalse(stopped.duplicate(rows, None, encode))

    def test_short_and_long_pair_requires_same_inputs(self):
        alt = dict(self.item, name="extra178-10-joint-n-all")
        self.assertEqual(self.key, stopped.identity(alt, self.engine))
        self.assertNotEqual(
            self.key,
            stopped.identity(dict(alt, name="extra178-10-joint-s-all"), self.engine),
        )
        self.engine.write_bytes(b"changed")
        self.assertNotEqual(self.key, stopped.identity(alt, self.engine))
        (self.item["cp"] / "start.zip").unlink()
        self.assertIsNone(stopped.identity(alt, self.engine))

    def test_non_search_jobs_and_changed_clocks_are_not_filtered(self):
        for change in [
            dict(minutes=179),
            dict(proof=True),
            dict(retry=True),
            dict(control=True),
            dict(live_inputs={}),
            dict(plan=[dict(action="launch-rocket")]),
            dict(name="proof"),
            dict(cp=Path("another-save")),
        ]:
            self.assertIsNone(stopped.identity(dict(self.item, **change), self.engine))

    def test_cuts_need_complete_verified_receipts(self):
        for r in [
            dict(state="passed"),
            dict(state="cut", infrastructure=True),
            dict(state="cut", reason="approach", step=2),
        ]:
            self.assertIsNone(stopped.cut(self.item, r, self.item["cp"], None))


class LabRoute(unittest.TestCase):
    def test_restock_is_balanced_and_preserves_the_rest(self):
        base = [dict(step=i, request=dict(count=5)) for i in range(11246)]
        for north in range(4):
            for south in range(4):
                tail = labs._tail(base, (north, south))
                counts = [
                    r["request"]["count"] for r in tail if r["request"]["count"] != 5
                ]
                self.assertEqual(
                    counts,
                    ([north] * 4 if north else []) + ([south] * 4 if south else []),
                )
                self.assertEqual(
                    [r["step"] for r in tail],
                    list(range(labs.FIRST, labs.FIRST + len(tail))),
                )
                self.assertEqual(len(tail) - len(counts), len(base) - labs.FIRST)
        self.assertTrue(all(r["request"]["count"] == 5 for r in base))
