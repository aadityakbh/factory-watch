"""Regression tests for trace reconstruction and trial summaries."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from factorio_search.evidence import check_files, verify_traces

DATA = Path(__file__).resolve().parents[1] / "runs" / "data"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.trials = json.loads((DATA / "trials.json").read_text(encoding="utf-8"))

    def test_full_archive(self):
        self.assertEqual(verify_traces(DATA, self.trials), 3581)
        controls = json.loads((DATA / "controls.json").read_text(encoding="utf-8"))
        self.assertEqual(len(controls), 5)
        all_rows = self.trials + controls
        total_events = sum(
            len(path.read_bytes().splitlines()) - 1
            for path in (DATA / "traces").glob("*.jsonl")
        )
        self.assertEqual(verify_traces(DATA, all_rows), total_events)

    def test_checkpoint_action_timeout(self):
        trial = next(r for r in self.trials if r["state"] == "cut")
        path = Path("traces") / f"{trial['name']}.jsonl"
        rows = [json.loads(s) for s in (DATA / path).read_text().splitlines()]
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / "traces").mkdir()
            shutil.copy(DATA / "checkpoint.json", folder)
            rows[-2]["raw_tick"] += 1
            (folder / path).write_text(
                "\n".join(map(json.dumps, rows)), encoding="utf-8"
            )
            # Even matching the edited summary cannot authorize a late timeout.
            with self.assertRaisesRegex(ValueError, "timeout"):
                verify_traces(folder, [trial | {"last_tick": rows[-2]["raw_tick"]}])

    def test_manifest_detects_deleted_wait_and_position_edit(self):
        check_files(DATA)
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "data"
            shutil.copytree(DATA, folder)
            path = folder / "traces" / "uct68-1-0.jsonl"
            original = path.read_bytes()
            wait = next(
                line
                for line in original.splitlines(keepends=True)
                if json.loads(line)["event"] == "wait"
            )
            for changed in (
                original.replace(wait, b"", 1),
                original.replace(b"13.44140625", b"100000", 1),
            ):
                path.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
                    check_files(folder)
            path.unlink()
            with self.assertRaisesRegex(ValueError, "uct68-1-0"):
                check_files(folder)

    def test_route_and_endpoints(self):
        trial = self.trials[0]
        n, sites, first, second, *rest = trial["route"]
        for change in (
            {"route": [n, sites, second, first, *rest]},
            {"route": [n + 1, *trial["route"][1:]]},
            {"green_used": 0},
            {"research_pct": 0},
            {"last_tick": 0},
        ):
            with (
                self.subTest(change=change),
                self.assertRaisesRegex(ValueError, trial["name"]),
            ):
                verify_traces(DATA, [trial | change])

    def test_cut_has_no_minute_68_metrics(self):
        trial = next(row for row in self.trials if row["state"] == "cut")
        with self.assertRaisesRegex(ValueError, "iron"):
            verify_traces(DATA, [trial | {"iron": 1}])

    def test_corrupt_trace(self):
        trial = self.trials[0]
        relative = Path("traces") / f"{trial['name']}.jsonl"
        lines = (DATA / relative).read_text(encoding="utf-8").splitlines()
        transfer_index = next(
            i for i, line in enumerate(lines) if "moved" in json.loads(line)
        )
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / "traces").mkdir()
            (folder / "checkpoint.json").write_bytes(
                (DATA / "checkpoint.json").read_bytes()
            )
            for index, update, message in [
                (0, {"request": {"item": "inserter", "count": 1}}, "request"),
                (1, {"raw_tick": 210758}, "tick"),
                (2, {"step": 3714}, "step"),
                (transfer_index, {"moved": 0}, "transfer count"),
                (-1, {"tick": 244799}, "measurement"),
            ]:
                with (
                    self.subTest(update=update),
                    self.assertRaisesRegex(ValueError, message),
                ):
                    changed = lines.copy()
                    changed[index] = json.dumps(json.loads(changed[index]) | update)
                    (folder / relative).write_text("\n".join(changed), encoding="utf-8")
                    verify_traces(folder, [trial])
