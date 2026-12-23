"""Refuel confirmed early-game direct pairs around a stationary engineer.

See refuel() below. The player must have no other pending jobs. Only inventory
coal is counted. The burning item, future mining and estimated uptime are not
credited. Full-load coal estimates use base 2.1.28 at normal quality.
"""

from math import ceil, dist

import route

DRILL = "burner-mining-drill"
FURNACE = "stone-furnace"
POWER = {DRILL: 150, FURNACE: 90}  # kW, one coal supplies 4,000 kJ
DIR = {(0, -2): 0, (2, 0): 4, (0, 2): 8, (-2, 0): 12}


def _stock(entity, tags, item):
    matches = [
        inv
        for inv in entity["inventories"]
        if tags.intersection(inv["purposes"]) or inv.get("factorio_name") in tags
    ]
    (inv,) = matches
    if inv["items"] == []:
        return 0
    (slot,) = inv["items"]
    if (
        slot["name"] != item
        or slot["slot"] != 1
        or type(slot["count"]) is not int
        or slot["count"] <= 0
    ):
        raise ValueError("foreign or invalid stock")
    return slot["count"]


def _target(xy, kind, name):
    return dict(x=xy[0], y=xy[1], kind=kind, name=name)


def _read_pair(rows, d, f, ore, seconds):
    """Return (machine, coal deficit) entries that can use fuel this visit."""
    drill, furnace, *patch = rows
    for e, xy, name in ((drill, d, DRILL), (furnace, f, FURNACE)):
        if (
            e.get("ok") is not True
            or e["name"] != name
            or e["center"] != dict(x=xy[0], y=xy[1])
            or e.get("health", 0) <= 0
        ):
            return []
    plate = ore.replace("-ore", "-plate")
    room = 100 - _stock(furnace, {"output", "crafter_output", "furnace_result"}, plate)
    if (
        furnace.get("recipe") not in (None, plate)
        or furnace["status"]
        not in (
            "working",
            "normal",
            "no_fuel",
            "no_ingredients",
            "item_ingredient_shortage",
            "no_recipe",
        )
        or room <= 0
    ):
        return []
    source = _stock(furnace, {"input", "crafter_input", "furnace_source"}, ore)
    fuel = _stock(furnace, {"fuel"}, "coal")
    face = DIR.get((f[0] - d[0], f[1] - d[1]))
    target = drill.get("drop_target")
    aligned = face is not None and drill["direction"] == face
    if target:
        aligned = (
            aligned
            and target["name"] == FURNACE
            and target["center"] == furnace["center"]
        )
    mines = (
        aligned
        and source < min(50, room)
        and drill["status"] in ("working", "normal", "no_fuel")
        and any(t.get("ok") is True and t.get("name") == ore for t in patch)
        and all(
            (t.get("ok") is True and t.get("name") == ore)
            or t.get("error") == "no_resource"
            for t in patch
        )
    )

    # One plate takes 3.2 s in a stone furnace and one ore takes 4 s in a
    # burner drill. Never provision past a full output or a known ore limit.
    def deficit(machine, stock, useful_seconds):
        kw = POWER[machine["name"]]
        return machine, max(0, ceil(min(seconds, useful_seconds) * kw / 4000) - stock)

    use = []
    if source or mines:
        plates = room if mines else min(source, room)
        use.append(deficit(furnace, fuel, plates * 3.2))
    if mines:
        use.append(deficit(drill, _stock(drill, {"fuel"}, "coal"), (room - source) * 4))
    return [(e, n) for e, n in use if n]


def refuel(client, pairs, *, visit, reserve=8, seconds=60, execute=False):
    """Pass confirmed [(drill_center, furnace_center, 'iron-ore' or 'copper-ore')].

    Centers are integer (x, y) tuples, not build anchors. Call with a fresh
    positive visit number each trip. Skip anything beyond nine tiles. Review
    planned versus receipts. On an error reobserve before further action.
    """
    from factorio import inventory_counts

    if (
        type(visit) is not int
        or visit <= 0
        or type(reserve) is not int
        or reserve < 0
        or type(seconds) is not int
        or not 1 <= seconds <= 300
        or type(execute) is not bool
    ):
        raise ValueError("invalid fuel visit")
    player = client.observe_player()
    stock = inventory_counts(player).get("coal", 0)
    budget = max(0, stock - reserve)
    result = dict(coal=stock, planned=[], receipts=[], skipped=0, error=None)
    if not budget:
        return result
    person = player["data"]["player"]
    here = (person["x"], person["y"])
    local, seen = [], set()
    for drill, furnace, ore in pairs:
        d, f = tuple(drill), tuple(furnace)
        if (
            len(d) != 2
            or len(f) != 2
            or not all(type(x) is int for x in d + f)
            or ore not in ("iron-ore", "copper-ore")
        ):
            raise ValueError("invalid pair")
        if (
            d in seen
            or f in seen
            or (f[0] - d[0], f[1] - d[1]) not in DIR
            or not (dist(here, d) <= 9 and dist(here, f) <= 9)
        ):
            result["skipped"] += 1
            continue
        seen.update((d, f))
        local.append((d, f, ore))
    groups = []
    for offset in range(0, len(local), 8):  # 48 targets at most per observation
        targets = []
        batch = local[offset : offset + 8]
        for d, f, ore in batch:
            targets.extend((_target(d, "entity", DRILL), _target(f, "entity", FURNACE)))
            targets.extend(
                _target((d[0] + i, d[1] + j), "resource", None)
                for i in (-1, 0)
                for j in (-1, 0)
            )
        obs = client.observe_entities(targets)
        rows = obs.get("data", {}).get("results", [])
        if (
            obs.get("ok") is not True
            or obs.get("truncated")
            or len(rows) != len(targets)
            or any(
                r.get("requested_tile") != dict(x=t["x"], y=t["y"])
                for r, t in zip(rows, targets)
            )
        ):
            result["error"] = "incomplete_observation"
            return result
        for j, pair in enumerate(batch):
            try:
                group = _read_pair(rows[6 * j : 6 * j + 6], *pair, seconds)
            except (KeyError, TypeError, ValueError, AttributeError):
                group = []
            if group:
                groups.append(group)
            else:
                result["skipped"] += 1
    # Fund one complete start per pair before topping up. Never strand the last
    # coal in an empty pair that needs two. Honor the caller's pair order.
    planned = result["planned"]
    started = []
    recipients = []
    for group in groups:
        if budget < len(group):
            continue
        budget -= len(group)
        for e, need in group:
            delivery = dict(entity=e["requested_tile"], item="coal", count=1)
            planned.append(delivery)
            recipients.append(e["name"])
            started.append((delivery, need))
    # Spread any remaining coal across funded machines, one round at a time.
    while budget and started:
        started = [(p, n) for p, n in started if p["count"] < n]
        for delivery, _ in started[:budget]:
            delivery["count"] += 1
            budget -= 1
    if execute:
        for payload, recipient in zip(planned, recipients):
            receipt = route.act(
                client,
                [],
                "insert",
                payload,
                "Refuel observed smelting pair",
                attempt=visit,
            )
            result["receipts"].append(receipt)
            if (
                receipt.get("action") != "insert"
                or not route.confirmed(receipt, payload)
                or any(r.get("entity") != recipient for r in receipt["results"])
            ):
                result["error"] = "recheck_transfer"
                break
    return result
