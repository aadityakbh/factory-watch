"""Verify that malformed or out-of-order data cannot release a live order."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from relay import Link, put_once


def plans():
    moves = [
        dict(
            step=i, action="insert", accepted=True, request={"item": "coal", "count": 1}
        )
        for i in range(4)
    ]
    return {"scout": moves[:3], "follow": moves}


class LiveLink(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.link = Link(self.root, "scout", "follow", plans(), 1, 2)
        self.addCleanup(self.link.sock.close)
        self.link.folders["follow"] = self.root
        self.grant = Mock()
        self.link.grant = self.grant
        self.src = ("127.0.0.1", 1001)
        self.dst = ("127.0.0.1", 1002)

    def done(self, n):
        return dict(
            phase="done",
            action="insert",
            step=n,
            tick=100 + n,
            session=self.link.secret["scout"],
            before=json.dumps(dict(step=n - 1, event="done", queue=0, raw_tick=99 + n)),
        )

    def test_rejected_packets(self):
        a = self.done(1)
        for m in [
            7,
            [],
            None,
            {},
            dict(a, session="wrong"),
            self.done(2),
            dict(a, step=True),
            dict(a, action="craft"),
            dict(a, tick=100),
            dict(a, before="null"),
        ]:
            self.link.handle(m, self.src)
        self.link.handle(a, ("198.51.100.4", 1001))
        self.grant.assert_not_called()
        self.assertFalse(self.link.offers)

    def test_sequence_and_receiver(self):
        self.link.handle(self.done(1), self.src)
        self.link.handle(self.done(1), self.src)
        self.link.handle(self.done(2), ("127.0.0.1", 1007))
        self.grant.assert_called_once_with("follow", 1)
        self.link.handle(self.done(2), self.src)
        self.assertEqual(sorted(self.link.offers), [1, 2])
        for n in (1, 2):
            for phase in ["executed", "accepted", "executed"]:
                self.link.handle(
                    dict(
                        phase=phase,
                        step=n,
                        session=self.link.secret["follow"],
                        tick=n + 100,
                    ),
                    self.dst,
                )
        self.assertEqual(self.link.followers["follow"].done, {1, 2})

    def test_validate_inputs(self):
        altered = plans()
        altered["scout"][1] = dict(altered["scout"][1], action="craft")
        with self.assertRaises(ValueError):
            Link(self.root, "scout", "follow", altered, 1, 2)
        with self.assertRaises(ValueError):
            put_once("abcabc", "abc", "")
        with self.assertRaises(ValueError):
            put_once("abc", "x", "")
