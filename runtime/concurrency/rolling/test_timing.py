"""Check the order changes without a game or local saves."""

import unittest
from pathlib import Path
from collections import Counter

if __package__:
    from . import labs
else:
    import labs


class Timing(unittest.TestCase):
    def test_one_change_at_a_time(self):
        base = [
            dict(step=i, request=dict(count=2, entity=dict(x=i))) for i in range(11487)
        ]
        for i in range(11401, 11415):
            base[i]["request"]["count"] = 1
        for i, source in enumerate(labs.FINAL, 11423):
            base[i - 4] = dict(base[source - 4], step=i - 4)
        seed = base[: labs.FIRST] + labs._tail(base, (2, 0))
        cp = Path("save")
        variants = list(labs._neighbors(seed, base, cp))
        self.assertEqual(len({item["name"] for item in variants}), 32)
        counts = Counter()
        for item in variants:
            plan = item["plan"]
            self.assertEqual((item["cp"], item["minutes"]), (cp, 178))
            self.assertEqual(plan[:11164], seed[:11164])
            self.assertEqual(plan[11170:11423], seed[11170:11423])
            self.assertEqual(plan[11431:], seed[11431:])
            circuit = plan[11164:11170] != seed[11164:11170]
            blue = plan[11423:11431] != seed[11423:11431]
            self.assertNotEqual(circuit, blue)
            counts["refills" if circuit else "labs"] += 1
            self.assertEqual(
                sorted(r["request"]["entity"]["x"] for r in plan[11164:11170]),
                list(range(11164, 11170)),
            )
            self.assertEqual(sum(r["request"]["count"] for r in plan[11423:11431]), 8)
            self.assertTrue(
                all(r["step"] == i for i, r in enumerate(plan[11164:], 11164))
            )
        self.assertEqual(counts, {"labs": 9, "refills": 23})
        changed = seed.copy()
        changed[11000] = dict(changed[11000], step=11111)
        self.assertEqual(list(labs._neighbors(changed, base, cp)), [])
