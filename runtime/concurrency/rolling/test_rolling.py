"""Exercise rolling.serve with an in-memory queue and temporary receipts only."""

import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

if __package__:
    from . import rolling
else:
    import rolling


def encode(plan):
    return b"".join(json.dumps(row, sort_keys=True).encode() + b"\n" for row in plan)


def promoted(row):
    return row.get("promoted", row.get("won"))


class Rolling(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.state = self.root / "rolling"
        self.state.mkdir()
        self.stop = self.state / "STOP"
        self.log = self.state / "early.jsonl"
        self.source = self.root / "source"
        self.cp = self.source / "checkpoint-base"
        self.cp.mkdir(parents=True)
        # The supervisor checks generator availability before load.
        (self.root / "early.py").touch()
        self.control = self.source / "control"
        self.control.mkdir()
        rolling.put(self.control / "metadata.json", {"name": "control"})
        rolling.put(
            self.control / "supply-result.json",
            dict(minute=38, state="passed", score=[5, 2]),
        )
        self.parents = []
        self.batches = []
        self.outcomes = {}

    def group(self, plans, *, minutes, cap, cp, prune):
        self.assertEqual((minutes, cp, prune), (38, self.cp, False))
        self.assertLessEqual(len(plans), cap)
        self.batches.append(list(plans))
        results = {}
        for label, plan in plans.items():
            move = plan[0]["move"]
            state, score = self.outcomes[move]
            folder = self.root / "experiments" / ("checkpoint-" + label)
            folder.mkdir(parents=True)
            body = encode(plan)
            (folder / "plan.jsonl").write_bytes(body)
            metadata = dict(
                name=label,
                parent=cp.name,
                route_source=hashlib.sha256(body).hexdigest(),
            )
            rolling.put(folder / "metadata.json", metadata)
            result = dict(
                id=folder.name,
                minute=minutes,
                checkpoint=cp.name,
                state=state,
                score=score,
            )
            rolling.put(folder / "supply-result.json", result)
            results[label] = result
        if len(self.batches) >= len(self.rounds):
            # Simulate a stop arriving with results in flight.
            self.stop.touch()
        return results

    def serve(self, *rounds):
        self.rounds = rounds
        self.batches.clear()
        self.parents.clear()

        def candidates(source, *, parent):
            self.assertEqual(source, self.source)
            self.parents.append(parent)
            for name, move in rounds[len(self.batches)]:
                yield dict(
                    name=name,
                    plan=[{"move": move}],
                    cp=self.cp,
                    minutes=38,
                    why="fixture",
                )

        def score(folder):
            result = rolling.read(folder / "supply-result.json")
            self.assertEqual(result["state"], "passed")
            return tuple(result["score"])

        mod = dict(control=lambda _: self.control, candidates=candidates, score=score)
        queue = SimpleNamespace(encode=encode, group=self.group)
        with (
            patch.object(rolling, "HERE", self.root),
            patch.object(rolling, "DISK_FLOOR", 0),
            patch.object(rolling, "load", return_value=mod),
            patch.object(
                rolling.time, "sleep", side_effect=AssertionError("unexpected retry")
            ),
            patch.object(rolling, "print", create=True),
        ):
            rolling.serve("early", self.source, self.root, self.state, queue)
        self.assertEqual(rolling.read(self.state / "early.json")["state"], "stopped")

    def test_best_measured_plan_becomes_parent_and_ties_do_not_replace_it(self):
        self.outcomes = {
            "a": ("passed", [6, 1]),
            "b": ("passed", [6, 3]),
            "c": ("cut", [100, 100]),
            "d": ("passed", [6, 3]),
            "e": ("passed", [5, 99]),
            "f": ("passed", [7, 0]),
        }
        self.serve(
            [("good", "a"), ("best", "b"), ("alias", "b"), ("failed", "c")],
            [("repeated", "b"), ("retried-cut", "c"), ("tie", "d"), ("worse", "e")],
            [("next", "f")],
        )
        self.assertEqual(
            self.batches,
            [
                ["loop-good", "loop-best", "loop-failed"],
                ["loop-tie", "loop-worse"],
                ["loop-next"],
            ],
        )
        self.assertEqual(self.parents, [None, [{"move": "b"}], [{"move": "b"}]])
        rows = list(rolling.rows(self.log))
        self.assertEqual(
            [row["name"] for row in rows if promoted(row)], ["best", "next"]
        )
        self.assertEqual(len({row["key"] for row in rows}), 6)
        self.assertIsNone(rows[2]["score"])
        self.assertEqual(rows[-1]["parent"], "loop-best")
        self.assertEqual(rows[-1]["previous"], [6, 3])

    def test_resume_uses_legacy_winner_and_skips_renamed_plan(self):
        self.outcomes = {"a": ("passed", [6, 1]), "b": ("passed", [6, 0])}
        self.serve([("first", "a")])
        (winner,) = rolling.rows(self.log)
        winner["won"] = promoted(winner)
        winner.pop("promoted", None)
        self.log.write_bytes(encode([winner]))
        self.stop.unlink()
        self.serve([("renamed", "a"), ("second", "b")])
        self.assertEqual(self.parents, [[{"move": "a"}]])
        self.assertEqual(self.batches, [["loop-second"]])
        self.assertEqual(
            [promoted(row) for row in rolling.rows(self.log)], [True, False]
        )

    def test_stop_already_present_submits_nothing(self):
        self.stop.touch()
        self.serve()
        self.assertEqual(self.parents, [])
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
