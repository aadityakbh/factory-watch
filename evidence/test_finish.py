"""Run with python3 -B -m unittest discover -s evidence -p test_finish.py.

Set FACTORY_WATCH_ARCHIVE to the original 1e4b5be7 archive to include the
archived DNF. All other tests use invented receipts and a dummy final ZIP.
"""
import json
import os
import shutil
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

if __package__:
    from . import finish as f
else:
    import finish as f


def put(path, obj):
    path.write_bytes((json.dumps(obj, ensure_ascii=False) + "\n").encode())
    return f.sha(path.read_bytes())


def ledger(path, *items):
    path.write_text("".join(json.dumps(item) + "\n" for item in items), encoding="utf-8")


def when(seconds):
    instant = datetime(2026, 12, 21, tzinfo=timezone.utc) + timedelta(seconds=seconds)
    return instant.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Synthetic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.archive = Path(tmp.name).resolve() / "example"
        self.lane = self.archive / "test101"
        self.folder = self.lane / "runs/example"
        self.workspace = self.folder / "workspace"
        self.workspace.mkdir(parents=True)
        m, hashes = f.contract("jehor")
        self.spec = dict(id="rocket-test101", title="Fixture", task="Synthetic example only",
                         completion="rocket-launched", map_gen={"seed": m["seed"]}, always_day=False,
                         starting_items="freeplay", sample_seconds=2,
                         max_seconds=57600, milestones=f.load(f.GAME / "milestones.json"))
        spec_hash = put(self.archive / "rocket-test101.json", self.spec)
        self.roster = dict(key="test101", category="practice", reference="jehor", role="challenger",
                           agents=1, version="2.1.28", source_version="2.0.28", target_seconds=6161,
                           record_eligible=False, baseline_sha256=m["baseline"], raw_init_sha256=m["initial"])
        self.meta = dict(self.roster, source_sha256=m["source"], release_sha256=f.RELEASE,
                         control_mod_sha256=hashes["control_mod"], benchmark_sha256=spec_hash,
                         roster_sha256=put(self.lane / "roster.json", self.roster))
        self.stamp = dict(started_at=when(0), start_hr_ns="100000", actor_sha256="b"*64,
                          practice_sha256=put(self.lane / "practice.json", self.meta))
        clock = put(self.lane / "practice-clock.json", self.stamp)
        for dest in (self.lane / "baseline.zip", self.folder / "game.zip"):
            shutil.copyfile(f.ROOT / "initial-practice/jehor-practice.zip", dest)
        for original in ("factorio.py", "runs/run_template/AGENTS.md"):
            shutil.copyfile(f.GAME / "runner" / original, self.workspace / Path(original).name)
        for name in "automation logistic military chemical production utility space".split():
            pack = name + "-science-pack"
            self.spec["milestones"].append(dict(id="research:"+pack, kind="research", name=pack,
                                                label=name.capitalize()+" science research"))
        hashes["benchmark"] = f.sha(json.dumps(self.spec, separators=(",", ":")).encode())
        put(self.folder / "benchmark.json", self.spec)
        mods = {"base": "2.1.28", "autorio-control": "1.0.0"}
        bonuses = dict(reach_bonus=0, build_bonus=0, run_bonus=0, mine_bonus=0, craft_bonus=0)
        player = dict(stock={"wood": 1, "stone-furnace": 1, "burner-mining-drill": 1},
                      resource=2.7, reach=10, build=10, resource_bonus=0, ammo=2, pistol=1, **bonuses)
        setup = dict(player=player, mods=mods, seed=m["seed"], controls=m["controls"], peaceful=False,
                     pollution=False, evolution=True, expansion=True, practice_intro=True,
                     practice_empty=True, character_destructible=True, tech_price=1, cliffs=40,
                     always_day=False, freeze_daytime=False, width=433, height=641, **bonuses)
        state = dict(tick=800, character=True, player="Autorio", connected=1, speed=1, paused=True,
                     cheat_mode=False, continued=False, finished=False, rockets=0, production={},
                     consumption={}, fluids_produced={}, fluids_consumed={}, research={})
        self.start = dict(state, setup_audit=setup)
        initial = dict(state, paused=False, tick=860, research={"rocket-silo": True})
        self.latest = dict(initial, tick=980, launch_tick=970, rockets=1, finished=True)
        self.samples = []
        self.entries = []
        marks = {}
        for snap, t, key in ((initial, 1, "rocket-silo"), (self.latest, 3, "rocket-launched")):
            marks[key] = dict(wall_seconds=t, game_ticks=t*60, observed_at=when(15+t))
            self.entries.append(dict(next(m for m in self.spec["milestones"] if m["id"] == key), **marks[key]))
            self.samples.append(dict(snap, **marks[key], process_wall_seconds=t+13,
                                     practice_wall_seconds=t+15, production_per_game_minute={}))
        self.order = dict(phase="submitted", at=when(16.1), created_at=when(16.1), status="queued",
                          job_id="synthetic-launch", action="launch-rocket", results=[],
                          idempotency_key="example", payload={"targets": [{"x": 2, "y": 3}]})
        self.receipt = dict(self.order, phase="finished", at=when(16.4), started_at=when(16.2),
                            completed_at=when(16.4), status="completed", error=None,
                            cancel_requested=False, results=[dict(name="rocket-silo", x=2, y=3, ok=True,
                                                                  launch_initiated=True)])
        with zipfile.ZipFile(self.folder / "final.zip", "w") as z:
            z.writestr("autorio-final/level.dat0", "synthetic fixture, not a real save")
        checkpoint = self.folder / f.CHECKPOINT
        checkpoint.parent.mkdir(parents=True)
        shutil.copyfile(self.folder / "final.zip", checkpoint)
        cp = dict(segment=1, saved_at=when(19), file=f.CHECKPOINT, sha256=f.sha(checkpoint.read_bytes()))
        seg = dict(index=1, started_at=when(15), ended_at=when(20), start_seconds=0,
                   end_seconds=3.1, save_file=f.CHECKPOINT, state="completed")
        counts = dict(submitted=1, completed=1, partial_failures=0, failed=0, cancelled=0)
        self.run = dict(id="example", agent="codex", benchmark=self.spec, state="completed",
                        practice_started_at=when(0), practice_sha256=clock, practice_wall_seconds=18,
                        versions=dict(factorio="Version: 2.1.28 (synthetic)"), hashes=hashes,
                        baseline=self.start, baseline_tick=800, latest=self.latest, milestones=marks,
                        segments=[seg], created_at=when(1), started_at=when(15), ended_at=when(20),
                        elapsed_seconds=3.1, checkpoint=cp, actions=counts, max_seconds=57600)

    def inspect(self):
        put(self.folder / "run.json", self.run)
        ledger(self.folder / "jobs.jsonl", self.order, self.receipt)
        ledger(self.folder / "telemetry.jsonl", *self.samples)
        ledger(self.folder / "milestones.jsonl", *self.entries)
        result = f.check(self.archive)
        self.assertIs(result["record_eligible"], False)
        return result

    def invalid(self):
        result = self.inspect()
        self.assertEqual(result["status"], "invalid", result)
        self.assertIs(result["verified_finish"], False)

    def test_matching_evidence(self):
        result = self.inspect()
        self.assertEqual(result["status"], "verified_practice_finish", result)
        self.assertEqual(result["seconds_to_observed_victory"], 18)
        self.assertEqual(result["launch_job"], self.order["job_id"])
        self.assertEqual(result, f.check(self.folder))
        self.assertEqual(result, f.check(self.lane))

    def test_setup_cannot_be_cut_out_of_timing(self):
        self.stamp["started_at"] = self.run["practice_started_at"] = when(-6143)
        self.run["practice_sha256"] = put(self.lane / "practice-clock.json", self.stamp)
        for sample in self.samples:
            sample["practice_wall_seconds"] += 6143
        self.run["practice_wall_seconds"] = 6161
        result = self.inspect()
        self.assertTrue(result["verified_finish"], result)
        self.assertFalse(result["beat_practice_target"])

    def test_pending_attempt(self):
        self.run["state"] = "running"
        self.invalid()

    def test_baseline_substitution(self):
        for file in (self.lane / "baseline.zip", self.folder / "game.zip"):
            before = file.read_bytes()
            file.write_bytes(b"substitute")
            self.invalid()
            file.write_bytes(before)

    def test_changed_metadata(self):
        self.meta["reference"] = "zaspar"
        put(self.lane / "practice.json", self.meta)
        self.invalid()

    def test_forged_setup(self):
        self.start["setup_audit"]["player"]["craft_bonus"] = 1
        self.invalid()

    def test_fake_clock(self):
        self.samples[1]["practice_wall_seconds"] = self.run["practice_wall_seconds"] = 5
        self.invalid()

    def test_second_segment(self):
        self.run["segments"] *= 2
        self.invalid()

    def test_paused_or_cheating(self):
        for k, value in (("speed", 2), ("paused", True), ("cheat_mode", True), ("continued", True)):
            with self.subTest(k=k):
                original = self.samples[0][k]
                self.samples[0][k] = value
                self.invalid()
                self.samples[0][k] = original

    def test_fake_launch(self):
        result = self.receipt["results"][0]
        for k, value in (("ok", 1), ("launch_initiated", False), ("x", 3), ("name", "furnace")):
            with self.subTest(k=k):
                original = result[k]
                result[k] = value
                self.invalid()
                result[k] = original

    def test_unpaired_receipt(self):
        self.receipt["job_id"] = "other-launch"
        self.invalid()

    def test_changed_request(self):
        self.receipt["payload"] = {"targets": [{"x": 1, "y": 3}]}
        self.invalid()

    def test_backdated_event(self):
        self.latest["launch_tick"] = self.samples[-1]["launch_tick"] = 840
        self.invalid()

    def test_late_receipt(self):
        self.receipt["completed_at"] = self.receipt["at"] = when(18.1)
        self.invalid()

    def test_no_actual_victory(self):
        for key, bad in (("finished", False), ("rockets", 0), ("launch_tick", 800),
                         ("launch_tick", 981), ("launch_tick", None)):
            with self.subTest(key=key, bad=bad):
                old = self.latest[key]
                self.latest[key] = self.samples[1][key] = bad
                self.invalid()
                self.latest[key] = self.samples[1][key] = old

    def test_changed_milestone(self):
        self.entries[-1]["wall_seconds"] = 0.5
        self.invalid()

    def test_save_substitution(self):
        for file in (self.folder / "final.zip", self.folder / f.CHECKPOINT):
            before = file.read_bytes()
            file.write_bytes(b"substitute")
            self.invalid()
            file.write_bytes(before)

    def test_path_redirection(self):
        self.run["checkpoint"]["file"] = "../untrusted"
        self.invalid()


@unittest.skipUnless(os.environ.get("FACTORY_WATCH_ARCHIVE"), "Archived test101 was not supplied")
class ArchivedRun(unittest.TestCase):
    def test_archived_dnf(self):
        report = f.check(os.environ["FACTORY_WATCH_ARCHIVE"])
        self.assertEqual(report["status"], "dnf", report)
        self.assertTrue(report["run_id"].endswith("-1e4b5be7"))
        self.assertEqual(report["state"], "stopped")
        self.assertIsNone(report["launch_job"])
        self.assertFalse(report["record_eligible"])
        self.assertFalse(report["verified_finish"])
        self.assertAlmostEqual(report["setup_seconds"], 63.448, places=3)
        self.assertTrue(report["checkpoint_sha256"].startswith("b0bc9074"))


if __name__ == "__main__":
    unittest.main()
