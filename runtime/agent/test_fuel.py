"""Offline tests. Never submit a real action."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import fuel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game/runner"))

PAIR = ((0, 2), (2, 2), "iron-ore")
OTHER = ((0, 4), (2, 4), "iron-ore")


def inventory(tag, name, count):
    items = [dict(name=name, count=count, slot=1)] if count else []
    return dict(purposes=[tag], items=items)


class Fake:
    def __init__(
        self,
        coal=15,
        ore="iron-ore",
        direction=4,
        source=0,
        output=0,
        stored=0,
        truncated=False,
    ):
        self.coal, self.ore, self.direction = coal, ore, direction
        self.source, self.output, self.stored = source, output, stored
        self.truncated = truncated
        self.batches = []

    def observe_player(self):
        main = dict(name="main", slots=[dict(name="coal", count=self.coal)])
        return dict(ok=True, data=dict(player=dict(x=0, y=0, inventories=[main])))

    def observe_entities(self, targets):
        self.batches.append(len(targets))
        rows = []
        for t in targets:
            xy = dict(x=t["x"], y=t["y"])
            if t["kind"] == "resource":
                rows.append(
                    dict(requested_tile=xy, ok=True, name=self.ore)
                    if self.ore
                    else dict(requested_tile=xy, ok=False, error="no_resource")
                )
                continue
            inv = [inventory("fuel", "coal", self.stored)]
            if t["name"] == fuel.FURNACE:
                inv.extend(
                    [
                        inventory("crafter_input", "iron-ore", self.source),
                        inventory("output", "iron-plate", self.output),
                    ]
                )
            rows.append(
                dict(
                    requested_tile=xy,
                    center=xy,
                    ok=True,
                    name=t["name"],
                    health=100,
                    direction=self.direction,
                    status="no_fuel",
                    inventories=inv,
                )
            )
        return dict(ok=True, truncated=self.truncated, data=dict(results=rows))


class Refuel(unittest.TestCase):
    def test_dry_run(self):
        c = Fake()
        with patch.object(fuel.route, "act") as act:
            result = fuel.refuel(
                c, [PAIR, PAIR, ((9, 0), (11, 0), "iron-ore")], visit=1
            )
            act.assert_not_called()
        self.assertEqual(c.batches, [6])
        self.assertEqual(result["skipped"], 2)
        self.assertEqual(
            result["planned"],
            [
                dict(entity=dict(x=x, y=2), item="coal", count=n)
                for x, n in [(2, 2), (0, 3)]
            ],
        )

    def test_reserve_and_balance(self):
        for coal, expected in [(8, []), (9, []), (10, [1, 1]), (12, [1, 1, 1, 1])]:
            r = fuel.refuel(Fake(coal), [PAIR, OTHER], visit=2)
            self.assertEqual([p["count"] for p in r["planned"]], expected)

    def test_no_useful_delivery(self):
        for c in [
            Fake(ore=None),
            Fake(ore="copper-ore"),
            Fake(direction=0),
            Fake(stored=3),
            Fake(output=100),
        ]:
            self.assertEqual(fuel.refuel(c, [PAIR], visit=3)["planned"], [])

    def test_near_full_furnace_has_ore(self):
        r = fuel.refuel(Fake(source=1, output=99), [PAIR], visit=4)
        self.assertEqual(
            r["planned"], [dict(entity=dict(x=2, y=2), item="coal", count=1)]
        )

    def test_batched_observations(self):
        c = Fake(coal=100)
        pairs = [
            ((x, y), (x + 2, y), "iron-ore") for x in [-4, 0, 4] for y in [-4, -2, 2]
        ]
        result = fuel.refuel(c, pairs, visit=4)
        self.assertEqual(c.batches, [48, 6])
        self.assertEqual(len(result["planned"]), 18)

    def test_buffered_furnace(self):
        r = fuel.refuel(Fake(ore=None, source=25), [PAIR], visit=4)
        self.assertEqual([p["entity"] for p in r["planned"]], [dict(x=2, y=2)])

    @patch.object(fuel.route, "act")
    def test_truncation(self, act):
        r = fuel.refuel(Fake(truncated=True), [PAIR], visit=5, execute=True)
        self.assertEqual(r["error"], "incomplete_observation")
        act.assert_not_called()

    @patch.object(fuel.route, "log")
    def test_route_attempts(self, log):
        class Offline(Fake):
            def submit_action(self, action, payload, **kwargs):
                assert action == "insert" and payload["item"] == "coal"
                count = payload["count"]
                who = fuel.FURNACE if payload["entity"]["x"] == 2 else fuel.DRILL
                return dict(
                    job_id=kwargs["idempotency_key"],
                    action=action,
                    status="completed",
                    results=[dict(ok=True, entity=who, inserted=count, removed=count)],
                )

            def wait_for_job(self, key, initial):
                return initial

        c = Offline()
        ids = []
        for trip in [1, 1, 2]:
            r = fuel.refuel(c, [PAIR], visit=trip, execute=True)
            self.assertIsNone(r["error"])
            ids.append([job["job_id"] for job in r["receipts"]])
        self.assertEqual(ids[0], ids[1])
        self.assertTrue(set(ids[0]).isdisjoint(ids[2]))
        self.assertEqual(log.call_count, 12)

    @patch.object(fuel.route, "act")
    def test_exact_and_partial_receipts(self, act):
        def job(n, recipient):
            return dict(
                action="insert",
                status="completed",
                results=[dict(ok=True, inserted=n, removed=n, entity=recipient)],
            )

        act.side_effect = [
            job(2, fuel.FURNACE),
            job(3, fuel.DRILL),
            job(1, fuel.FURNACE),
            job(2, fuel.DRILL),
        ]
        c = Fake()
        good = fuel.refuel(c, [PAIR], visit=6, execute=True)
        self.assertIsNone(good["error"])
        self.assertEqual(len(good["receipts"]), 2)
        partial = fuel.refuel(c, [PAIR], visit=7, execute=True)
        self.assertEqual(partial["error"], "recheck_transfer")
        self.assertEqual(act.call_count, 3)
        self.assertEqual(act.call_args.kwargs, {"attempt": 7})
        wrong = fuel.refuel(c, [PAIR], visit=8, execute=True)
        self.assertEqual(wrong["error"], "recheck_transfer")
