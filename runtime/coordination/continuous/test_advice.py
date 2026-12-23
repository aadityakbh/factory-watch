"""Portable examples cut down to the fields used by the adviser."""

from copy import deepcopy
import json
import unittest

if __package__:
    from .advice import recommend
else:
    from advice import recommend


def observed(tick, step, value):
    return dict(tick=tick, step=step, value=value)


class Advice(unittest.TestCase):
    def setUp(self):
        self.late = dict(
            id="checkpoint-7zqinhkf",
            scope="checkpoint",
            tick=640694,
            step=11478,
            counts=dict(acid=50, battery=0, cpu_made=4),
        )
        self.lesson = dict(
            id="checkpoint-9oq8ubh0",
            status="running",
            verifiedDecisions=1129472,
            verifiedThroughTick=1130222,
            lastObservedTick=1130196,
            completedActions=6653,
            milestones=dict(
                acid=observed(600832, 4260, 50), battery=observed(600832, 4260, 1)
            ),
            counts=dict(acid=50, battery=2),
            comparison=self.late,
        )
        self.report = dict(
            source=self.late["id"],
            verifiedFromStart="checkpoint-5iwyx5te",
            atTick=640694,
            processors=4,
            batteries=0,
            batteryResearchPairs=150,
            acidAfterProcessorsUpperBound=30,
            optimisticPacks=dict(red=131, green=127),
            minimumAdditionalPacks=dict(red=19, green=23),
        )

    def test_real_shortfall(self):
        original = deepcopy(self.lesson)
        result = recommend(self.lesson, battery=self.report)
        self.assertEqual(self.lesson, original)
        self.assertEqual(result["guard"], "science_shortfall")
        self.assertEqual(result["sourceStep"], 4260)
        self.assertEqual(result["sourceTick"], 600832)
        self.assertEqual(result["compareAtTick"], 640694)
        self.assertEqual(result["baseline"], 0)
        self.assertEqual(result["status"], "untested")
        self.assertIn("19 extra red", result["test"])
        self.assertIn("23 extra green", result["test"])
        self.assertIn("4 processors", result["success"])
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_stale_evidence_never_transfers(self):
        for change in (
            dict(source="checkpoint-other"),
            dict(processors=3),
            dict(atTick=640693),
            dict(optimisticPacks={"red": 150, "green": 150}),
            dict(minimumAdditionalPacks={"red": 1, "green": 1}),
        ):
            result = recommend(self.lesson, battery=self.report | change)
            self.assertEqual(result["guard"], "verify_research")
            self.assertNotIn("19 extra red", result["test"])

    def test_check_unlock_and_then_pipe_contents(self):
        self.assertEqual(recommend(self.lesson)["guard"], "verify_research")
        self.late["counts"]["battery_tech"] = True
        self.assertEqual(recommend(self.lesson)["guard"], "check_inputs")
        self.assertIn("20 acid", recommend(self.lesson)["test"])
        self.late["counts"]["battery"] = 1
        self.assertIsNone(recommend(self.lesson))

    def test_bad_receipts(self):
        for change in (
            dict(status="failed"),
            dict(verifiedDecisions=0),
            dict(lastObservedTick=600831),
            dict(completedActions=4259),
            dict(comparison=None),
            dict(counts=dict(acid=50, battery=0)),
        ):
            self.assertIsNone(recommend(self.lesson | change))
        for change in (
            dict(id=self.lesson["id"]),
            dict(tick=0),
            dict(counts=dict(battery=0, acid=True)),
            dict(counts=dict(battery=0, acid=0)),
            dict(counts=dict(acid=50, battery=False)),
        ):
            self.assertIsNone(recommend(self.lesson, self.late | change))

    def test_other_candidate_uses_its_own_clock(self):
        self.lesson["milestones"].update(
            blue=observed(412666, 3358, 2), blue_used=observed(412840, 3365, 1)
        )
        self.lesson["counts"].update(blue=4, blue_used=2)
        earlier = dict(
            id="checkpoint-5x7kaiof",
            tick=260003,
            step=5312,
            counts=dict(blue=132, blue_used=132),
        )
        d = recommend(self.lesson, earlier, battery=self.report)
        self.assertEqual(d["metric"], "blue_used")
        self.assertEqual(d["compareAtTick"], 260003)
        self.assertEqual(d["baseline"], 132)
        self.assertIn("batch", d["test"])
        earlier["counts"]["blue_used"] = 130
        self.assertIn("lab", recommend(self.lesson, earlier)["test"])

    def test_only_matching_prerequisites(self):
        self.lesson.update(
            verifiedDecisions=3154944,
            verifiedThroughTick=3155694,
            lastObservedTick=3155587,
            completedActions=20118,
        )
        self.lesson["milestones"].update(
            lds=observed(1785895, 10707, True), structures=observed(2006784, 12021, 1)
        )
        self.lesson["counts"].update(lds=True, structures=1)
        self.late["counts"].update(battery=1, lds=False, structures=0)
        self.assertIsNone(recommend(self.lesson))
        self.late["counts"]["lds"] = True
        self.assertEqual(recommend(self.lesson)["metric"], "structures")


if __name__ == "__main__":
    unittest.main()
