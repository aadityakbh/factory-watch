"""Offline tests with synthetic action and production receipts."""

from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import buffer as b
else:
    import buffer as b


class Buffer(unittest.TestCase):
    def setUp(self):
        self.home = Path("controls")
        self.folder = b.control(self.home)
        self.p = p = [{} for _ in range(b.START)]
        p[12767] = dict(action="craft")
        p[12769] = dict(action="build", observed_position=dict(x=11, y=-93))
        p[12771] = dict(action="set-recipe", observed_position=dict(x=11, y=-93))
        p[12418] = dict(action="extract")
        for index in (12127, 12433):
            for j in range(4):
                item = ("automation-science-pack", "logistic-science-pack")[j % 2]
                p[index + j] = dict(
                    action="insert" if index == 12127 else "extract",
                    request=dict(item=item),
                )
        digest = sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()
        self.cp = dict(checkpoint=b.SAVE, after_step=12427, raw_tick=811757)

        def read(path):
            obj = self.files[path.name]
            if isinstance(obj, list):
                return b"\n".join(json.dumps(row).encode() for row in obj)
            return json.dumps(obj).encode()

        for ctx in (
            patch.object(b, "PREFIX", digest),
            patch.object(Path, "read_bytes", read),
        ):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.trial(0, 0)

    def trial(self, x, n):
        p = self.p + b.suffix(self.p, x, n)
        result = dict(
            id=self.folder.name,
            checkpoint=b.CHECKPOINT,
            state="passed",
            minute=240,
            measured={"tick": 864000},
            step=len(p) - 1,
            last_tick=855551,
        )
        route = []
        flow = []
        held = 0
        for i, a in enumerate(p[b.START - 1 :], b.START - 1):
            tick = 849549 + (i - b.START + 1) * 6002 // (len(p) - b.START)
            receipt = dict(event="done", step=i, raw_tick=tick)
            req = a.get("request", {})
            if req.get("item") == b.FUEL:
                held += req["count"]
            inv = {
                "iron-plate": 17,
                "steel-plate": 173,
                "copper-plate": 883,
                b.FUEL: held,
            }
            route.append(
                dict(
                    receipt,
                    queue=0,
                    action=a["action"],
                    moved=req.get("count"),
                    inventory=inv,
                )
            )
            flow.append(dict(receipt, solid=(tick - 849549) // 60))
        self.files = {
            "plan.jsonl": p,
            "supply-result.json": result,
            "checkpoint.json": self.cp,
            "route.jsonl": route,
            "flows.jsonl": flow,
            "progress-items.jsonl": [
                dict(tick=864000, blueUsed=1389, cpu_made=4, yellow=6, purple_used=9)
            ],
            "gates.jsonl": [dict(tick=864000, blueUsed=1389)],
        }

    def cases(self, **kwargs):
        return list(b.candidates(self.home, search=Path("search"), **kwargs))

    def test_only_powered_lanes_and_matched_deliveries(self):
        cases = self.cases()
        self.assertEqual(len(cases), 2)
        for winner in cases.copy():
            children = self.cases(parent=winner["plan"])
            x, n = b.identify(winner["plan"])
            self.assertEqual(n, 0)
            self.assertEqual(
                [b.identify(c["plan"]) for c in children], [(x, 12), (x, 6)]
            )
            self.assertEqual(self.cases(parent=children[0]["plan"]), [])
            cases.extend(children)
        for case in cases:
            p = case["plan"]
            x, n = b.identify(p)
            tail = p[b.START :]
            self.assertEqual(
                [a["request"]["item"] for a in tail[:2]], ["steel-chest", "inserter"]
            )
            self.assertEqual(tail[2]["request"]["anchor"], dict(x=x, y=-94))
            self.assertEqual(
                tail[3]["request"],
                dict(name="inserter", anchor=dict(x=x, y=-95), direction=0),
            )
            for a in tail[-10:]:
                self.assertEqual(a["action"], "extract")
                self.assertEqual(
                    a["request"], dict(entity=dict(x=x, y=-94), item=b.FUEL, count=10)
                )
            for action in ("insert", "extract"):
                for color in ("logistic", "automation"):
                    count = sum(
                        a["request"]["count"]
                        for a in tail[4:-10]
                        if a["action"] == action
                        and a["request"]["item"].startswith(color)
                    )
                    self.assertEqual(count, n)
        parent = cases[0]
        self.assertNotIn(
            parent["name"], [c["name"] for c in self.cases(parent=parent["plan"])]
        )
        self.cp["raw_tick"] += 1
        with self.assertRaises(ValueError):
            self.cases()

    def test_proof_and_science_guard(self):
        self.assertEqual(b.score(self.folder), (1, 100, 0, 0, -855551))
        self.assertEqual(b.report(self.folder)["spare_ticks"], 8449)
        self.trial(15, 12)
        self.assertEqual(b.score(self.folder), (1, 100, 12, 100, -855551))
        self.assertGreater(b.report(self.folder)["made_during_trip"], 0)
        self.files["progress-items.jsonl"][0]["purple_used"] = 8
        self.assertEqual(b.score(self.folder)[0], 0)

    def test_incomplete_or_unsupported_claims(self):
        for key, value in (
            ("supply-result.json", dict(state="cut")),
            ("gates.jsonl", dict(tick=863999)),
            ("plan.jsonl", dict(observed=dict(entity="chemical-plant"))),
            ("route.jsonl", dict(moved=9)),
            ("route.jsonl", dict(inventory={b.FUEL: 99})),
            ("flows.jsonl", dict(solid=99)),
        ):
            with self.subTest(key=key, value=value):
                self.trial(14, 6)
                data = self.files[key]
                (data[-1] if isinstance(data, list) else data).update(value)
                with self.assertRaises(ValueError):
                    b.score(self.folder)


if __name__ == "__main__":
    unittest.main()
