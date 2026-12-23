"""Adaptive playback of our own JeHor *practice* experience through the player client."""

import json
import time
from collections import Counter
from pathlib import Path
import route
from factorio import inventory_counts

IRON = "iron-plate"
COPPER = "copper-plate"
DRILL = "burner-mining-drill"
FURNACE = "stone-furnace"


def visible_stock(r, item, kind):
    if r.get("ok") is not True or r.get("name") != kind:
        return 0
    return sum(
        slot["count"]
        for bag in r.get("inventories", [])
        for slot in bag.get("items", [])
        if slot["name"] == item
    )


def index(i):
    return i["inputs"][0] if i["inputs"] else None


def await_stock(c, needed, limit=45):
    """Only wait with an actual handcraft queue. No job is pending here."""
    deadline = time.monotonic() + limit
    while True:
        observation = c.observe_player()
        stock = inventory_counts(observation)
        gap = {s: n - stock.get(s, 0) for s, n in needed.items() if n > stock.get(s, 0)}
        if (
            not gap
            or not observation["data"]["player"].get("crafting_queue")
            or time.monotonic() >= deadline
        ):
            return gap
        time.sleep(0.18 if max(gap.values()) < 3 else 0.45)


def entities(client, points):
    obs = client.observe_entities(points)
    data = obs.get("data", {}).get("results", [])
    if obs.get("ok") is not True or len(data) != len(points) or obs.get("truncated"):
        raise ValueError("incomplete entity observation")
    return data


def collect(c, step, turn, furnaces, item, maximum):
    # Only query sites already built by this player, and only extract confirmed output.
    pairs = [dict(x=x, y=y) for x, y in furnaces]
    if not pairs:
        return 0
    found = entities(c, pairs)
    stock = [(visible_stock(r, item, FURNACE), p) for p, r in zip(pairs, found)]
    taken = 0
    for n, p in sorted(stock, key=lambda pair: -pair[0]):
        if n <= 0 or taken >= maximum:
            break
        payload = dict(entity=p, item=item, count="all")
        receipt = route.act(
            c,
            [],
            "extract",
            payload,
            "Collect available output to fund the next order",
            attempt=100000 + step * 100 + turn,
        )
        if not route.confirmed(receipt, payload):
            raise RuntimeError("Recovery pickup needs inspection")
        taken += receipt["results"][0]["inserted"]
    return taken


def craft(c, row, furnaces):
    """Prefer partial productive work over idle waiting. Never duplicate a queued order."""
    p = row["payload"]
    item = p["item"]
    remaining = p["count"]
    for turn in range(1, 31):
        if item == DRILL or item == "iron-gear-wheel":
            bag = inventory_counts(c.observe_player())

            def cost(n):
                if item != DRILL:
                    return 2 * n
                missing_gears = max(0, 3 * n - bag.get("iron-gear-wheel", 0))
                return 3 * n + 2 * missing_gears

            short = cost(remaining) - bag.get(IRON, 0)
            if short > 0:
                funded = max(
                    n for n in range(remaining + 1) if cost(n) <= bag.get(IRON, 0)
                )
                if funded:
                    partial = dict(p, count=funded)
                    receipt = route.act(
                        c,
                        [],
                        "craft",
                        partial,
                        "Queue funded part of order during pickup",
                        attempt=200000 + row["step"] * 100 + turn,
                    )
                    if not route.confirmed(receipt, partial):
                        return "Partial order unconfirmed"
                    remaining -= funded
                    route.log(
                        dict(
                            stage="adapted",
                            inputs=row["inputs"],
                            step=row["step"],
                            allocated=funded,
                            remaining=remaining,
                            job_id=receipt["job_id"],
                        )
                    )
                    continue
                if not collect(c, row["step"], turn, furnaces, IRON, short):
                    time.sleep(0.45)
                continue
        order = dict(p, count=remaining)
        done = route.act(c, row["inputs"], "craft", order, row["why"], attempt=turn)
        if route.confirmed(done, order):
            return None
        result = (done.get("results") or [{}])[0]
        if (
            result.get("error") != "Insufficient ingredients"
            or result.get("queued")
            or turn > 3
        ):
            return result
        # An explicit rejection with zero queue changes can be retried after collecting.
        if item == FURNACE:
            return result
        fe = collect(c, row["step"], turn, furnaces, IRON, 140)
        cu = collect(c, row["step"], turn, furnaces, COPPER, 90)
        if not (fe or cu):
            return result
    return {
        "item": item,
        "remaining": remaining,
        "error": "check iron smelters or pending gear crafts",
    }


