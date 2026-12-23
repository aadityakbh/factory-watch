import os
import unittest
from pathlib import Path

if __package__:
    from . import swings
else:
    import swings


class Swings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = swings.read(Path(__file__).with_name("swings.json"))
        cls.runs = cls.data["runs"]
        cls.focus = cls.runs[0]["intervals"]

    def test_reversed_objectives(self):
        for run in self.runs:
            pair = run["intervals"]["switchToDrills"]
            self.assertTrue(pair["recordReversed"])
            self.assertGreater(pair["leadSeconds"][0], 0)
            self.assertLess(pair["leadSeconds"][1], 0)
            self.assertNotIn("extraSeconds", pair)
        self.assertEqual(self.focus["switchToDrills"]["leadSeconds"], [105.1, -59.53])

    def test_shared_prefix(self):
        self.assertEqual(len(self.runs), 7)
        self.assertEqual(len(swings.distinct(self.runs, "burners")), 1)
        self.assertEqual(len(swings.distinct(self.runs, "electric")), 6)
        self.assertEqual(
            self.focus["burners"]["actions"]["seconds"]["missingBurner"], 18.77
        )
        for item in swings.distinct(self.runs, "electric").values():
            self.assertGreaterEqual(item["extraSeconds"], 144.6)
            self.assertGreaterEqual(item["actions"]["seconds"]["coal"], 156.73)

    def test_exact_interval(self):
        d = self.focus["electric"]
        self.assertEqual(d["extraSeconds"], (70838 - 51456 - 67176 + 56470) / 60)
        self.assertEqual(d["builds"]["transport-belt"], [32, 168])
        self.assertEqual(d["builds"]["inserter"], [8, 59])
        self.assertEqual([r["moved"] for r in d["actions"]["longest"]], [60, 41, 33])

    def test_common_minute(self):
        samples = [r["at44"] for r in self.runs if "at44" in r]
        self.assertEqual([row["greenUsed"] for row in samples], [535, 336, 353, 354])
        self.assertEqual({row["record"] for row in samples}, {639})
        self.assertEqual(samples[0]["addedSince34"], 322)
        self.assertEqual(samples[0]["recordAddedSince34"], 578)
        self.assertLess(samples[0]["leadSeconds"], 0)
        self.assertTrue(all(row["leadSeconds"] > 0 for row in samples[1:]))

    def test_bounds(self):
        a = dict(
            label="100",
            us=104400,
            ref=129600,
            usFrom=100800,
            refFrom=122400,
            approx=True,
        )
        b = dict(
            label="500",
            us=154800,
            ref=151200,
            usFrom=151200,
            refFrom=144000,
            approx=True,
        )
        interval = swings.comparison(a, b, True)
        self.assertEqual(interval["extraBoundsSeconds"], [300, 660])
        self.assertEqual(self.focus["green"]["extraBoundsSeconds"], [300, 660])
        self.assertNotIn("extraSeconds", interval)
        self.assertEqual(self.focus["blue"]["extraBoundsSeconds"], [420, 780])

    def test_decision_window(self):
        lines = [b"0 0 approach", b"1 0 done", b"2 1 idle"]
        plan = [dict(action="insert", request=dict(item="coal"))]
        done = [dict(raw_tick=752, moved=8)]
        task = swings.activity(lines, plan, done, 751, 753)
        self.assertEqual(task["seconds"], dict(coal=0.03, approach=0.02))
        self.assertEqual(task["longest"][0]["moved"], 8)
        with self.assertRaisesRegex(ValueError, "duplicated"):
            swings.activity(lines[::-1], plan, done, 751, 753)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            swings.activity(lines, plan, done, 751, 755)

    @unittest.skipUnless(os.getenv("FACTORY_ARCHIVE"), "Original archives unavailable")
    def test_real_archive(self):
        root = Path(os.environ["FACTORY_ARCHIVE"]).resolve()
        self.assertEqual(swings.report(root), self.data)


if __name__ == "__main__":
    unittest.main()
