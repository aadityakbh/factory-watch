"""Inert player-client simulation for the optional green and steel helper."""

import unittest
from collections import Counter
from unittest.mock import patch

from runner_tests import requires_runner
import sustain as s

ORIGIN = (-19, 23)
LABS = [(-13.5, 24.5), (-13.5, 27.5)]
POLE = (-11.5, 24.5)
STEEL = [(1, 1)]
KEEP = {s.IRON: 40, "coal": 10, s.ARM: 2}


def inv(role):
    return dict(purposes=[role], items=[])


class Fake:
    def __init__(self, labs=LABS, pole=POLE):
        self.done = [s.GREEN, "steel-processing"]
        self.stock = Counter(
            {
                s.ARM: 20,
                s.AM: 2,
                s.POLE: 2,
                s.BELT: 16,
                s.IRON: 60,
                s.FIRE: 1,
                "coal": 12,
            }
        )
        self.world = {}
        self.wrong = None
        for p in labs:
            self.create(s._entity(s.LAB, p, center=True))
        self.create(s._entity(s.POLE, pole, center=True))
        self.calls = []
        self.blocked = set()

    def create(self, spec):
        name = spec["name"]
        tile = s._xy(spec["anchor"])
        roles = {
            s.LAB: ["lab_input"],
            s.AM: ["crafter_input", "output"],
            s.FIRE: ["crafter_input", "output", "fuel"],
        }
        row = dict(
            ok=True,
            requested_tile=spec["anchor"],
            name=name,
            center=s._center(spec),
            direction=spec["direction"],
            health=90,
            energy=0 if self.wrong == "energy" and name == s.ARM else 200,
            status="normal",
            inventories=[inv(k) for k in roles.get(name, [])],
        )
        self.world[tile] = row

    def observe_research(self):
        return dict(ok=True, data=dict(completed=[dict(name=n) for n in self.done]))

    def observe_player(self):
        slots = [dict(name=k, count=n) for k, n in self.stock.items() if n]
        return dict(
            ok=True,
            data=dict(player=dict(inventories=[dict(name="main", slots=slots)])),
        )

    def observe_entities(self, points):
        rs = []
        for p in points:
            x, y = s._xy(p)
            rs.append(
                self.world.get(
                    (x, y),
                    dict(ok=False, requested_tile=dict(x=x, y=y), error="no_entity"),
                )
            )
        return dict(ok=True, truncated=self.wrong == "truncated", data=dict(results=rs))

    def observe_placement(self, es):
        rows = [
            dict(
                ok=True,
                can_place=s._xy(e["anchor"]) not in self.blocked,
                requested_anchor=e["anchor"],
                direction=e["direction"],
                intended_center=s._center(e),
            )
            for e in es
        ]
        return dict(ok=True, data=dict(results=rows))

    def act(self, client, ids, action, payload, why, *, attempt):
        assert (
            client is self and ids == [] and attempt not in [c[0] for c in self.calls]
        )
        self.calls.append((attempt, action, payload))
        results = []
        if action == "build":
            for e in payload["entities"]:
                self.create(e)
                self.stock[e["name"]] -= 1
                results.append(
                    dict(
                        ok=True,
                        name=e["name"],
                        direction=e["direction"],
                        requested_anchor=e["anchor"],
                        actual_center=s._center(e),
                        placed_with_item=e["name"],
                    )
                )
            if self.wrong == "stock":
                self.stock[s.IRON] -= 1
            if self.wrong == "build":
                results[-1]["actual_center"] = {}
        elif action == "set-recipe":
            (target,) = payload["targets"]
            if self.wrong != "recipe":
                self.world[s._xy(target)]["recipe"] = target["recipe"]
            results = [dict(name=s.AM, ok=True, **target)]
        else:
            assert action == "insert"
            e = self.world[s._xy(payload["entity"])]
            item, n = payload["item"], payload["count"]
            if self.wrong == "partial":
                n -= 1
            self.stock[item] -= n
            role = "fuel" if item == "coal" else "crafter_input"
            (src,) = [v for v in e["inventories"] if role in v["purposes"]]
            src["items"].append(dict(name=item, count=n))
            results = [dict(entity=e["name"], ok=True, inserted=n, removed=n)]
        return dict(action=action, results=results, status="completed")