def furnace_budget(rows):
    # The starter furnace was placed before this program. Fund the remaining
    # standalone furnaces, one furnace per burner drill and one per boiler.
    return sum(
        sum(e["name"] == FURNACE for e in r["payload"]["entities"])
        if r["action"] == "build"
        else r["payload"]["count"]
        if r["action"] == "craft" and r["payload"]["item"] in (DRILL, "boiler")
        else 0
        for r in rows
    )


def funded_furnaces(stock, needed):
    return min(max(0, needed), stock.get("stone", 0) // 5)


def coal_policy(rows):
    """Extra coal is spent only above the minimum plan, using actual bag receipts."""
    # The expected rock pickups are used only to budget. A failed mine returns
    # control to the actor, and fuel is never spent without first receiving it.
    need = 0
    limits = {}
    for row in reversed(rows):
        k = row["step"]
        if k > 327:
            continue
        if k in (30, 32, 34, 60, 61, 107, 109, 182, 184):
            need = max(0, need - 24)
        if row["action"] != "insert" or row["payload"]["item"] != "coal":
            continue
        n = row["payload"]["count"]
        cap = {26: 8, 27: 4}.get(k, n)
        if 74 <= k <= 165:
            cap = 3
        if 204 <= k <= 222 or 324 <= k <= 327:
            cap = 2
        if 267 <= k <= 296:
            cap = 1
        limits[k] = (min(cap, n), need)
        need += min(cap, n)
    return limits


def first_furnaces():
    # Read the actor's own confirmation, including orders still in its queue.
    with Path("links.jsonl").open() as f:
        for r in map(json.loads, f):
            if r.get("inputs") == [146] and r.get("stage") == "finished" and r["ok"]:
                return sum(v["queued"] for v in r["results"] if v["recipe"] == FURNACE)
    raise ValueError("No initial furnace order confirmed")


def first_red(c, order):
    """Split one ten-pack deposit. The initial four give the lab a 40 s runway."""
    p = order["payload"]
    if p["item"] != "automation-science-pack" or p["count"] != 10:
        raise ValueError("Unexpected first science order")
    delivered = 0
    for attempt in (1, 2):
        target = 4 if not delivered else 10 - delivered
        missing = await_stock(c, {p["item"]: target})
        if missing:
            return dict(delivered=delivered, remaining=10 - delivered, missing=missing)
        stock = inventory_counts(c.observe_player()).get(p["item"], 0)
        n = min(10 - delivered, stock)
        if n < target:
            return dict(
                delivered=delivered, remaining=10 - delivered, error="Stock changed"
            )
        part = dict(p, count=n)
        receipt = route.act(
            c,
            order["inputs"],
            "insert",
            part,
            "Start Automation while the remaining red packs finish",
            attempt=900 + attempt,
        )
        if not route.confirmed(receipt, part):
            return dict(
                confirmed_before_job=delivered,
                check_job=receipt["job_id"],
                error="Inspect partial transfer before continuing",
            )
        delivered += n
        if delivered == 10:
            return None
    raise ValueError("Unexpected red pack balance")


def approach_coal(c, row):
    """Walk beside the planned loop while queued drills finish, then check visibility."""
    entities = row["payload"]["entities"]
    entrance = entities[0]["anchor"]
    outside = max(e["anchor"]["x"] for e in entities) + 4
    move = {"targets": [dict(x=outside, y=entrance["y"] - 2)]}
    done = route.act(
        c,
        [],
        "move",
        move,
        "Walk beside the planned coal loop before placing miners",
        attempt=434,
    )
    if not route.confirmed(done, move):
        return "Find a walkable approach to the coal patch"
    view = c.observe_placement(entities)
    checks = view.get("data", {}).get("results", [])
    if (
        view.get("ok") is not True
        or view.get("truncated")
        or len(checks) != len(entities)
        or any(
            e.get("ok") is not True or e.get("can_place") is not True for e in checks
        )
    ):
        return "Inspect the visible patch before building the first coal loop"
    return None


def clear_copper_row(c, row):
    """Keep the engineer out of the two-tile drill footprints at build time."""
    sites = row["payload"]["entities"]
    if [(s["name"], s["anchor"]["x"], s["anchor"]["y"]) for s in sites] != [
        (DRILL, -29, y) for y in range(30, 40, 2)
    ]:
        return "Inspect changed copper row before building"

    def position():
        player = c.observe_player()["data"]["player"]
        return player["x"], player["y"]

    x, y = position()
    # The successful earlier approach stood at x=-29.78 outside this row.
    # Include body clearance. Stay close enough to place the entire group.
    if -33 <= x <= -29.6 and 32 <= y <= 38:
        return None
    move = {"targets": [dict(x=-31, y=36)]}
    done = route.act(
        c,
        [],
        "move",
        move,
        "Leave the copper drill footprints clear before closing the row",
        attempt=210,
    )
    if not route.confirmed(done, move):
        return "Reach open ground west of the copper drills before placement"
    x, y = position()
    if not (-33 <= x <= -29.6 and 32 <= y <= 38):
        return "Verify actual position west of the five new drills"
    return None


def expansion_order(rows):
    # Keep ordinary logistics. Feed the first steel furnaces during green
    # research. The first fast inserters aren't used until the parts extension.
    techs = [i for i, r in enumerate(rows) if 393 <= r["step"] <= 399]
    if not techs:
        return rows
    expected = [
        "automation",
        "electric-mining-drill",
        "logistics",
        "fast-inserter",
        "logistic-science-pack",
        "steel-processing",
        "radar",
    ]
    if [rows[i]["payload"].get("technology") for i in techs] != expected:
        raise ValueError("Verify changed research order")
    ordered = list(rows)
    for i, source in zip(techs, (0, 1, 2, 5, 4, 3, 6)):
        ordered[i] = rows[techs[source]]
    return ordered


def run(c, rows=None, *, opening_count=0, record="jehor", expand=False):
    if record not in ("jehor", "zaspar"):
        raise ValueError("practice only")
    jehor = record == "jehor"
    if rows is None:
        rows = list(
            map(json.loads, Path(record + "_opening.jsonl").read_text().splitlines())
        )
    furnaces = [(-25, 28)] if jehor else [(26, -75), (26, -73)]
    limits = coal_policy(rows) if jehor else {}
    built = set()
    fuel_left = None
    if expand and not jehor:
        raise ValueError("Expansion plan is bound to the JeHor practice start")
    furnace_orders = furnace_budget(rows) - opening_count + (24 if expand else 0)
    for row in expansion_order(rows) if expand else rows:
        k = row["step"]
        a, p, ids = row["action"], row["payload"], row["inputs"]
        route.log(dict(stage="plan", inputs=ids, step=k, action=a))
        if k in limits:
            if fuel_left is None:
                fuel_left = inventory_counts(c.observe_player()).get("coal", 0)
            minimum, after = limits[k]
            count = min(p["count"], max(minimum, fuel_left - after))
            if count > fuel_left:
                return index(row), "Gather coal to finish the current row"
            if count != p["count"]:
                route.log(
                    dict(
                        stage="adapted",
                        inputs=ids,
                        why="Keep fuel for later drills",
                        demonstrated=p["count"],
                        funded=count,
                    )
                )
                p = dict(p, count=count)
            fuel_left -= count
        if a == "mine":
            fuel_left = None
        if jehor and k == 29 and inventory_counts(c.observe_player()).get(IRON, 0) < 6:
            # Handcraft will automatically supply any missing gears on the next drill order.
            route.log(
                dict(
                    stage="unissued",
                    inputs=ids,
                    why="Travel while iron smelts, defer gears to next drill order",
                )
            )
            continue
        if jehor and k == 309:
            # Before leaving metal smelters, cover chest, lab, pump, boiler, engines and pipe.
            for turn in range(1, 11):
                bag = inventory_counts(c.observe_player())
                needs = [
                    (s, n - bag.get(s, 0))
                    for s, n in [(IRON, 124), (COPPER, 15)]
                    if bag.get(s, 0) < n
                ]
                if not needs:
                    break
                for s, n in needs:
                    collect(c, k, turn, furnaces, s, n)
                if turn > 1:
                    time.sleep(0.45)
        if jehor and k == 40:
            route.log(
                dict(stage="unissued", inputs=[659, 662], why="Keep drill sites open")
            )
        if jehor and k == 514:
            route.log(
                dict(
                    stage="unissued",
                    inputs=[5246, 5251],
                    why="Use the normal boiler placement",
                )
            )
        if not jehor and k == 434:
            issue = approach_coal(c, row)
            if issue:
                return index(row), issue
        if a == "build":
            gap = await_stock(c, Counter(e["name"] for e in p["entities"]))
            if gap:
                return index(row), {"step": k, "missing": gap}
            if jehor and k == 210:
                issue = clear_copper_row(c, row)
                if issue:
                    return index(row), issue
        if a == "craft":
            if jehor and k == 695:
                deadline = time.monotonic() + 90
                while not any(
                    t["name"] == "automation"
                    for t in c.observe_research()["data"]["completed"]
                ):
                    if time.monotonic() > deadline:
                        return index(row), "Check power and red delivery"
                    time.sleep(0.8)
            if p["item"] == FURNACE:
                count = funded_furnaces(
                    inventory_counts(c.observe_player()), furnace_orders
                )
                if count != p["count"]:
                    route.log(
                        dict(
                            stage="adapted" if count else "unissued",
                            inputs=ids,
                            why="Use current stone yield and remaining furnace demand",
                            demonstrated=p["count"],
                            funded=count,
                        )
                    )
                if not count:
                    continue
                row = dict(row, payload=dict(p, count=count))
                furnace_orders -= count
            problem = craft(c, row, furnaces)
            if problem is not None:
                return index(row), {"step": k, "reason": problem}
            continue
        if a == "extract" and p["item"] == "coal":
            # Original pickups depended on how long the prior player stayed away.
            obs = entities(c, [p["entity"]])[0]
            if obs.get("name") != DRILL:
                return index(row), "Check actual coal drill"
            count = visible_stock(obs, "coal", DRILL) - 2
            if count <= 0:
                route.log(
                    dict(stage="unissued", inputs=ids, why="Keep the coal loop fueled")
                )
                continue
            p = dict(p, count=count)
        if jehor and k == 520:
            if expand:
                from transition import Transition

                return Transition(c, rows).run()
            issue = first_red(c, row)
            if issue:
                return None, dict(step=k, reason=issue)
            continue
        if a == "insert" and p["item"] != "coal":
            gap = await_stock(c, {p["item"]: p["count"]})
            if gap and p["item"] in (IRON, COPPER):
                collect(c, k, 1, furnaces, p["item"], gap[p["item"]])
                gap = await_stock(c, {p["item"]: p["count"]})
            if gap:
                return index(row), {"step": k, "missing": gap}
        receipt = route.act(c, ids, a, p, row["why"], attempt=1 if ids else k + 1)
        if not route.confirmed(receipt, p):
            out = receipt.get("results") or []
            if (
                a == "extract"
                and len(out) == 1
                and out[0].get("error") == "source_empty"
            ):
                continue  # No output yet. Craft/transfer requirements checked before spending.
            return index(row), {"step": k, "action": a, "check": out[:2]}
        if jehor and a == "extract" and p["item"] == IRON and p["entity"]["y"] == 42:
            # A blocked machine in the original demonstration had no output.
            # Check its replacement on the same pass, after a confirmed build.
            x = p["entity"]["x"]
            if (x, 44) in furnaces and ((x + 2 if x == -25 else x - 2), 44) in built:
                collect(c, k, 1, [(x, 44)], IRON, 100)
        if a == "build":
            built.update(
                (e["anchor"]["x"], e["anchor"]["y"])
                for e in p["entities"]
                if e["name"] == DRILL
            )
            furnaces.extend(
                (e["anchor"]["x"], e["anchor"]["y"])
                for e in p["entities"]
                if e["name"] == FURNACE
            )
    if not jehor:
        return (
            2299,
            "Check the coal loop and return iron to production. Expand copper immediately.",
        )
    return (
        8151,
        "End of prepared opening. Sustain the red labs. Queue electric drills while walking.",
    )
