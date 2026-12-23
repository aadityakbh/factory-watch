"""Offline audits for the continuous runner. Uses tiny local fixtures, never Factorio."""

from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __package__:
    from . import continuous as runner
else:
    import continuous as runner


PREFIX = b"0 walk\n1 walk\n2 build\n3 craft\n"
ENDING = b"4 order\n5 wait\n6 launch\n7 confirm\n"
TRACE = PREFIX + ENDING


def document(path, row):
    path.write_bytes(json.dumps(row).encode() + b"\n")


class Continuous(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.controls = root / "controls"
        self.sprint = root / "sprint"
        self.game = self.controls / "experiments/checkpoint-test"
        self.output = self.game / "profile/script-output"
        self.output.mkdir(parents=True)
        mod = self.game / runner.MOD
        mod.mkdir(parents=True)
        fixtures = {
            "START": self.game / "start.zip",
            "ROUTE": mod / "route.lua",
            "ACTOR": mod / "curriculum.lua",
            "CONTROL": mod / "control.lua",
        }
        digests = {}
        for key, path in fixtures.items():
            path.write_bytes(key.encode())
            digests[key] = sha256(key.encode()).hexdigest()
        constants = patch.multiple(
            runner,
            PREFIX_BYTES=len(PREFIX),
            LAST=2,
            TRACE_SHA=sha256(TRACE).hexdigest(),
            **digests,
        )
        constants.start()
        self.addCleanup(constants.stop)
        self.audit = runner.Audit(self.game, self.sprint)
        for reference in (self.audit.before, self.audit.after):
            reference.parent.mkdir(parents=True)
        # The old attempt continued differently beyond the verified splice.
        self.audit.before.write_bytes(PREFIX + b"4 old route\n")
        self.audit.after.write_bytes(ENDING)
        self.process = SimpleNamespace(returncode=0)
        self.console = self.game / "console.log"
        self.console.write_bytes(b"Test passed at tick 758\n")
        self.event = dict(
            step=2,
            player=1,
            finished=True,
            silo=41,
            order_tick=755,
            launch_tick=757,
            rockets=0,
        )
        self.fired = dict(
            order_tick=755,
            launch_tick=757,
            silo=41,
            rockets=1,
            finished=True,
            finished_now=False,
            continuing=True,
        )
        self.route = dict(
            step=2,
            raw_tick=758,
            event="done",
            action="launch-rocket",
            launch=self.fired,
        )
        self.flow = dict(
            step=2, raw_tick=758, event="done", rocket_parts=100, launched=1, silo=True
        )
        self.ascent = self.output / "ascent.jsonl"
        self.routes = self.output / "route.jsonl"
        self.flows = self.output / "flows.jsonl"
        # The native single event has no trailing newline.
        self.ascent.write_bytes(json.dumps(self.event).encode())
        document(self.routes, self.route)
        document(self.flows, self.flow)

    def judge(self):
        return runner.judge(self.game, self.process, self.audit)

    def record(self, data=TRACE):
        self.audit.out.write_bytes(data)
        self.audit.poll()

    def test_incremental_splice_partial_lines_and_repeated_reads(self):
        audit = self.audit
        audit.poll()  # The first heartbeat can precede creation of the log.
        self.assertEqual(audit.size, 0)
        start = 0
        for end in [3, len(PREFIX) - 2, len(PREFIX) + 4, len(TRACE) - 1, len(TRACE)]:
            with audit.out.open("ab") as output:
                output.write(TRACE[start:end])
            audit.poll()
            audit.poll()
            self.assertTrue(audit.same)
            self.assertEqual(audit.size, end)
            self.assertEqual(audit.ticks, TRACE[:end].count(b"\n"))
            self.assertEqual(audit.matched, audit.ticks)
            self.assertEqual(audit.hash.hexdigest(), sha256(TRACE[:end]).hexdigest())
            start = end
        self.assertEqual(self.judge(), 757)  # Victory precedes the final counter.

    def test_mismatch_on_either_side_is_permanent(self):
        for offset in (0, len(PREFIX) - 2, len(PREFIX), len(TRACE) - 2):
            with self.subTest(offset=offset):
                self.audit = runner.Audit(self.game, self.sprint)
                changed = TRACE[:offset] + b"!" + TRACE[offset + 1 :]
                self.record(changed[:-1])
                with self.audit.out.open("ab") as output:
                    output.write(changed[-1:])
                self.audit.poll()
                self.assertFalse(self.audit.same)
                self.assertLess(self.audit.matched, self.audit.ticks)
                self.assertEqual(
                    self.audit.hash.hexdigest(), sha256(changed).hexdigest()
                )
                with self.assertRaises(ValueError):
                    self.judge()

    def test_short_reference_cannot_validate_a_longer_controller_log(self):
        self.audit.after.write_bytes(ENDING[:-1])
        self.record()
        self.assertFalse(self.audit.same)
        with self.assertRaises(ValueError):
            self.judge()

    def test_incomplete_controller_line_does_not_count_as_a_tick(self):
        self.record(TRACE[:-1])
        self.assertEqual(self.audit.ticks, 7)
        with self.assertRaises(ValueError):
            self.judge()

    def test_shortened_controller_log_after_poll_invalidates_completion(self):
        self.record()
        self.audit.out.write_bytes(PREFIX)
        with self.assertRaises(ValueError):
            self.audit.poll()
            self.judge()

    def test_replaced_controller_log_of_same_size_is_rejected(self):
        self.record()
        replacement = self.output / "new.txt"
        replacement.write_bytes(TRACE.replace(b"walk", b"stop"))
        replacement.replace(self.audit.out)
        with self.assertRaises(ValueError):
            self.audit.poll()
            self.judge()

    def test_rewriting_earlier_bytes_in_place_is_rejected(self):
        self.record()
        self.audit.out.write_bytes(TRACE.replace(b"walk", b"stop"))
        with self.assertRaises(ValueError):
            self.judge()

    def test_reference_and_controller_cannot_drift_together(self):
        changed = ENDING.replace(b"order", b"other")
        self.audit.after.write_bytes(changed)
        self.record(PREFIX + changed)
        self.assertTrue(self.audit.same)
        with self.assertRaises(ValueError):
            self.judge()

    def test_matching_prefix_does_not_prove_the_entire_recorded_ending(self):
        self.audit.after.write_bytes(ENDING + b"8 more\n")
        self.record()
        with self.assertRaises(ValueError):
            self.judge()

    def test_native_event_and_fired_receipt_must_agree(self):
        self.record()
        for changes in [
            dict(step=1),
            dict(player=2),
            dict(finished=False),
            dict(silo=23),
            dict(order_tick=753),
            dict(launch_tick=756),
        ]:
            with self.subTest(changes=changes):
                document(self.ascent, dict(self.event, **changes))
                with self.assertRaises(ValueError):
                    self.judge()
        document(self.ascent, self.event)
        for changes in [dict(rockets=0), dict(finished=False), dict(continuing=False)]:
            with self.subTest(changes=changes):
                document(
                    self.routes, dict(self.route, launch=dict(self.fired, **changes))
                )
                with self.assertRaises(ValueError):
                    self.judge()

    def test_final_flow_must_confirm_the_same_completed_action(self):
        self.record()
        for changes in [
            dict(launched=0),
            dict(rocket_parts=99),
            dict(step=1),
            dict(event="blocked"),
            dict(silo=False),
            dict(raw_tick=759),
        ]:
            with self.subTest(changes=changes):
                document(self.flows, dict(self.flow, **changes))
                with self.assertRaises(ValueError):
                    self.judge()

    def test_rocket_counter_must_be_later_than_native_event(self):
        self.record()
        document(self.ascent, dict(self.event, launch_tick=758))
        document(
            self.routes, dict(self.route, launch=dict(self.fired, launch_tick=758))
        )
        with self.assertRaises(ValueError):
            self.judge()

    def test_terminal_check_cannot_fall_back_to_an_older_valid_row(self):
        self.record()
        for path in (self.routes, self.flows):
            saved = path.read_bytes()
            for tail in (b'{"event":"cut"', b"bad json\n"):
                with self.subTest(path=path.name, tail=tail):
                    path.write_bytes(saved + tail)
                    with self.assertRaises(ValueError):
                        self.judge()
            path.write_bytes(saved)

    def test_engine_failure_restore_or_missing_success_precludes_credit(self):
        self.record()
        self.process.returncode = 1
        with self.assertRaises(ValueError):
            self.judge()
        self.process.returncode = 0
        for line in (b"Test passed at tick 758\nRESTORE save\n", b"Goodbye\n"):
            self.console.write_bytes(line)
            with self.assertRaises(ValueError):
                self.judge()

    def test_replaced_inputs_are_rejected(self):
        self.record()
        mod = self.game / runner.MOD
        for path in (
            self.game / "start.zip",
            mod / "route.lua",
            mod / "control.lua",
            mod / "curriculum.lua",
        ):
            with self.subTest(path=path.name):
                saved = path.read_bytes()
                path.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    self.judge()
                path.write_bytes(saved)

    def test_recheck_reads_only_completed_records_and_never_rewrites_them(self):
        self.record()
        pointer = self.controls / "continuous.json"
        document(pointer, dict(state="running"))
        with self.assertRaisesRegex(ValueError, "No completed"):
            runner.verify_completed(self.controls, self.sprint)
        mode = "continuous practice"
        status = dict(
            id=self.game.name,
            start=100,
            start_sha=runner.START,
            state="completed",
            mode=mode,
            launches=1,
            parts=100,
            raw_tick=758,
            launch_tick=757,
            matched=True,
            action=2,
            last=2,
            decisions=8,
            verified_prefix_ticks=8,
        )
        result = dict(
            id=self.game.name,
            state="passed",
            step=2,
            start=100,
            last_tick=758,
            continuous=True,
            checkpoint=None,
            decision=runner.TRACE_SHA,
            measured=dict(tick=758, rocket_parts=100, launched=1),
        )
        document(pointer, status)
        document(self.game / "from-start.json", status)
        document(
            self.game / "metadata.json", dict(save=runner.START, mode=mode, last=2)
        )
        document(
            self.game / "decision-audit.json",
            dict(
                decision_sha256=runner.TRACE_SHA, state="identical", ticks=8, matched=8
            ),
        )
        final = self.game / "supply-result.json"
        document(final, result)

        def snapshot():
            return {
                p: (p.stat().st_mtime_ns, p.read_bytes())
                for p in self.controls.rglob("*")
                if p.is_file()
            }

        before = snapshot()
        report = runner.verify_completed(self.controls, self.sprint)
        self.assertEqual(snapshot(), before)
        self.assertEqual(
            report,
            dict(
                id=self.game.name,
                launch_tick=757,
                counter_tick=758,
                decision_sha256=runner.TRACE_SHA,
            ),
        )
        for edits in (
            dict(decision="a" * 64),
            dict(checkpoint="restored"),
            dict(state="cut"),
        ):
            with self.subTest(edits=edits):
                document(final, dict(result, **edits))
                with self.assertRaises(ValueError):
                    runner.verify_completed(self.controls, self.sprint)


if __name__ == "__main__":
    unittest.main()