class Test(unittest.TestCase):
    def run_one(
        self,
        c,
        *,
        visit=1,
        execute=True,
        labs=LABS,
        steel=STEEL,
        origin=ORIGIN,
        pole=POLE,
    ):
        with patch.object(s.route, "act", c.act):
            return s.visit(
                c, origin, labs, steel, KEEP, visit=visit, execute=execute, poles=[pole]
            )

    @requires_runner
    def test_dry(self):
        c = Fake()
        r = self.run_one(c, execute=False)
        self.assertIsNone(r["error"])
        self.assertEqual(len(r["plans"]), 3)
        self.assertEqual(c.calls, [])
        self.assertEqual(r["plans"][0]["build"][-1]["direction"], 12)
        self.assertEqual(r["plans"][2]["feed"], {"coal": 2, s.IRON: 20})

    @requires_runner
    def test_north(self):
        labs = [(-10.5, -19.5)]
        pole = (-12.5, -19.5)
        c = Fake(labs, pole)
        r = self.run_one(c, origin=(-12, -25), labs=labs, pole=pole, steel=[])
        self.assertIsNone(r["error"])
        arm = r["plans"][0]["build"][-1]
        self.assertEqual((s._xy(arm["anchor"]), arm["direction"]), ((-11, -22), 0))

    @requires_runner
    def test_load_and_revisit(self):
        c = Fake()
        r = self.run_one(c)
        self.assertIsNone(r["error"])
        self.assertEqual(c.stock, Counter(KEEP))
        self.assertEqual(len(r["receipts"]), 11)
        n = len(c.calls)
        c.world[(-15, 23)]["inventories"][0]["items"].append(
            dict(name=s.GREEN, count=3)
        )
        r = self.run_one(c, visit=2)
        self.assertIsNone(r["error"])
        self.assertEqual(r["observed"][0]["lab_green"], 3)
        self.assertEqual(len(c.calls), n)

    @requires_runner
    def test_each_unlock(self):
        for tech in [s.GREEN, "steel-processing"]:
            c = Fake()
            c.done.remove(tech)
            r = self.run_one(c)
            self.assertIsNone(r["error"])
            self.assertEqual(len(r["plans"]), 1 if tech == s.GREEN else 2)
            self.assertIn("locked " + tech, [why for _, why in r["skipped"]])

    @requires_runner
    def test_reserve(self):
        c = Fake()
        c.stock[s.IRON] -= 1
        c.stock[s.ARM] = 10
        r = self.run_one(c)
        self.assertEqual(r["plans"], [])
        self.assertEqual(len(r["skipped"]), 3)
        self.assertEqual(c.calls, [])

    @requires_runner
    def test_blocked(self):
        c = Fake()
        c.blocked = {ORIGIN, (-19, 26), STEEL[0]}
        r = self.run_one(c)
        self.assertEqual(len(r["skipped"]), 3)
        self.assertFalse(c.calls)

    @requires_runner
    def test_bad_results(self):
        for why, ncalls in [
            ("truncated", 0),
            ("build", 1),
            ("recipe", 2),
            ("energy", 2),
            ("partial", 3),
        ]:
            c = Fake()
            c.wrong = why
            r = self.run_one(c)
            self.assertTrue(r["error"])
            self.assertEqual(len(c.calls), ncalls)

    @requires_runner
    def test_other_recipe(self):
        c = Fake()
        c.create(s._entity(s.FIRE, (1, 1)))
        c.world[1, 1]["recipe"] = s.IRON
        r = self.run_one(c, labs=[])
        self.assertTrue(r["error"])
        self.assertFalse(c.calls)

    def test_overlap(self):
        c = Fake()
        with self.assertRaises(ValueError):
            self.run_one(c, steel=[ORIGIN])
        self.assertFalse(c.calls)

    @requires_runner
    def test_missing_power_does_not_block_steel(self):
        c = Fake()
        del c.world[-12, 24]
        r = self.run_one(c)
        self.assertIsNone(r["error"])
        self.assertEqual(len(r["skipped"]), 2)
        self.assertEqual(r["plans"][0]["feed"], {s.IRON: 20, "coal": 2})

    @requires_runner
    def test_stock_changed_after_placement(self):
        c = Fake()
        c.wrong = "stock"
        r = self.run_one(c, labs=[])
        self.assertEqual(r["error"], "recheck stock before loading")
        self.assertEqual([call[1] for call in c.calls], ["build"])

    @requires_runner
    def test_existing_partial_input(self):
        c = Fake()
        self.run_one(c, labs=[])
        furnace = c.world[1, 1]
        furnace["recipe"] = s.STEEL
        furnace["inventories"][0]["items"][0]["count"] -= 5
        furnace["inventories"][1]["items"].append(dict(name=s.STEEL, count=1))
        c.stock[s.IRON] += 5
        r = self.run_one(c, labs=[], visit=2)
        self.assertIsNone(r["error"])
        self.assertEqual(r["plans"][0]["feed"], {s.IRON: 5})
        self.assertEqual(r["observed"][0]["stored"], 1)
        self.assertEqual(c.stock[s.IRON], 40)

    @requires_runner
    def test_wrong_drop_target(self):
        c = Fake()
        self.run_one(c, labs=LABS[:1], steel=[])
        c.world[-16, 24]["drop_target"] = dict(name="wooden-chest")
        r = self.run_one(c, labs=LABS[:1], steel=[], visit=2)
        self.assertEqual(r["error"], "check existing green feed")
        self.assertFalse(r["receipts"])
