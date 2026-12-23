"""Cross-check the exported scheduler, replay and production records offline."""

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "analysis" / "swarm"


def rows(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class SwarmTests(unittest.TestCase):
    snapshot: dict
    ops: dict
    ledger: list[dict[str, str]]
    runs: dict[str, dict[str, str]]

    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))
        cls.ops = cls.snapshot["operations"]
        cls.ledger = rows("outcomes.csv")
        cls.runs = {r["run"]: r for r in cls.ledger}

    def test_scheduler_totals(self):
        self.assertEqual(len(self.runs), len(self.ledger))
        states = ("passed", "cut", "infrastructure", "pruned")
        self.assertEqual(
            Counter(r["state"] for r in self.ledger), {s: self.ops[s] for s in states}
        )
        attempts = [r for r in self.ledger if r["state"] != "pruned"]
        self.assertEqual(len(attempts), self.ops["terminal"])
        self.assertEqual(
            sum(bool(r["checkpoint"]) for r in attempts),
            self.ops["checkpoint_attempts"],
        )
        for state, key in zip(states[1:], ("causes", "system_causes", "skip_causes")):
            counts = Counter(r["cause"] for r in self.ledger if r["state"] == state)
            self.assertEqual(counts, {r["cause"]: r["count"] for r in self.ops[key]})

    def test_controlled_trials_overlap_only_for_the_original_batch(self):
        data = DATA.parents[1] / "runs" / "data"
        trials = json.loads((data / "trials.json").read_text(encoding="utf-8"))
        controls = json.loads((data / "controls.json").read_text(encoding="utf-8"))
        ids = {r["name"] for r in trials + controls}
        matching = [r for r in self.ledger if r["trial"] in ids]
        self.assertCountEqual(
            [r["trial"] for r in matching], [r["name"] for r in trials]
        )
        observed = {r["trial"]: r for r in matching}
        for trial in trials:
            row = observed[trial["name"]]
            self.assertEqual(row["state"], trial["state"])
            self.assertEqual(int(row["last_tick"]), trial["last_tick"])

    def test_linked_trials(self):
        for row in rows("industry-trials.csv"):
            run = self.runs[row["id"]]
            self.assertEqual((run["trial"], run["state"]), (row["name"], row["state"]))
        skipped = rows("skips.csv")
        self.assertCountEqual(
            [r["skipped_run"] for r in skipped],
            [r["run"] for r in self.ledger if r["cause"] == "Repeated blocked prefix"],
        )
        for pair in skipped:
            for key, state in (("prior_run", "cut"), ("skipped_run", "pruned")):
                run = self.runs[pair[key]]
                self.assertEqual(run["state"], state)
                self.assertEqual(
                    (run["checkpoint"], run["reason"]),
                    (pair["checkpoint"], pair["reason"]),
                )

    def test_matched_replays_started_from_the_beginning(self):
        replays = rows("replays.csv")
        self.assertEqual(len(replays), self.ops["matches_since_1648"])
        self.assertEqual(len({r["run"] for r in replays}), len(replays))
        for row in replays:
            run = self.runs[row["run"]]
            self.assertEqual((run["state"], run["checkpoint"]), ("passed", ""))
            self.assertEqual(run["target_minute"], row["minute"])
            self.assertEqual(int(row["decisions"]), 3600 * int(row["minute"]) - 751)

    def test_matched_comparisons_have_recorded_starts_and_deadlines(self):
        evidence = json.loads((DATA / "comparisons.json").read_text(encoding="utf-8"))
        self.assertEqual(evidence["as_of"], self.snapshot["captured_at"])
        replays = {r["run"]: r for r in rows("replays.csv")}
        observed: dict[str, dict] = {}
        for pair in evidence["comparisons"]:
            self.assertLess(pair["earlier_sample"]["minute"], pair["minute"])
            self.assertEqual(
                pair["matched_ticks_through_shared_actions"],
                pair["last_shared_action_tick"] - pair["checkpoint_tick"],
            )
            for variant in ("before", "after"):
                result = pair[variant]
                run = self.runs[result["run"]]
                self.assertEqual(run["trial"], result["route"])
                self.assertEqual(run["checkpoint"], pair["checkpoint"])
                self.assertEqual(run["state"], "passed")
                self.assertEqual(int(run["last_tick"]), result["last_action_tick"])
                self.assertEqual(
                    int(run["target_minute"]), result["recorded_to_minute"]
                )
                self.assertGreaterEqual(result["recorded_to_minute"], pair["minute"])
                self.assertGreaterEqual(
                    result["planned_actions"], pair["shared_actions_from_start"]
                )
                self.assertLessEqual(result["blue_used"], result["blue_delivered"])
                self.assertLessEqual(result["blue_delivered"], result["blue_made"])
                self.assertEqual(observed.setdefault(result["run"], result), result)
                if result["full_replay_run"]:
                    replay = replays[result["full_replay_run"]]
                    self.assertEqual(replay["route"], result["route"])
                    self.assertEqual(int(replay["actions"]), result["planned_actions"])
        self.assertEqual(len(observed), 7)

    def test_reference_is_sampled_every_two_minutes(self):
        industry = {r["minute"]: r for r in self.snapshot["industry"]}
        for row in self.snapshot["long_run"]:
            minute = row["minute"]
            for key in ("reference_blue_made", "reference_blue_used"):
                self.assertEqual(row[key] is None, minute % 2 == 1)
                if minute in industry:
                    self.assertEqual(row[key], industry[minute][key])


if __name__ == "__main__":
    unittest.main()
